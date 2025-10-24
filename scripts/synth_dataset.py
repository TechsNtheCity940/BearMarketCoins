"""
Synthetic coin dataset generator.
Generates simple coin-like circles with variations in size, rotation, lighting and saves YOLO labels.
This is for bootstrapping a localization model; these synthetic images are not a replacement for real photographs but help a model learn basic circle detection and scale.

Usage: python scripts/synth_dataset.py --out data/synth --count 1000
"""
import os
import argparse
import random
from PIL import Image, ImageDraw, ImageFilter, ImageOps
import math

COIN_COLORS = [(220, 180, 100), (180, 150, 120), (200, 200, 200), (235, 190, 160)]


def draw_coin(draw, cx, cy, r, color):
    bbox = [cx - r, cy - r, cx + r, cy + r]
    draw.ellipse(bbox, fill=color)
    # add rim highlight
    draw.ellipse([cx - r*0.9, cy - r*0.9, cx + r*0.9, cy + r*0.9], outline=(255,255,255,60))


def random_background(w, h):
    # textured background
    img = Image.new('RGB', (w, h), (180, 180, 180))
    draw = ImageDraw.Draw(img)
    for _ in range(int(w*h*0.001)):
        x = random.randint(0, w)
        y = random.randint(0, h)
        col = tuple([random.randint(160, 220) for _ in range(3)])
        draw.rectangle([x, y, x+1, y+1], fill=col)
    return img


def generate_image(w, h, max_coins=5):
    img = random_background(w, h)
    draw = ImageDraw.Draw(img)
    count = random.randint(1, max_coins)
    boxes = []
    for _ in range(count):
        r = random.randint(20, min(w, h)//6)
        cx = random.randint(r, w - r)
        cy = random.randint(r, h - r)
        color = random.choice(COIN_COLORS)
        # slight rotation effect by drawing an oval and rotating
        coin = Image.new('RGBA', (r*2, r*2), (0,0,0,0))
        cd = ImageDraw.Draw(coin)
        cd.ellipse([0,0,r*2,r*2], fill=color)
        angle = random.uniform(0, 360)
        coin = coin.rotate(angle, resample=Image.BICUBIC, expand=1)
        # paste with alpha
        px = cx - coin.width//2
        py = cy - coin.height//2
        img.paste(coin, (px, py), coin)
        
        # lighting effect
        shaded = Image.new('L', (coin.width, coin.height), 0)
        sd = ImageDraw.Draw(shaded)
        sd.ellipse([0,0,coin.width,coin.height], fill=180)
        shaded = shaded.filter(ImageFilter.GaussianBlur(radius=r/4))
        img.paste(ImageOps.colorize(shaded, (0,0,0), (40,40,40)), (px, py), shaded)
        
        boxes.append((px, py, coin.width, coin.height))
    # add noise
    img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0,1.2)))
    return img, boxes


def main(out_dir, count, w=640, h=480):
    images_dir = os.path.join(out_dir, 'images')
    labels_dir = os.path.join(out_dir, 'labels')
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(labels_dir, exist_ok=True)
    for i in range(count):
        img, boxes = generate_image(w, h)
        fname = f'synth_{i:05d}.jpg'
        path = os.path.join(images_dir, fname)
        img.save(path, quality=85)
        # produce YOLO labels (class 0 for coin)
        lines = []
        for (x, y, bw, bh) in boxes:
            x_center = (x + bw/2) / w
            y_center = (y + bh/2) / h
            width = bw / w
            height = bh / h
            lines.append(f"0 {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
        label_path = os.path.join(labels_dir, os.path.splitext(fname)[0] + '.txt')
        with open(label_path, 'w') as f:
            f.write('\n'.join(lines))
    print(f'Generated {count} synthetic images in {out_dir}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='data/synth', help='output directory')
    parser.add_argument('--count', type=int, default=500, help='number of images')
    args = parser.parse_args()
    main(args.out, args.count)
