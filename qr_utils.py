"""
qr_utils.py  –  Generate a UPI payment QR code image (PIL ImageTk-ready).

pip install qrcode[pil] pillow
"""

import io

def make_payment_qr(amount: float, customer_name: str, upi_id: str = "smartmart@upi") -> "ImageTk.PhotoImage | None":
    """
    Build a UPI deep-link QR and return a Tkinter-compatible PhotoImage.
    Returns None if qrcode is not installed.
    """
    try:
        import qrcode
        from PIL import Image, ImageTk, ImageDraw, ImageFont
    except ImportError:
        print("[QR] qrcode / pillow not installed. Run: pip install qrcode[pil] pillow")
        return None

    # Standard UPI payment URL
    upi_url = (
        f"upi://pay?pa={upi_id}"
        f"&pn=SmartMart"
        f"&am={amount:.2f}"
        f"&tn=SmartCart+Bill+for+{customer_name.replace(' ','+')}]"
        f"&cu=INR"
    )

    qr = qrcode.QRCode(
        version=3,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4,
        border=2,
    )
    qr.add_data(upi_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#0a0f1e", back_color="#f0f4ff").convert("RGB")
    img = img.resize((180, 180), Image.LANCZOS)

    return ImageTk.PhotoImage(img)


def make_placeholder_qr(amount: float) -> "ImageTk.PhotoImage | None":
    """Fallback: draw a simple placeholder box when qrcode is unavailable."""
    try:
        from PIL import Image, ImageDraw, ImageTk
    except ImportError:
        return None

    img = Image.new("RGB", (180, 180), "#1a2540")
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, 170, 170], outline="#4a9eff", width=3)
    draw.text((55, 80), f"₹{amount:.2f}", fill="#4a9eff")
    draw.text((30, 100), "Scan to Pay", fill="#7ab8ff")
    return ImageTk.PhotoImage(img)
