#!/usr/bin/env python3
"""
Lightweight Flask inference server for YOLOv8 coin detection.
Auto-selects GPU if available, falls back to CPU.
POST /predict with form-data file 'image' to get JSON detections.
"""
from pathlib import Path
import os
import io
import torch
from flask import Flask, request, jsonify
from PIL import Image
app = Flask(__name__)

# Export YOLO symbol as None so tests can patch it without attribute errors
YOLO = None

# Lazy-load model to avoid heavy imports at module import time (useful for tests)
_model = None
_model_path = Path('runs/detect/train/weights/best.pt')

def get_device():
    return 'cuda:0' if torch.cuda.is_available() else 'cpu'

def get_model():
    """Load and cache the YOLO model. Import ultralytics only when needed."""
    global _model
    if _model is not None:
        return _model
    # Import here to avoid heavy imports during module import
    try:
        from ultralytics import YOLO
    except Exception as e:
        raise RuntimeError(f"Failed to import ultralytics: {e}")

    if _model_path.exists():
        print(f"Loading trained model: {_model_path}")
        _model = YOLO(str(_model_path))
    else:
        print("No trained model found at runs/detect/train/weights/best.pt; loading yolov8n.pt")
        _model = YOLO('yolov8n.pt')
    return _model

@app.route('/predict', methods=['POST'])
def predict():
    if 'image' not in request.files:
        return jsonify({'error': "'image' file required"}), 400
    file = request.files['image']
    img_bytes = file.read()

    # Load image via PIL for compatibility; if it fails, keep raw bytes
    img = None
    try:
        img = Image.open(io.BytesIO(img_bytes)).convert('RGB')
    except Exception:
        # keep img as None and let the model handle raw bytes if mocked
        img = None

    # Run prediction (returning raw results)
    # Use device selection and ensure model is loaded lazily
    try:
        model = get_model()
    except Exception as e:
        return jsonify({'error': 'model load failed', 'detail': str(e)}), 500

    dev = get_device()
    # If PIL image is available, pass it; otherwise pass raw bytes (useful for mocks)
    source = img if img is not None else img_bytes
    results = model.predict(source=source, device=dev, imgsz=640, conf=0.25, verbose=False)

    # results is a list-like; take first
    r = results[0]
    detections = []
    # r.boxes may expose different array types depending on ultralytics version
    if hasattr(r, 'boxes') and r.boxes is not None:
        boxes = r.boxes
        # helper to convert attribute to Python list safely
        def to_list(attr):
            if attr is None:
                return []
            try:
                a = attr.cpu().numpy()
            except Exception:
                try:
                    a = attr.numpy()
                except Exception:
                    a = attr
            # Finally, ensure it's a list-like of rows
            try:
                return a.tolist()
            except Exception:
                return []

        xyxy = to_list(getattr(boxes, 'xyxy', None))
        conf = to_list(getattr(boxes, 'conf', None))
        cls = to_list(getattr(boxes, 'cls', None))

        # If xyxy provided as Nx4 and conf/cls as Nx1 or N, normalize lengths
        n = max(len(xyxy), len(conf), len(cls))
        for i in range(n):
            box = xyxy[i] if i < len(xyxy) else []
            confidence = float(conf[i][0]) if (i < len(conf) and hasattr(conf[i], '__iter__')) else (float(conf[i]) if i < len(conf) else 0.0)
            klass = int(cls[i][0]) if (i < len(cls) and hasattr(cls[i], '__iter__')) else (int(cls[i]) if i < len(cls) else 0)
            detections.append({
                'box': box,
                'confidence': confidence,
                'class': klass
            })

    return jsonify({'detections': detections})

if __name__ == '__main__':
    # When running in production behind gunicorn, use the WSGI entrypoint instead
    app.run(host='0.0.0.0', port=5000)