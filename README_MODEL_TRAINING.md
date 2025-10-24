Local training & inference instructions

This file explains how to train the YOLOv8 localization model locally (GPU preferred) and how to run a lightweight inference server.

Prerequisites
- Python 3.10+ (this repo uses a venv at /.venv)
- Install dependencies in the repo venv:

```bash
/workspaces/BearMarketCoins/.venv/bin/python -m pip install -r requirements.txt
# If you don't have a requirements file, install:
/workspaces/BearMarketCoins/.venv/bin/python -m pip install ultralytics flask torch
```

Training (GPU-first, fallback to CPU)

1. Ensure your dataset YAML points to your dataset. Edit `data/coin_dataset.yaml` and set `path:` to the root of your dataset and `train:` and `val:` to image directories (relative to path).

2. Run training. The provided script `scripts/train_yolo_auto.py` automatically uses GPU if available and falls back to CPU otherwise.

```bash
# Example: run 50 epochs with a batch size tuned for your GPU
/workspaces/BearMarketCoins/.venv/bin/python scripts/train_yolo_auto.py --data data/coin_dataset.yaml --epochs 50 --batch 32

# If you want to force CPU:
/workspaces/BearMarketCoins/.venv/bin/python -c "from ultralytics import YOLO; model=YOLO('yolov8n.pt'); model.train(data='data/coin_dataset.yaml', epochs=50, batch=16, device='cpu')"
```

Notes and tips
- On GPU, increase batch size until you hit memory limits.
- If training is slow or OOM, reduce `--batch` and `--imgsz`.
- Check runs and metrics at `runs/detect/train` (or as printed by Ultralytics).

Inference server
- A lightweight Flask server is provided in `scripts/serve_inference.py`. It auto-selects GPU if available.
- It expects either a trained model at `runs/detect/train/weights/best.pt` or will use `yolov8n.pt`.

```bash
# Start server
/workspaces/BearMarketCoins/.venv/bin/python scripts/serve_inference.py

# Example curl call
curl -X POST -F "image=@/path/to/photo.jpg" http://127.0.0.1:5000/predict
```

Next steps
- Run training on your local machine (GPU).
- Once you have a trained `best.pt`, use the inference server for quick API integration.
- If you'd like, I can add automatic batch-size tuning and GPU memory checks before training.