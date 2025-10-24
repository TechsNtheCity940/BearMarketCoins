#!/usr/bin/env python3
"""
Export image crops from detection model for classifier training.
Usage:
  python scripts/export_crops.py --src /path/to/images --out data/classifier_dataset --model runs/detect/train/weights/best.pt
"""
from pathlib import Path
import argparse
import io
from PIL import Image
import os
import torch


def save_crop(img_pil, out_dir: Path, image_name: str, cls: int, idx: int):
    cls_dir = out_dir / f"class_{cls}"
    cls_dir.mkdir(parents=True, exist_ok=True)
    fname = cls_dir / f"{Path(image_name).stem}_crop_{idx:03d}.jpg"
    img_pil.save(fname)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--src', required=True, help='Source images directory')
    parser.add_argument('--out', required=True, help='Output directory for crops')
    parser.add_argument('--model', default='runs/detect/train/weights/best.pt', help='Path to YOLO model')
    parser.add_argument('--conf', type=float, default=0.3)
    args = parser.parse_args()

    src = Path(args.src)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # Lazy load ultralytics
    try:
        from ultralytics import YOLO
    except Exception as e:
        raise RuntimeError(f"Please install ultralytics to use this script: {e}")

    model = YOLO(args.model)

    for img_path in sorted(src.glob('*.*')):
        try:
            img = Image.open(img_path).convert('RGB')
        except Exception:
            continue
        results = model.predict(source=img, imgsz=640, conf=args.conf, device='cuda:0' if torch.cuda.is_available() else 'cpu')
        r = results[0]
        if not hasattr(r, 'boxes') or r.boxes is None:
            continue
        boxes = r.boxes
        xyxy = getattr(boxes, 'xyxy', None)
        confs = getattr(boxes, 'conf', None)
        cls = getattr(boxes, 'cls', None)

        # Convert to lists safely
        def to_list(attr):
            if attr is None:
                return []
            try:
                return attr.cpu().numpy().tolist()
            except Exception:
                try:
                    return attr.numpy().tolist()
                except Exception:
                    return list(attr)

        xyxy = to_list(xyxy)
        confs = to_list(confs)
        cls = to_list(cls)

        for i, box in enumerate(xyxy):
            x1, y1, x2, y2 = [int(round(v)) for v in box]
            crop = img.crop((x1, y1, x2, y2))
            cls_i = int(cls[i]) if i < len(cls) else 0
            save_crop(crop, out, img_path.name, cls_i, i)

    print(f"Exported crops to {out}")

if __name__ == '__main__':
    main()