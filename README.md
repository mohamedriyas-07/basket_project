# Smart Shopping Cart – Setup Guide

## Project Structure
```
smart_cart/
├── main.py          ← Run this file
├── app.py           ← All UI screens (Tkinter)
├── detector.py      ← YOLO / Pi Camera detection
├── products.py      ← Product catalogue & prices
├── otp_utils.py     ← OTP generate / send / validate
├── qr_utils.py      ← UPI QR code generation
├── requirements.txt
└── best.pt          ← YOUR trained YOLOv8 weights (place here)
```

---

## Installation

### On Desktop (Testing)
```bash
pip install pillow qrcode[pil] pyotp opencv-python ultralytics
python main.py
```

### On Raspberry Pi
```bash
sudo apt update
sudo apt install python3-tk python3-pil python3-pil.imagetk -y
pip3 install qrcode pyotp opencv-python ultralytics --break-system-packages
python3 main.py
```

---

## Switching Between Simulation & Real Camera

In `detector.py`, find line:
```python
SIMULATE = True   # ← change to False for real camera
```

Set to `False` when running on the Pi with the Pi Camera attached.

---

## YOLO Model

1. Train YOLOv8 on your 3 classes: **milk**, **biscuit**, **lays**
2. Copy `best.pt` into this folder
3. Update `YOLO_CLASS_MAP` in `products.py` if your class order differs

```python
YOLO_CLASS_MAP = {
    0: "milk",
    1: "biscuit",
    2: "lays",
}
```

---

## Adding / Changing Products

Edit `products.py`:
```python
"water": {
    "display_name": "Water Bottle",
    "emoji": "💧",
    "variants": {
        "500ml": {"price": 15, "weight": "500 ml"},
        "1L":    {"price": 20, "weight": "1 Litre"},
    },
    "default_variant": "500ml",
},
```
Then re-train your YOLO model to include the new class.

---

## SMS OTP (Production)

In `otp_utils.py`, replace the stub in `send_otp()` with your SMS gateway:

### Fast2SMS (India)
```python
import requests
requests.post(
    "https://www.fast2sms.com/dev/bulkV2",
    headers={"authorization": "YOUR_API_KEY"},
    data={"route":"otp","variables_values":otp,"numbers":phone},
)
```

### Twilio
```python
from twilio.rest import Client
Client("SID","TOKEN").messages.create(
    body=f"SmartMart OTP: {otp}",
    from_="+1XXXXXXXXXX",
    to=phone
)
```

---

## TFT 3.5" Display (480×320)

The app is already sized for 480×320 pixels.
To force full-screen on the Pi display:

```bash
# in main.py, replace geometry line with:
root.attributes('-fullscreen', True)
```

Or set environment variable before running:
```bash
export DISPLAY=:0
python3 main.py
```

---

## Screen Flow

```
LOGIN  →  CART (live detection)  →  CONFIRM  →  PAYMENT (QR)  →  OTP  →  SUCCESS
                ↑____________________________|  (Continue Shopping)
```

---

## requirements.txt
```
pillow>=10.0
qrcode[pil]>=7.4
pyotp>=2.9
opencv-python>=4.8
ultralytics>=8.0
```
