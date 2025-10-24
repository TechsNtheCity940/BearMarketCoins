# runtime patch: attach ImageAnnotation model to existing models module if missing
from datetime import datetime
import json

try:
    import models
    from flask_sqlalchemy import SQLAlchemy
    db = models.db
    if not hasattr(models, 'ImageAnnotation'):
        class ImageAnnotation(db.Model):
            __tablename__ = 'image_annotation'
            id = db.Column(db.Integer, primary_key=True)
            image_path = db.Column(db.String(200), nullable=False)
            user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
            created_at = db.Column(db.DateTime, default=datetime.utcnow)
            updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
            annotations = db.Column(db.Text, default='[]')
            exported = db.Column(db.Boolean, default=False)

            user = db.relationship('User', backref=db.backref('annotations', lazy=True))

            def get_annotations(self):
                return json.loads(self.annotations)

            def set_annotations(self, anns):
                self.annotations = json.dumps(anns)
                self.updated_at = datetime.utcnow()

            def to_yolo(self, img_width, img_height):
                lines = []
                coin_types = ['penny', 'nickel', 'dime', 'quarter', 'half', 'dollar']
                for ann in self.get_annotations():
                    bbox = ann['bbox']
                    x, y, w, h = bbox
                    x_center = (x + w/2) / img_width
                    y_center = (y + h/2) / img_height
                    width = w / img_width
                    height = h / img_height
                    class_idx = coin_types.index(ann.get('coin_type', 'penny')) if ann.get('coin_type') in coin_types else 0
                    lines.append(f"{class_idx} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
                return '\n'.join(lines)

        models.ImageAnnotation = ImageAnnotation
except Exception:
    # fail silently if models isn't importable at site import time
    pass
