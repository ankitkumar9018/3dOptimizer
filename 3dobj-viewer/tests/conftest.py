"""Pytest configuration and fixtures."""

import pytest
from fastapi.testclient import TestClient

from viewer.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI application.

    Returns:
        TestClient: FastAPI test client
    """
    return TestClient(app)


@pytest.fixture
def sample_texture(tmp_path):
    """Create a sample texture file for testing.

    Args:
        tmp_path: Pytest temporary directory fixture

    Returns:
        Path: Path to the sample texture file
    """
    import io
    from PIL import Image

    # Create a simple 100x100 red image
    img = Image.new('RGB', (100, 100), color='red')
    img_path = tmp_path / "test_texture.png"

    img.save(img_path)
    return img_path
