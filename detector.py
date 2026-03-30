"""
detector.py  –  Real YOLO + Pi Camera detection for Smart Shopping Cart

HOW IT WORKS
────────────
  • Reads frames from the camera continuously in a background thread.
  • Runs YOLOv8 inference on every frame.
  • A product is ADDED only after it appears in CONFIRM_FRAMES
    consecutive frames  (prevents false positives / flickering).
  • A product is REMOVED only after it is MISSING for REMOVE_FRAMES
    consecutive frames  (prevents removal when briefly occluded).
  • The latest annotated frame is stored in self.latest_frame so
    the cart UI can display a live camera preview.

Set  SIMULATE = True  to test the full UI without a physical camera.
"""

import threading
import time
import numpy as np
from collections import defaultdict
from products import PRODUCTS, YOLO_CLASS_MAP

# ─────────────────────────────────────────────────────────────────────
# CONFIG  –  tune these for your hardware
# ─────────────────────────────────────────────────────────────────────
SIMULATE        = False    # ← set True to test without camera
MODEL_PATH      = "best.pt"
CONF_THRESHOLD  = 0.55     # YOLO confidence threshold
FRAME_INTERVAL  = 0.12     # seconds between inference (~8 fps)
CONFIRM_FRAMES  = 4        # consecutive frames before ADD fires
REMOVE_FRAMES   = 6        # consecutive absent frames before REMOVE fires
CAM_INDEX       = 0        # 0 = first camera / Pi Camera via V4L2
CAM_WIDTH       = 640
CAM_HEIGHT      = 480
# ─────────────────────────────────────────────────────────────────────


class ProductDetector:
    """
    Background-thread YOLO detector.

    Callbacks (invoked from the detector thread):
        on_add(product_key, variant)   – confirmed product entered cart
        on_remove(product_key)         – confirmed product removed
        on_frame(bgr_ndarray)          – annotated frame for live preview
    Always schedule UI updates with root.after(0, ...) in your callbacks.
    """

    def __init__(self, on_add, on_remove, on_frame=None):
        self.on_add     = on_add
        self.on_remove  = on_remove
        self.on_frame   = on_frame

        self._running  = False
        self._thread   = None
        self.latest_frame: np.ndarray | None = None

        # Per-product frame counters
        self._confirmed:    set[str]          = set()
        self._appear_cnt:   dict[str, int]    = defaultdict(int)
        self._absent_cnt:   dict[str, int]    = defaultdict(int)

        self._model = None
        if not SIMULATE:
            self._load_model()

    # ── Public API ────────────────────────────────────────────────────

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        print("[Detector] Started.")

    def stop(self):
        self._running = False
        print("[Detector] Stopped.")

    # ── Model ─────────────────────────────────────────────────────────

    def _load_model(self):
        try:
            from ultralytics import YOLO
            self._model = YOLO(MODEL_PATH)
            dummy = np.zeros((CAM_HEIGHT, CAM_WIDTH, 3), dtype=np.uint8)
            self._model(dummy, verbose=False)           # warm-up
            print(f"[Detector] Model loaded: {MODEL_PATH}")
        except Exception as exc:
            print(f"[Detector] ERROR loading model: {exc}")
            self._model = None

    # ── Loop dispatcher ───────────────────────────────────────────────

    def _loop(self):
        if SIMULATE:
            self._simulate_loop()
        else:
            self._camera_loop()

    # ── Real camera + YOLO ────────────────────────────────────────────

    def _camera_loop(self):
        try:
            import cv2
        except ImportError:
            print("[Detector] opencv-python not installed. Run: pip install opencv-python")
            return

        cap = cv2.VideoCapture(CAM_INDEX)
        if not cap.isOpened():
            print(f"[Detector] Cannot open camera (index {CAM_INDEX})")
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_HEIGHT)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        print(f"[Detector] Camera open at {CAM_WIDTH}x{CAM_HEIGHT}")

        import cv2 as _cv2   # local alias for annotating

        while self._running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.3)
                continue

            raw_detected: set[str] = set()
            annotated = frame.copy()

            if self._model is not None:
                results = self._model(frame, conf=CONF_THRESHOLD, verbose=False)
                for r in results:
                    for box, cls_id, conf in zip(
                        r.boxes.xyxy.tolist(),
                        r.boxes.cls.tolist(),
                        r.boxes.conf.tolist(),
                    ):
                        key = YOLO_CLASS_MAP.get(int(cls_id))
                        if key and key in PRODUCTS:
                            raw_detected.add(key)
                            x1, y1, x2, y2 = map(int, box)
                            prod_name = PRODUCTS[key]["display_name"]
                            label = f"{prod_name}  {conf:.0%}"
                            _cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 200, 100), 2)
                            _cv2.putText(annotated, label,
                                         (x1, max(y1 - 8, 12)),
                                         _cv2.FONT_HERSHEY_SIMPLEX,
                                         0.55, (0, 230, 130), 2)

            # Overlay status text
            hint = "DETECTING..." if raw_detected else "Point camera at product"
            _cv2.putText(annotated, hint, (8, 22),
                         _cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 180, 255), 2)

            self.latest_frame = annotated
            if self.on_frame:
                self.on_frame(annotated)

            # ── Confirmation logic ─────────────────────────────────────
            all_known = set(YOLO_CLASS_MAP.values()) & set(PRODUCTS.keys())

            for key in all_known:
                if key in raw_detected:
                    # Product visible this frame
                    self._appear_cnt[key] += 1
                    self._absent_cnt[key]  = 0
                    if (key not in self._confirmed
                            and self._appear_cnt[key] >= CONFIRM_FRAMES):
                        self._confirmed.add(key)
                        variant = PRODUCTS[key]["default_variant"]
                        self.on_add(key, variant)
                        print(f"[Detector] ADD  → {key}  ({variant})")
                else:
                    # Product NOT visible this frame
                    self._absent_cnt[key]  += 1
                    self._appear_cnt[key]   = 0
                    if (key in self._confirmed
                            and self._absent_cnt[key] >= REMOVE_FRAMES):
                        self._confirmed.discard(key)
                        self.on_remove(key)
                        print(f"[Detector] REMOVE → {key}")

            time.sleep(FRAME_INTERVAL)

        cap.release()
        print("[Detector] Camera released.")

    # ── Simulation mode ───────────────────────────────────────────────

    def _simulate_loop(self):
        """
        Mimics the real detector flow for desktop testing (no camera).
        Walks through a fixed sequence of ADD / REMOVE events.
        """
        print("[Detector] SIMULATION MODE – no physical camera needed")

        sequence = [
            ("add",    "milk",    "1L"),
            ("add",    "biscuit", "medium"),
            ("add",    "lays",    "medium"),
            ("remove", "biscuit", None),
            ("add",    "biscuit", "large"),
            ("remove", "lays",    None),
        ]

        for action, key, variant in sequence:
            if not self._running:
                return
            time.sleep(3)
            if action == "add":
                self._confirmed.add(key)
                self.on_add(key, variant)
                print(f"[Sim] ADD  → {key}")
            else:
                self._confirmed.discard(key)
                self.on_remove(key)
                print(f"[Sim] REMOVE → {key}")

        # Stay alive so user can press Finish Shopping
        while self._running:
            time.sleep(1)