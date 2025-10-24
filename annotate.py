"""Annotation endpoints and export utilities."""
import os
import json
import shutil
from PIL import Image
import cv2
import numpy as np
from flask import Blueprint, request, jsonify, send_file
from flask_login import login_required, current_user
from models import db, ImageAnnotation
from utils.image import detect_circles, detect_by_contours
from io import BytesIO
import zipfile

bp = Blueprint('annotate', __name__, url_prefix='/api')

def ensure_annotation_dirs():
    """Create directories for annotation dataset if they don't exist."""
    dirs = ['annotations/images/train', 'annotations/images/val',
            'annotations/labels/train', 'annotations/labels/val']
    for d in dirs:
        os.makedirs(d, exist_ok=True)
    return dirs

@bp.route('/upload', methods=['POST'])
@login_required
def upload_image():
    if 'file' not in request.files:
        return jsonify({'error': 'No file'}), 400
    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'No filename'}), 400
    
    # Save to annotations/images
    ensure_annotation_dirs()
    filename = f"user_{current_user.id}_{file.filename}"
    path = os.path.join('annotations/images/train', filename)
    file.save(path)
    
    return jsonify({'filename': filename})

@bp.route('/detect/<image_id>', methods=['GET'])
@login_required
def detect_coins(image_id):
    """Auto-detect coins in image using OpenCV pipeline."""
    path = os.path.join('annotations/images/train', image_id)
    if not os.path.exists(path):
        return jsonify({'error': 'Image not found'}), 404
    
    img = cv2.imread(path)
    if img is None:
        return jsonify({'error': 'Invalid image'}), 400
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    
    # Try both detection methods
    circles = detect_circles(gray)
    if not circles:
        circles = detect_by_contours(gray)
    
    # Convert to normalized coordinates
    boxes = []
    for x, y, r in circles:
        # Convert circle to box
        x1 = max(0, x - r)
        y1 = max(0, y - r)
        x2 = min(w, x + r)
        y2 = min(h, y + r)
        
        # Normalize coordinates
        boxes.append({
            'x': float(x1) / w,
            'y': float(y1) / h,
            'width': float(x2 - x1) / w,
            'height': float(y2 - y1) / h
        })
    
    return jsonify({'boxes': boxes})

@bp.route('/annotate', methods=['POST'])
@login_required
def save_annotations():
    """Save or update annotations for an image."""
    data = request.json
    if not data or 'image_id' not in data or 'annotations' not in data:
        return jsonify({'error': 'Missing data'}), 400
    
    image_id = data['image_id']
    path = os.path.join('annotations/images/train', image_id)
    if not os.path.exists(path):
        return jsonify({'error': 'Image not found'}), 404
    
    # Create or update annotation
    ann = ImageAnnotation.query.filter_by(
        image_path=image_id,
        user_id=current_user.id
    ).first()
    
    if not ann:
        ann = ImageAnnotation(
            image_path=image_id,
            user_id=current_user.id
        )
    
    ann.set_annotations(data['annotations'])
    db.session.add(ann)
    db.session.commit()
    
    return jsonify({'status': 'saved'})

@bp.route('/export', methods=['GET'])
@login_required
def export_dataset():
    """Export dataset as zip with images and YOLO labels."""
    annotations = ImageAnnotation.query.filter_by(
        user_id=current_user.id
    ).all()
    
    if not annotations:
        return jsonify({'error': 'No annotations'}), 404
    
    # Create a zip file in memory
    memory_file = BytesIO()
    with zipfile.ZipFile(memory_file, 'w') as zf:
        # Add dataset.yaml
        yaml_content = f"""
path: ./
train: images/train
val: images/val

names:
  0: penny
  1: nickel
  2: dime
  3: quarter
  4: half
  5: dollar
        """.strip()
        zf.writestr('dataset.yaml', yaml_content)
        
        # Add images and labels
        for ann in annotations:
            img_path = os.path.join('annotations/images/train', ann.image_path)
            if not os.path.exists(img_path):
                continue
            
            # Get image dimensions for normalization
            img = Image.open(img_path)
            w, h = img.size
            
            # Add image
            zf.write(img_path, f'images/train/{ann.image_path}')
            
            # Add YOLO label file
            label_content = ann.to_yolo(w, h)
            label_path = f'labels/train/{os.path.splitext(ann.image_path)[0]}.txt'
            zf.writestr(label_path, label_content)
            
            # Mark as exported
            ann.exported = True
    
    db.session.commit()
    
    # Return zip file
    memory_file.seek(0)
    return send_file(
        memory_file,
        mimetype='application/zip',
        as_attachment=True,
        download_name='coin_dataset.zip'
    )