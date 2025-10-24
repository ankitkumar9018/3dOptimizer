"""Tests for API endpoints."""

import io
from pathlib import Path

import pytest


class TestViewerRoutes:
    """Test viewer page routes."""

    def test_index_page(self, client):
        """Test that the index page loads successfully."""
        response = client.get("/")
        assert response.status_code == 200
        assert b"3D Object Viewer" in response.content

    def test_health_check(self, client):
        """Test the health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "app" in data
        assert "version" in data


class TestAPIRoutes:
    """Test API endpoints."""

    def test_model_info(self, client):
        """Test model info endpoint."""
        response = client.get("/api/model/info")
        # Will return 404 if model not copied yet, which is expected
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "name" in data
            assert "format" in data

    def test_list_textures(self, client):
        """Test texture listing endpoint."""
        response = client.get("/api/textures")
        assert response.status_code == 200
        data = response.json()
        assert "textures" in data
        assert isinstance(data["textures"], list)

    def test_upload_texture_invalid_type(self, client):
        """Test uploading an invalid file type."""
        # Create a fake text file
        files = {"file": ("test.txt", io.BytesIO(b"test content"), "text/plain")}
        response = client.post("/api/textures/upload", files=files)
        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]

    def test_upload_texture_too_large(self, client):
        """Test uploading a file that's too large."""
        # Create a file larger than 10MB
        large_content = b"x" * (11 * 1024 * 1024)
        files = {"file": ("large.png", io.BytesIO(large_content), "image/png")}
        response = client.post("/api/textures/upload", files=files)
        assert response.status_code == 400
        assert "too large" in response.json()["detail"]

    def test_delete_nonexistent_texture(self, client):
        """Test deleting a texture that doesn't exist."""
        response = client.delete("/api/textures/nonexistent.png")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]


class TestTextureUpload:
    """Test texture upload functionality."""

    @pytest.mark.asyncio
    async def test_upload_valid_texture(self, client):
        """Test uploading a valid PNG texture."""
        # Create a minimal valid PNG (1x1 transparent pixel)
        png_data = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01'
            b'\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
        )

        files = {"file": ("test_texture.png", io.BytesIO(png_data), "image/png")}
        response = client.post("/api/textures/upload", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["filename"] == "test_texture.png"
        assert "url" in data

        # Cleanup
        client.delete(f"/api/textures/{data['filename']}")


class TestConfiguration:
    """Test application configuration."""

    def test_settings_load(self):
        """Test that settings load correctly."""
        from viewer.config import settings

        assert settings.app_name == "3D Object Viewer"
        assert settings.port == 8000
        assert settings.base_dir.exists()

    def test_logging_setup(self):
        """Test that logging initializes without errors."""
        from viewer.utils.logger import setup_logging, get_logger

        setup_logging()
        logger = get_logger(__name__)
        assert logger is not None
