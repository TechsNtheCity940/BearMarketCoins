import pytest
from models import ImageAnnotation, User, db
import json
import os

def test_image_annotation_model(app):
    """Test ImageAnnotation model methods."""
    with app.app_context():
        user = User(username='test')
        ann = ImageAnnotation(
            image_path='test.jpg',
            user_id=1,
            annotations=json.dumps([
                {
                    'bbox': [0.1, 0.2, 0.3, 0.4],
                    'coin_type': 'penny',
                    'year_visible': True,
                    'mint_visible': False
                }
            ])
        )
        
        # Test annotation getter/setter
        assert len(ann.get_annotations()) == 1
        assert ann.get_annotations()[0]['coin_type'] == 'penny'
        
        # Test YOLO format conversion
        yolo = ann.to_yolo(100, 100)  # 100x100 image
        lines = yolo.split('\n')
        assert len(lines) == 1
        
        # Parse YOLO line: class x_center y_center width height
        parts = lines[0].split()
        assert len(parts) == 5
        assert parts[0] == '0'  # penny class index
        
        # Check normalized coordinates
        x_center, y_center, width, height = map(float, parts[1:])
        assert 0 <= x_center <= 1
        assert 0 <= y_center <= 1
        assert 0 <= width <= 1
        assert 0 <= height <= 1

def test_annotation_export(client, app):
    """Test dataset export endpoint."""
    # Create test image and annotation
    os.makedirs('annotations/images/train', exist_ok=True)
    with open('annotations/images/train/test.jpg', 'wb') as f:
        f.write(b'fake image data')
    
    with app.app_context():
        user = User(username='test')
        db.session.add(user)
        
        ann = ImageAnnotation(
            image_path='test.jpg',
            user_id=user.id,
            annotations=json.dumps([
                {
                    'bbox': [0.1, 0.2, 0.3, 0.4],
                    'coin_type': 'penny',
                    'year_visible': True,
                    'mint_visible': False
                }
            ])
        )
        db.session.add(ann)
        db.session.commit()
    
    # Test export endpoint
    with client:
        # Login
        client.post('/login', data={'username': 'test'})
        
        # Export dataset
        response = client.get('/api/export')
        assert response.status_code == 200
        assert response.mimetype == 'application/zip'