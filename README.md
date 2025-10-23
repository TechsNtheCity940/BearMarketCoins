# BearMarketCoins

Simple coin inventory app prototype. Upload images (or use camera on mobile) with multiple coins; the server will attempt to detect coin circles, crop them, run OCR for year/mint, and store entries under a user account.

Requirements
- Ubuntu-based system
- Python 3.10+
- system packages: tesseract-ocr, libopencv-dev (for headless opencv)

Quick setup

1. Install system deps:

```bash
sudo apt update
sudo apt install -y python3-pip python3-venv tesseract-ocr libglib2.0-0
```

2. Create venv and install Python deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Run the app:

```bash
export FLASK_APP=app.py
flask run --host=0.0.0.0
```

Notes
- This is a prototype. Detection and classification are heuristic and will not be accurate for all images. For production use consider training a dedicated classifier or using a vision API.
# BearMarketCoins
A trading platform to sell, trade, track and log your coin collection.
