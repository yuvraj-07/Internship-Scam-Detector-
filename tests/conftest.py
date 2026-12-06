"""Pytest configuration and shared fixtures."""

import pytest
from app import create_app


@pytest.fixture
def app():
    """Create and configure a Flask application instance for testing."""
    test_app = create_app({"TESTING": True})
    return test_app


@pytest.fixture
def client(app):
    """Provide a test client for the application."""
    return app.test_client()
