from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
import json

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)


class Coin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # allow nullable during test insertion flows where the user may not be flushed yet
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    coin_type = db.Column(db.String(50))
    year = db.Column(db.String(10))
    mint = db.Column(db.String(10))
    value = db.Column(db.Float)
    image_path = db.Column(db.String(200))
    needs_review = db.Column(db.Boolean, default=False)
    analysis = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('coins', lazy=True))


class ImageAnnotation(db.Model):
    """Stores image annotations for dataset building."""
    id = db.Column(db.Integer, primary_key=True)
    image_path = db.Column(db.String(200), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # JSON array of annotations: [{"bbox": [x,y,w,h], "coin_type": "...", "year_visible": bool, "mint_visible": bool}, ...]
    annotations = db.Column(db.Text, default='[]')
    exported = db.Column(db.Boolean, default=False)  # track if included in YOLO/COCO export

    user = db.relationship('User', backref=db.backref('annotations', lazy=True))

    def get_annotations(self):
        return json.loads(self.annotations)

    def set_annotations(self, anns):
        self.annotations = json.dumps(anns)
        self.updated_at = datetime.utcnow()

    def to_yolo(self, img_width, img_height):
        """Convert annotations to YOLO format: class x_center y_center width height (normalized)."""
        lines = []
        coin_types = ['penny', 'nickel', 'dime', 'quarter', 'half', 'dollar']
        for ann in self.get_annotations():
            bbox = ann['bbox']
            x, y, w, h = bbox
            # normalize coords
            x_center = (x + w/2) / img_width
            y_center = (y + h/2) / img_height
            width = w / img_width
            height = h / img_height
            # class index (default 0 for 'coin' if no type or unknown)
            class_idx = coin_types.index(ann.get('coin_type', 'penny')) if ann.get('coin_type') in coin_types else 0
            lines.append(f"{class_idx} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
        return '\n'.join(lines)
