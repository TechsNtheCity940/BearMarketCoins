import os
try:
    # Attempt to import ultralytics if available
    from ultralytics import YOLO
    _UL_AVAILABLE = True
except Exception:
    _UL_AVAILABLE = False


class ModelWrapper:
    def __init__(self, weights_path=None):
        self.model = None
        if _UL_AVAILABLE and weights_path and os.path.exists(weights_path):
            try:
                self.model = YOLO(weights_path)
            except Exception:
                self.model = None

    def detect(self, image_path):
        # returns list of detections as (x_center,y_center,radius) roughly
        if not self.model:
            return []
        results = self.model.predict(image_path)
        detections = []
        for r in results:
            boxes = r.boxes
            for b in boxes:
                x1, y1, x2, y2 = b.xyxy[0].tolist()
                cx = int((x1 + x2) / 2)
                cy = int((y1 + y2) / 2)
                r_approx = int(max(x2 - x1, y2 - y1) / 2)
                detections.append((cx, cy, r_approx))
        return detections


# singleton model instance (weights are not included in repo)
_MODEL = None


def get_model(weights_path=None):
    global _MODEL
    if _MODEL is None:
        _MODEL = ModelWrapper(weights_path)
    return _MODEL
