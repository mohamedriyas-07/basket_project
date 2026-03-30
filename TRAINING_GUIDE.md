# How to Train YOLO for Your 7 Products
# milk, biscuit, lays, coca_cola, mango, apple, banana

## Step 1 – Install tools
```bash
pip install ultralytics roboflow
```

---

## Step 2 – Collect images

Take photos of each product using a smartphone or camera.  Create a
local folder structure (e.g. `images/milk/`, `images/biscuit/`, etc.) and
save your pictures there.  You can also download additional product
photos from the web (just make sure you have the right to use them).

Gather at least **100 – 200 images per product**, and vary the
following factors:

- Different angles (top, side, tilted)
- Different lighting (bright, dim, indoor)
- Different backgrounds (shelves, kitchen counter, outdoors)
- Different distances (close, medium, far)
- With/without other items in the frame
- Some photos rotated or partly occluded for robustness

When you're ready to transfer the images to Roboflow you can zip the
folders or upload them directly.

Minimum images per product:
| Product     | Min Images |
|-------------|-----------|
| milk        | 150       |
| biscuit     | 150       |
| lays        | 150       |
| coca_cola   | 150       |
| mango       | 100       |
| apple       | 100       |
| banana      | 100       |

---

## Step 3 – Label images (use Roboflow – free)

1. Open a browser and go to https://roboflow.com.  Sign up for a free
   account or log in if you already have one.
2. Click **Create New Project**, choose **Object Detection** and give it a
   name (e.g. “smart-cart-products”).
3. Upload your images (drag‑and‑drop the folders or the zip you made in
   step 2).
4. After the upload completes, click **Annotate** to open the web
   annotation tool.
   - Select the correct class from the dropdown (`milk`, `biscuit`, etc.)
     before drawing.
   - Draw a tight rectangle around each product in the image.
   - Press **Enter** or click to confirm the box, then move to the next
     object.  You can change class, delete boxes, or skip images using
     the toolbar.
5. When every image has been labeled, click **Generate Dataset**.
6. In the generation dialog choose **YOLOv8** format (dark icon on the
   left) and click **Download**.  You'll get a zip containing an
   `images/` folder and a `data.yaml` file.
7. Extract the zip into a directory named `dataset/` in your project
   (the training script expects `dataset/data.yaml`).

> 📝 Keep the class names **exactly** as listed below – a typo will cause
> training to fail:
>    - `milk`
>    - `biscuit`
>    - `lays`
>    - `coca_cola`
>    - `mango`
>    - `apple`
>    - `banana`

---

## Step 4 – Train YOLOv8

```python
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
```

Run:
```bash
python train.py
```

---

## Step 5 – Copy the trained model

```bash
# Linux/Mac:
cp runs/detect/smart_cart/weights/best.pt ./best.pt

# Windows:
copy runs\detect\smart_cart\weights\best.pt best.pt
```

---

## Step 6 – Check class order (CRITICAL)

```bash
python check_model.py
```

This will print your model's class map. Copy it exactly into `products.py`:

```python
YOLO_CLASS_MAP = {
    0: "apple",      # ← whatever your model says
    1: "banana",
    2: "biscuit",
    3: "coca_cola",
    4: "lays",
    5: "mango",
    6: "milk",
}
```

⚠ The order depends on how Roboflow sorted your classes (alphabetical usually).
   ALWAYS verify with check_model.py — wrong mapping = wrong product detected.

---

## Step 7 – Run the app

```bash
python main.py
```

---

## Tips for better detection accuracy

| Problem | Solution |
|---|---|
| Product not detected | Lower CONF_THRESHOLD to 0.40 in detector.py |
| Wrong product detected | Increase CONF_THRESHOLD to 0.65 |
| Flickering add/remove | Increase CONFIRM_FRAMES and REMOVE_FRAMES |
| Slow on Raspberry Pi | Use yolov8n.pt (nano model) |
| Poor accuracy overall | Add more training images, especially at different angles |

---

## Using a pre-trained model (shortcut for fruits)

For mango, apple, banana you can use the COCO-trained YOLOv8 model
which already detects common fruits without any training:

```python
# test_coco.py
from ultralytics import YOLO
model = YOLO("yolov8n.pt")   # downloads automatically
print(model.names)           # check if apple/banana are in the list
```

COCO includes: apple (47), banana (46), orange (49)
It does NOT include: milk bottle, lays, biscuit, coca_cola → you must train those.
