import tempfile
import os
import pytest

from app import app as flask_app
from models import db


@pytest.fixture
def app():
    # configure app for testing
    flask_app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'UPLOAD_FOLDER': tempfile.mkdtemp(prefix='uploads_test_')
    })

    # create database tables
    with flask_app.app_context():
        # reinitialize SQLAlchemy for testing in-memory DB to avoid using production file DB
        flask_app.extensions.pop('sqlalchemy', None)
        db.init_app(flask_app)
        db.create_all()
        yield flask_app

    # teardown: remove upload folder
    try:
        os.rmdir(flask_app.config['UPLOAD_FOLDER'])
    except Exception:
        pass


@pytest.fixture
def client(app):
    return app.test_client()
