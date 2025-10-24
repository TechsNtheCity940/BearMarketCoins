#!/usr/bin/env python3
"""
Minimal crop/label UI for classifier data refinement and augmentation.
Launches a simple Flask app to review, label, and augment crops.
"""
from flask import Flask, request, render_template_string, send_file, redirect, url_for
from pathlib import Path
from PIL import Image
import io
import os

app = Flask(__name__)
CROP_DIR = 'data/classifier_dataset/train/class_0'  # Example path
LABELS = ['class_0', 'class_1', 'class_2']

@app.route('/')
def index():
    crops = list(Path(CROP_DIR).glob('*.jpg'))
    return render_template_string('''
    <h1>Crop Label UI</h1>
    {% for crop in crops %}
      <div>
        <img src="/crop/{{crop.name}}" width="128"><br>
        <form method="post" action="/label/{{crop.name}}">
          {% for label in labels %}
            <button name="label" value="{{label}}">{{label}}</button>
          {% endfor %}
        </form>
      </div>
    {% endfor %}
    ''', crops=crops, labels=LABELS)

@app.route('/crop/<name>')
def crop_img(name):
    path = Path(CROP_DIR) / name
    img = Image.open(path)
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    buf.seek(0)
    return send_file(buf, mimetype='image/jpeg')

@app.route('/label/<name>', methods=['POST'])
def label_crop(name):
    label = request.form['label']
    src = Path(CROP_DIR) / name
    dst_dir = Path(CROP_DIR).parent / label
    dst_dir.mkdir(exist_ok=True)
    dst = dst_dir / name
    os.rename(src, dst)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
