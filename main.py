"""
Smart Shopping Cart - Main Entry Point
Run this file to start the application.
Requirements: pip install pillow qrcode pyotp opencv-python ultralytics
"""

import tkinter as tk
from app import SmartCartApp

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Smart Shopping Cart")

    # ── Raspberry Pi TFT 3.5" resolution: 480x320
    # ── For desktop testing, use a larger window
    SCREEN_W = 480
    SCREEN_H = 320

    root.geometry(f"{SCREEN_W}x{SCREEN_H}")
    root.resizable(False, False)
    root.configure(bg="#0a0f1e")

    # Centre window on screen
    root.update_idletasks()
    x = (root.winfo_screenwidth() - SCREEN_W) // 2
    y = (root.winfo_screenheight() - SCREEN_H) // 2
    root.geometry(f"+{x}+{y}")

    app = SmartCartApp(root, SCREEN_W, SCREEN_H)
    root.mainloop()
