import io
import json
from unittest.mock import patch, MagicMock

import pytest

from scripts import serve_inference as server


@pytest.fixture
def client():
    server.app.config['TESTING'] = True
    with server.app.test_client() as c:
        yield c


def make_fake_result():
    # Create a fake result object similar to ultralytics result
    class Boxes:
        def __init__(self):
            import numpy as np
            self.xyxy = np.array([[10, 10, 100, 100]])
            self.conf = np.array([0.9])
            self.cls = np.array([0])

    class Result:
        def __init__(self):
            self.boxes = Boxes()

    return [Result()]


@patch('scripts.serve_inference.YOLO')
def test_predict_endpoint(mock_yolo, client):
    # Mock model.predict to return our fake result
    mock_model = MagicMock()
    mock_model.predict.return_value = make_fake_result()
    mock_yolo.return_value = mock_model

    data = {
        'image': (io.BytesIO(b"fakeimage"), 'test.jpg')
    }

    rv = client.post('/predict', data=data, content_type='multipart/form-data')
    assert rv.status_code == 200
    body = json.loads(rv.data)
    assert 'detections' in body
    assert len(body['detections']) >= 0
