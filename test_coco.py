# test_coco.py
from ultralytics import YOLO
model = YOLO("yolov8n.pt")   # downloads automatically
print(model.names)           # check if apple/banana are in the list