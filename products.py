"""
products.py  –  Product catalogue for Smart Shopping Cart
Each product has variants keyed by (size_label).
YOLO class names must match what your model was trained on.
"""

PRODUCTS = {
    # ── YOLO class name ──────────────────────────────────────────────
    "milk": {
        "display_name": "Milk",
        "emoji": "🥛",
        "variants": {
            "500ml":  {"price": 25,  "weight": "500 ml"},
            "1L":     {"price": 45,  "weight": "1 Litre"},
            "2L":     {"price": 85,  "weight": "2 Litres"},
        },
        "default_variant": "1L",
    },
    "biscuit": {
        "display_name": "Biscuit",
        "emoji": "🍪",
        "variants": {
            "small":  {"price": 10,  "weight": "50 g"},
            "medium": {"price": 20,  "weight": "100 g"},
            "large":  {"price": 40,  "weight": "200 g"},
        },
        "default_variant": "medium",
    },
    "lays": {
        "display_name": "Lays Chips",
        "emoji": "🍟",
        "variants": {
            "small":  {"price": 10,  "weight": "26 g"},
            "medium": {"price": 20,  "weight": "52 g"},
            "large":  {"price": 40,  "weight": "104 g"},
        },
        "default_variant": "medium",
    },
    "coca_cola": {
        "display_name": "Coca Cola",
        "emoji": "🥤",
        "variants": {
            "250ml":  {"price": 20,  "weight": "250 ml"},
            "500ml":  {"price": 35,  "weight": "500 ml"},
            "1L":     {"price": 60,  "weight": "1 Litre"},
        },
        "default_variant": "500ml",
    },
    "mango": {
        "display_name": "Mango",
        "emoji": "🥭",
        "variants": {
            "small":  {"price": 30,  "weight": "1 pc"},
            "medium": {"price": 50,  "weight": "1 pc"},
            "large":  {"price": 80,  "weight": "1 pc"},
        },
        "default_variant": "medium",
    },
    "apple": {
        "display_name": "Apple",
        "emoji": "🍎",
        "variants": {
            "small":  {"price": 15,  "weight": "1 pc"},
            "medium": {"price": 25,  "weight": "1 pc"},
            "large":  {"price": 40,  "weight": "1 pc"},
        },
        "default_variant": "medium",
    },
    "banana": {
        "display_name": "Banana",
        "emoji": "🍌",
        "variants": {
            "small":  {"price": 5,   "weight": "1 pc"},
            "medium": {"price": 8,   "weight": "1 pc"},
            "large":  {"price": 12,  "weight": "1 pc"},
        },
        "default_variant": "medium",
    },
}

# Map YOLO class index → class name (update to match your model)
# Run python check_model.py after training to get the correct mapping
YOLO_CLASS_MAP = {
    0: "apple",      # ← update these after running check_model.py
    1: "banana",
    2: "biscuit",
    3: "coca_cola",
    4: "lays",
    5: "mango",
    6: "milk",
}

TAX_RATE = 0.05          # 5 % GST
STORE_NAME  = "SmartMart"
STORE_PHONE = "+91-98765-43210"
