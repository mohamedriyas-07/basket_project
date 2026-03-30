# train.py
from ultralytics import YOLO

model = YOLO("yolov8n.pt")   # n = nano (fast, good for Pi)
                              # use yolov8s.pt for better accuracy

model.train(
    data="dataset/data.yaml",  # path to your exported dataset
    epochs=100,
    imgsz=640,
    batch=16,
    name="smart_cart",
    patience=20,               # stop early if no improvement
)

print("Training done! Best weights saved to: runs/detect/smart_cart/weights/best.pt")