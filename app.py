"""
app.py  –  Smart Shopping Cart  –  All UI Screens

Flow:
  LoginPage  →  CartPage (live YOLO)  →  ConfirmPage  →  PaymentPage  →  OTPPage  →  SuccessPage

Rules:
  • Products are added / removed ONLY by the detector (YOLO camera).
  • No manual add/remove buttons on the cart page.
  • "Finish Shopping" appears only when cart has at least 1 item.
  • Clicking "Continue Shopping" goes back to the cart and restarts detection.
"""

import tkinter as tk
from tkinter import messagebox
import threading
import time
from PIL import Image, ImageTk           # pip install pillow
import numpy as np
import cv2

from products import PRODUCTS, TAX_RATE, STORE_NAME
from otp_utils  import generate_otp, send_otp, validate_otp
from detector   import ProductDetector
from qr_utils   import make_payment_qr, make_placeholder_qr

# ── Palette ────────────────────────────────────────────────────────────
BG      = "#0a0f1e"
PANEL   = "#111827"
ACCENT  = "#3b82f6"
GREEN   = "#10b981"
WARN    = "#f59e0b"
DANGER  = "#ef4444"
TEXT    = "#e2e8f0"
MUTED   = "#64748b"
WHITE   = "#ffffff"
PURPLE  = "#7c3aed"

# ── Fonts ──────────────────────────────────────────────────────────────
FT      = ("Courier", 14, "bold")
FB      = ("Courier", 10)
FS      = ("Courier",  8)
FM      = ("Courier", 11, "bold")


# ── Widget helpers ─────────────────────────────────────────────────────
def btn(parent, text, cmd, bg=ACCENT, fg=WHITE, **kw):
    return tk.Button(parent, text=text, command=cmd,
                     bg=bg, fg=fg, font=FB, relief="flat",
                     cursor="hand2", activebackground=bg,
                     activeforeground=fg, padx=8, pady=4, **kw)

def lbl(parent, text, **kw):
    d = dict(bg=BG, fg=TEXT, font=FB)
    d.update(kw)
    return tk.Label(parent, text=text, **d)


# ══════════════════════════════════════════════════════════════════════
class SmartCartApp:
    def __init__(self, root: tk.Tk, W: int, H: int):
        self.root  = root
        self.W     = W
        self.H     = H
        self.cart: dict[str, dict] = {}     # key → {qty, variant}
        self.customer_name  = ""
        self.customer_phone = ""
        self._detector: ProductDetector | None = None
        self._cam_job = None                 # after() job id for live preview
        self._show_login()

    # ── Helpers ───────────────────────────────────────────────────────

    def _clear(self):
        if self._cam_job:
            self.root.after_cancel(self._cam_job)
            self._cam_job = None
        for w in self.root.winfo_children():
            w.destroy()

    def _stop_detector(self):
        if self._detector:
            self._detector.stop()
            self._detector = None

    def _frame(self, bg=BG) -> tk.Frame:
        f = tk.Frame(self.root, bg=bg, width=self.W, height=self.H)
        f.pack_propagate(False)
        f.pack(fill="both", expand=True)
        return f

    # ══════════════════════════════════════════════════════════════════
    # 1.  LOGIN
    # ══════════════════════════════════════════════════════════════════
    def _show_login(self):
        self._stop_detector()
        self._clear()
        self.cart = {}
        f = self._frame()

        # Header
        hdr = tk.Frame(f, bg=ACCENT, height=50)
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"🛒  {STORE_NAME}",
                 bg=ACCENT, fg=WHITE, font=FT).pack(side="left", padx=14, pady=12)
        tk.Label(hdr, text="Smart Shopping Cart",
                 bg=ACCENT, fg=WHITE, font=FS).pack(side="right", padx=14)

        # Login card
        card = tk.Frame(f, bg=PANEL)
        card.place(relx=0.5, rely=0.54, anchor="center", width=340, height=210)

        lbl(card, "CUSTOMER LOGIN", bg=PANEL, fg=ACCENT,
            font=("Courier", 12, "bold")).pack(pady=(16, 8))

        # Name
        r1 = tk.Frame(card, bg=PANEL); r1.pack(fill="x", padx=20, pady=4)
        lbl(r1, "Name :", bg=PANEL, width=8, anchor="w").pack(side="left")
        name_var = tk.StringVar()
        name_ent = tk.Entry(r1, textvariable=name_var, font=FB,
                            bg="#1e293b", fg=TEXT, insertbackground=TEXT,
                            relief="flat", bd=4, width=22)
        name_ent.pack(side="left")

        # Phone
        r2 = tk.Frame(card, bg=PANEL); r2.pack(fill="x", padx=20, pady=4)
        lbl(r2, "Phone:", bg=PANEL, width=8, anchor="w").pack(side="left")
        phone_var = tk.StringVar()
        phone_ent = tk.Entry(r2, textvariable=phone_var, font=FB,
                             bg="#1e293b", fg=TEXT, insertbackground=TEXT,
                             relief="flat", bd=4, width=22)
        phone_ent.pack(side="left")

        err = lbl(card, "", bg=PANEL, fg=DANGER, font=FS); err.pack()

        def submit():
            n = name_var.get().strip()
            p = phone_var.get().strip()
            if len(n) < 2:
                err.config(text="⚠ Enter a valid name"); return
            if not p.lstrip("+").isdigit() or len(p) < 10:
                err.config(text="⚠ Enter a valid phone number"); return
            self.customer_name  = n
            self.customer_phone = p
            self._show_cart()

        btn(card, "  START SHOPPING  →", submit, bg=GREEN).pack(pady=10)
        name_ent.bind("<Return>", lambda e: phone_ent.focus())
        phone_ent.bind("<Return>", lambda e: submit())
        name_ent.focus()

    # ══════════════════════════════════════════════════════════════════
    # 2.  CART  (detection-driven only)
    # ══════════════════════════════════════════════════════════════════
    def _show_cart(self):
        self._stop_detector()
        self._clear()
        self.cart = {}
        f = self._frame()

        # ── Header ────────────────────────────────────────────────────
        hdr = tk.Frame(f, bg=ACCENT, height=36)
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"🛒  {self.customer_name}",
                 bg=ACCENT, fg=WHITE, font=FB).pack(side="left", padx=10, pady=7)
        status_var = tk.StringVar(value="● SCANNING")
        tk.Label(hdr, textvariable=status_var, bg=ACCENT, fg=GREEN,
                 font=FS).pack(side="right", padx=10)

        # ── Body: camera preview (left) + bill (right) ────────────────
        body = tk.Frame(f, bg=BG)
        body.pack(fill="both", expand=True, padx=4, pady=4)

        # Camera preview panel
        cam_panel = tk.Frame(body, bg="#000000", width=220, height=180)
        cam_panel.pack(side="left", fill="y", padx=(0, 3))
        cam_panel.pack_propagate(False)
        cam_lbl = tk.Label(cam_panel, bg="#000000",
                           text="Camera initialising…", fg=MUTED, font=FS)
        cam_lbl.pack(expand=True)

        # Bill panel
        bill_outer = tk.Frame(body, bg=PANEL)
        bill_outer.pack(side="right", fill="both", expand=True)

        tk.Label(bill_outer, text="CART ITEMS", bg=PANEL, fg=MUTED,
                 font=FS).pack(anchor="w", padx=8, pady=(6, 2))

        items_frame = tk.Frame(bill_outer, bg=PANEL)
        items_frame.pack(fill="both", expand=True, padx=6)

        total_var = tk.StringVar(value="Total: ₹0.00")
        tk.Label(bill_outer, textvariable=total_var,
                 bg=PANEL, fg=GREEN, font=FM).pack(anchor="w", padx=8, pady=4)

        # ── Bottom bar ────────────────────────────────────────────────
        btm = tk.Frame(f, bg=BG, height=38)
        btm.pack(fill="x")
        finish_btn = btn(btm, "🏁  FINISH SHOPPING",
                         self._on_finish, bg=GREEN, state="disabled")
        finish_btn.pack(side="right", padx=8, pady=4)
        btn(btm, "✖  CANCEL", self._show_login, bg=DANGER).pack(side="left", padx=8, pady=4)

        # ── Refresh bill display ──────────────────────────────────────
        def refresh_bill():
            for w in items_frame.winfo_children():
                w.destroy()

            if not self.cart:
                tk.Label(items_frame,
                         text="Waiting for camera\nto detect products…",
                         bg=PANEL, fg=MUTED, font=FS, justify="center"
                         ).pack(pady=16)
                total_var.set("Total: ₹0.00")
                finish_btn.config(state="disabled")
                return

            subtotal = 0.0
            for key, item in self.cart.items():
                prod  = PRODUCTS[key]
                var   = item["variant"]
                price = prod["variants"][var]["price"]
                line  = price * item["qty"]
                subtotal += line

                row = tk.Frame(items_frame, bg="#1e293b", pady=2)
                row.pack(fill="x", pady=1)
                tk.Label(row,
                         text=f"{prod['emoji']} {prod['display_name']}",
                         bg="#1e293b", fg=TEXT, font=FB,
                         anchor="w", width=14).pack(side="left", padx=4)

                # Variant dropdown (user can change size)
                v_var = tk.StringVar(value=var)
                v_opts = list(prod["variants"].keys())
                om = tk.OptionMenu(row, v_var, *v_opts,
                                   command=lambda v, k=key: _change_variant(k, v))
                om.config(bg="#1e293b", fg=MUTED, font=FS,
                          relief="flat", bd=0, highlightthickness=0, width=6)
                om.pack(side="left")

                tk.Label(row,
                         text=f"x{item['qty']}  ₹{line}",
                         bg="#1e293b", fg=GREEN, font=FS
                         ).pack(side="right", padx=6)

            tax   = subtotal * TAX_RATE
            total = subtotal + tax
            total_var.set(f"Total: ₹{total:.2f}  (GST incl.)")
            finish_btn.config(state="normal")

        def _change_variant(key, new_var):
            if key in self.cart:
                self.cart[key]["variant"] = new_var
                self.root.after(0, refresh_bill)

        # ── Detector callbacks (called from background thread) ─────────
        def _on_add(key, variant):
            def _ui():
                if key in self.cart:
                    self.cart[key]["qty"] += 1
                else:
                    self.cart[key] = {"qty": 1, "variant": variant}
                prod_name = PRODUCTS[key]["display_name"]
                status_var.set(f"✚ Added: {prod_name}")
                refresh_bill()
            self.root.after(0, _ui)

        def _on_remove(key):
            def _ui():
                if key in self.cart:
                    self.cart[key]["qty"] -= 1
                    if self.cart[key]["qty"] <= 0:
                        del self.cart[key]
                prod_name = PRODUCTS[key]["display_name"]
                status_var.set(f"✖ Removed: {prod_name}")
                refresh_bill()
            self.root.after(0, _ui)

        # ── Live camera preview (BGR → PIL → Tkinter) ──────────────────
        def _on_frame(bgr):
            """Called from detector thread – schedule UI update safely."""
            self.root.after(0, lambda: _update_cam(bgr))

        _cam_img_ref = [None]   # mutable container to hold PhotoImage ref

        def _update_cam(bgr):
            try:
                rgb   = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                h, w  = cam_panel.winfo_height(), cam_panel.winfo_width()
                if h < 10 or w < 10:
                    h, w = 180, 220
                pil   = Image.fromarray(rgb).resize((w, h), Image.LANCZOS)
                photo = ImageTk.PhotoImage(pil)
                cam_lbl.config(image=photo, text="")
                _cam_img_ref[0] = photo   # keep reference alive
            except Exception:
                pass

        # ── Start detector ─────────────────────────────────────────────
        self._detector = ProductDetector(
            on_add=_on_add,
            on_remove=_on_remove,
            on_frame=_on_frame,
        )
        self._detector.start()
        refresh_bill()

    def _on_finish(self):
        self._stop_detector()
        if not self.cart:
            messagebox.showinfo("Cart Empty", "No items detected yet.")
            return
        self._show_confirm()

    # ══════════════════════════════════════════════════════════════════
    # 3.  ORDER CONFIRM
    # ══════════════════════════════════════════════════════════════════
    def _show_confirm(self):
        self._clear()
        f = self._frame()

        hdr = tk.Frame(f, bg=GREEN, height=36)
        hdr.pack(fill="x")
        tk.Label(hdr, text="🧾  ORDER SUMMARY",
                 bg=GREEN, fg=WHITE, font=FB).pack(side="left", padx=10, pady=7)

        table = tk.Frame(f, bg=PANEL)
        table.pack(fill="both", expand=True, padx=8, pady=6)

        # Column headers
        for col, (width, text) in enumerate(
            [(20, "Product"), (9, "Size"), (5, "Qty"), (9, "Price")]
        ):
            tk.Label(table, text=text, bg=PANEL, fg=ACCENT,
                     font=("Courier", 9, "bold"), width=width, anchor="w"
                     ).grid(row=0, column=col, padx=4, pady=2, sticky="w")

        subtotal = 0.0
        for r, (key, item) in enumerate(self.cart.items(), start=1):
            prod  = PRODUCTS[key]
            var   = item["variant"]
            price = prod["variants"][var]["price"]
            line  = price * item["qty"]
            subtotal += line
            rbg = "#1e293b" if r % 2 == 0 else PANEL
            for col, (txt, w) in enumerate([
                (f"{prod['emoji']} {prod['display_name']}", 20),
                (var,                                        9),
                (str(item["qty"]),                           5),
                (f"₹{line}",                                 9),
            ]):
                tk.Label(table, text=txt, bg=rbg, fg=TEXT,
                         font=FS, width=w, anchor="w"
                         ).grid(row=r, column=col, padx=4, pady=1, sticky="w")

        tax   = subtotal * TAX_RATE
        total = subtotal + tax
        sep_row = len(self.cart) + 2
        tk.Frame(table, bg=MUTED, height=1).grid(
            row=sep_row, column=0, columnspan=4, sticky="ew", pady=4)
        tk.Label(
            table,
            text=f"Subtotal ₹{subtotal:.2f}  +  GST ₹{tax:.2f}  =  TOTAL ₹{total:.2f}",
            bg=PANEL, fg=GREEN, font=("Courier", 9, "bold")
        ).grid(row=sep_row + 1, column=0, columnspan=4, sticky="w", padx=4)

        btm = tk.Frame(f, bg=BG)
        btm.pack(fill="x", pady=6)
        btn(btm, "◀  CONTINUE SHOPPING",
            self._show_cart, bg=WARN).pack(side="left", padx=10)
        btn(btm, f"✔  CONFIRM & PAY  ₹{total:.2f}",
            lambda: self._show_payment(total), bg=GREEN).pack(side="right", padx=10)

    # ══════════════════════════════════════════════════════════════════
    # 4.  PAYMENT  (UPI QR)
    # ══════════════════════════════════════════════════════════════════
    def _show_payment(self, total: float):
        self._clear()
        f = self._frame()

        hdr = tk.Frame(f, bg=PURPLE, height=36)
        hdr.pack(fill="x")
        tk.Label(hdr, text="💳  PAYMENT",
                 bg=PURPLE, fg=WHITE, font=FB).pack(side="left", padx=10, pady=7)

        lbl(f, f"Customer: {self.customer_name}   |   Phone: {self.customer_phone}",
            fg=MUTED, font=FS).pack(anchor="w", padx=10, pady=2)

        qr_card = tk.Frame(f, bg=PANEL)
        qr_card.place(relx=0.5, rely=0.54, anchor="center", width=380, height=216)

        tk.Label(qr_card, text="Scan QR to pay via UPI",
                 bg=PANEL, fg=TEXT, font=FB).pack(pady=6)
        tk.Label(qr_card, text=f"₹ {total:.2f}",
                 bg=PANEL, fg=GREEN, font=("Courier", 22, "bold")).pack()

        qr_img = make_payment_qr(total, self.customer_name) or \
                 make_placeholder_qr(total)
        if qr_img:
            ql = tk.Label(qr_card, image=qr_img, bg=PANEL)
            ql.image = qr_img
            ql.pack(pady=4)
        else:
            tk.Label(qr_card,
                     text="[Install qrcode[pil] to display QR code]",
                     bg=PANEL, fg=MUTED, font=FS).pack(pady=30)

        def payment_done():
            otp = generate_otp(self.customer_phone)
            send_otp(self.customer_phone, otp)
            self._show_otp(total, otp)

        btm = tk.Frame(f, bg=BG)
        btm.pack(side="bottom", fill="x", pady=6)
        btn(btm, "◀  BACK", self._show_confirm, bg=MUTED).pack(side="left", padx=10)
        btn(btm, "✔  PAYMENT DONE – SEND OTP",
            payment_done, bg=GREEN).pack(side="right", padx=10)

    # ══════════════════════════════════════════════════════════════════
    # 5.  OTP  (shopkeeper validates)
    # ══════════════════════════════════════════════════════════════════
    def _show_otp(self, total: float, otp_debug: str = ""):
        self._clear()
        f = self._frame()

        hdr = tk.Frame(f, bg=WARN, height=36)
        hdr.pack(fill="x")
        tk.Label(hdr, text="🔐  OTP VERIFICATION",
                 bg=WARN, fg="#0a0f1e", font=FB).pack(side="left", padx=10, pady=7)

        card = tk.Frame(f, bg=PANEL)
        card.place(relx=0.5, rely=0.5, anchor="center", width=340, height=210)

        tk.Label(card,
                 text=f"OTP sent to {self.customer_phone}\n"
                      f"Ask shopkeeper to enter OTP:",
                 bg=PANEL, fg=TEXT, font=FB, justify="center").pack(pady=12)

        # DEBUG only – remove in production
        if otp_debug:
            tk.Label(card, text=f"[DEBUG] OTP = {otp_debug}",
                     bg=PANEL, fg=DANGER, font=FS).pack()

        otp_var = tk.StringVar()
        otp_ent = tk.Entry(card, textvariable=otp_var,
                           font=("Courier", 20, "bold"),
                           bg="#1e293b", fg=GREEN,
                           insertbackground=GREEN,
                           justify="center", width=10,
                           relief="flat", bd=6)
        otp_ent.pack(pady=8)
        otp_ent.focus()

        err = lbl(card, "", bg=PANEL, fg=DANGER, font=FS); err.pack()

        def verify():
            entered = otp_var.get().strip()
            if validate_otp(self.customer_phone, entered):
                self._show_success(total)
            else:
                err.config(text="✖  Invalid or expired OTP. Try again.")
                otp_ent.delete(0, "end")

        btn(card, "  VERIFY OTP  ✔", verify, bg=GREEN).pack(pady=4)
        otp_ent.bind("<Return>", lambda e: verify())

    # ══════════════════════════════════════════════════════════════════
    # 6.  SUCCESS
    # ══════════════════════════════════════════════════════════════════
    def _show_success(self, total: float):
        self._clear()
        f = self._frame()

        cv = tk.Canvas(f, bg=BG, width=self.W, height=self.H,
                       highlightthickness=0)
        cv.pack()

        cx, cy = self.W // 2, self.H // 2

        # Glow circle
        cv.create_oval(cx-70, cy-90, cx+70, cy+50,
                       fill="#0a2918", outline=GREEN, width=3)

        cv.create_text(cx, cy - 55, text="✔", fill=GREEN,
                       font=("Courier", 42, "bold"))
        cv.create_text(cx, cy + 5,  text="PAYMENT SUCCESSFUL",
                       fill=WHITE, font=("Courier", 13, "bold"))
        cv.create_text(cx, cy + 28, text=f"₹ {total:.2f}  –  {self.customer_name}",
                       fill=GREEN, font=FB)
        cv.create_text(cx, cy + 50, text="Thank you for shopping at SmartMart!",
                       fill=MUTED, font=FS)

        def go_home():
            self.cart = {}
            self._show_login()

        self.root.after(5000, go_home)

        # New Customer button at bottom
        cv.create_window(cx, self.H - 28,
                         window=btn(f, "🏠  NEW CUSTOMER", go_home, bg=ACCENT))
