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


@patch('scripts.serve_inference.get_model')
def test_predict_with_mock(get_model_mock, client):
    mock_model = MagicMock()
    mock_model.predict.return_value = make_fake_result()
    get_model_mock.return_value = mock_model

    data = {'image': (io.BytesIO(b'fakejpegdata'), 'test.jpg')}
    rv = client.post('/predict', data=data, content_type='multipart/form-data')
    assert rv.status_code == 200
    body = rv.get_json()
    assert 'detections' in body
    assert len(body['detections']) == 1
    det = body['detections'][0]
    assert det['confidence'] > 0
    assert 'box' in det
