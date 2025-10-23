import os
import cv2
import numpy as np
from PIL import Image
import pytesseract
from models import db, Coin
from .ml_model import get_model
import os


def detect_circles(image_gray):
    # HoughCircles expects 8-bit images. We'll preprocess first
    img = cv2.medianBlur(image_gray, 5)
    # Equalize to improve contrast for worn coins
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    img = clahe.apply(img)
    circles = cv2.HoughCircles(img, cv2.HOUGH_GRADIENT, dp=1.2, minDist=30,
                               param1=50, param2=28, minRadius=8, maxRadius=400)
    if circles is None:
        return []
    circles = np.uint16(np.around(circles))[0, :]
    # filter with simple NMS-like removal of overlapping small circles
    filtered = []
    for c in circles:
        keep = True
        for f in filtered:
            dx = int(c[0]) - int(f[0]); dy = int(c[1]) - int(f[1])
            dist = (dx*dx + dy*dy)**0.5
            if dist < min(c[2], f[2]) * 0.6:
                # keep larger radius
                if c[2] <= f[2]:
                    keep = False
                else:
                    filtered.remove(f)
        if keep:
            filtered.append(c)
    return filtered
    return circles


def crop_circle(img_color, circle):
    x, y, r = circle
    h, w = img_color.shape[:2]
    x1 = max(0, x - r)
    y1 = max(0, y - r)
    x2 = min(w, x + r)
    y2 = min(h, y + r)
    crop = img_color[y1:y2, x1:x2]
    return crop


def detect_by_contours(image_gray):
    # Fallback: detect circular-ish contours when Hough fails or misses overlapped coins.
    blur = cv2.GaussianBlur(image_gray, (5,5), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # morphological open to separate coins slightly
    kernel = np.ones((3,3), np.uint8)
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel, iterations=1)
    contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    circles = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 200:  # skip small noise
            continue
        (x, y), r = cv2.minEnclosingCircle(cnt)
        circles.append((int(x), int(y), int(r)))
    return circles


def ocr_year_and_mint(cropped_img):
    # Convert to PIL and grayscale for Tesseract
    pil = Image.fromarray(cv2.cvtColor(cropped_img, cv2.COLOR_BGR2RGB))
    gray = pil.convert('L')
    # Simple OCR to find 4-digit year
    text = pytesseract.image_to_string(gray, config='--psm 6')
    # find 4 digit year
    import re
    year = None
    mint = None
    m = re.search(r'(19|20)\d{2}', text)
    if m:
        year = m.group(0)
    # naive mint detection: look for letters like D, S, P near year
    m2 = re.search(r'\b([DSP])\b', text)
    if m2:
        mint = m2.group(1)
    return year, mint, text


def guess_coin_type_by_size(circle_radius, dpi_reference=300):
    # This is heuristic: relative radii map to US coin sizes if same camera distance.
    # We'll use relative thresholds: dime smallest, then penny, nickel, quarter, half, dollar.
    r = circle_radius
    if r < 18:
        return 'dime', 0.10
    if r < 28:
        return 'penny', 0.01
    if r < 36:
        return 'nickel', 0.05
    if r < 46:
        return 'quarter', 0.25
    if r < 60:
        return 'half', 0.50
    return 'dollar', 1.00


def process_image_save_coins(image_path, user):
    img_color = cv2.imread(image_path)
    if img_color is None:
        return []
    gray = cv2.cvtColor(img_color, cv2.COLOR_BGR2GRAY)
    # try ML model if configured
    circles = []
    model_path = os.environ.get('COIN_MODEL_PATH')
    if model_path:
        model = get_model(model_path)
        try:
            circles = model.detect(image_path)
        except Exception:
            circles = []
    if not circles:
        circles = detect_circles(gray)
    if not circles:
        # try contour-based fallback
        circles = detect_by_contours(gray)
    created = []
    base_dir = os.path.dirname(image_path)
    for i, c in enumerate(circles):
        crop = crop_circle(img_color, c)
        year, mint, ocr_text = ocr_year_and_mint(crop)
        coin_type, value = guess_coin_type_by_size(c[2])
        import time
        fname = f"coin_{user.id}_{int(time.time())}_{i}.png"
        save_path = os.path.join(base_dir, fname)
        cv2.imwrite(save_path, crop)
        # store only filename so it can be served from uploads route
        coin = Coin(user_id=user.id, coin_type=coin_type, year=year or '', mint=mint or '', value=value, image_path=fname)
        db.session.add(coin)
        created.append({'type': coin_type, 'year': year, 'mint': mint, 'value': value})
    db.session.commit()
    return created
