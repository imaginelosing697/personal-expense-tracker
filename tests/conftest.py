import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    """Create a fresh Flask app with an isolated in-memory database per test."""
    application = create_app("testing")
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()
