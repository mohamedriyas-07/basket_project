#!/usr/bin/env python3
"""
check_model.py - Check YOLO model class mapping
Run this to see what classes your trained model detects.
Copy the output into products.py YOLO_CLASS_MAP.
"""

from ultralytics import YOLO
import sys

def main():
    model_path = "best.pt"

    try:
        # Load the trained model
        model = YOLO(model_path)
        print(f"✅ Loaded model: {model_path}")
        print(f"Model classes ({len(model.names)} total):")
        print()

        # Print the class mapping
        print("YOLO_CLASS_MAP = {")
        for idx, name in model.names.items():
            print(f'    {idx}: "{name}",')
        print("}")

        print()
        print("⚠️  Copy this mapping into products.py")
        print("⚠️  Make sure it matches your PRODUCTS dictionary keys")

    except FileNotFoundError:
        print(f"❌ Model file '{model_path}' not found!")
        print("Did you train the model and copy best.pt to the project root?")
        print("See TRAINING_GUIDE.md for training instructions.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()