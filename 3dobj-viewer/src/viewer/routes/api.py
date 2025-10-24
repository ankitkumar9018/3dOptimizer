"""API routes for texture management and model operations."""

import shutil
from pathlib import Path
from typing import Annotated

import aiofiles
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from viewer.config import settings
from viewer.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api")


@router.post("/textures/upload")
async def upload_texture(file: Annotated[UploadFile, File(description="Texture image file")]):
    """Upload a texture file to replace model textures.

    Args:
        file: Uploaded image file

    Returns:
        Upload status and file information

    Raises:
        HTTPException: If file type is invalid or upload fails
    """
    logger.info(f"Texture upload requested: {file.filename}")

    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in settings.allowed_extensions:
        logger.warning(f"Invalid file extension: {file_ext}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(settings.allowed_extensions)}",
        )

    # Validate file size
    contents = await file.read()
    if len(contents) > settings.max_upload_size:
        logger.warning(f"File too large: {len(contents)} bytes")
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {settings.max_upload_size / 1024 / 1024}MB",
        )

    # Save file
    try:
        file_path = settings.uploads_dir / file.filename
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(contents)

        logger.info(f"Texture uploaded successfully: {file.filename}")
        return {
            "status": "success",
            "filename": file.filename,
            "size": len(contents),
            "url": f"/uploads/{file.filename}",
        }
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail="Upload failed")


@router.get("/textures")
async def list_textures():
    """List all available texture files.

    Returns:
        List of texture files with metadata
    """
    textures = []

    # List uploaded textures
    for file_path in settings.uploads_dir.glob("*"):
        if file_path.is_file() and file_path.suffix.lower() in settings.allowed_extensions:
            textures.append(
                {
                    "name": file_path.name,
                    "size": file_path.stat().st_size,
                    "url": f"/uploads/{file_path.name}",
                    "type": "uploaded",
                }
            )

    # List original model textures
    if settings.models_dir.exists():
        for file_path in (settings.models_dir / "tex").glob("*.png"):
            if file_path.is_file():
                textures.append(
                    {
                        "name": file_path.name,
                        "size": file_path.stat().st_size,
                        "url": f"/static/models/tex/{file_path.name}",
                        "type": "original",
                    }
                )

    logger.info(f"Listed {len(textures)} textures")
    return {"textures": textures}


@router.delete("/textures/{filename}")
async def delete_texture(filename: str):
    """Delete an uploaded texture file.

    Args:
        filename: Name of the texture file to delete

    Returns:
        Deletion status

    Raises:
        HTTPException: If file not found or deletion fails
    """
    file_path = settings.uploads_dir / filename

    if not file_path.exists():
        logger.warning(f"Texture not found: {filename}")
        raise HTTPException(status_code=404, detail="Texture not found")

    try:
        file_path.unlink()
        logger.info(f"Texture deleted: {filename}")
        return {"status": "success", "message": f"Deleted {filename}"}
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        raise HTTPException(status_code=500, detail="Delete failed")


@router.get("/model/info")
async def model_info():
    """Get information about the loaded 3D model.

    Returns:
        Model metadata
    """
    model_path = settings.models_dir / "20251021_DEINS_Card.gltf"

    if not model_path.exists():
        raise HTTPException(status_code=404, detail="Model not found")

    return {
        "name": "DEINS Collectible Card",
        "format": "glTF 2.0",
        "file": "20251021_DEINS_Card.gltf",
        "url": "/static/models/20251021_DEINS_Card.gltf",
        "textures": [
            "AssetVisual.png",
            "CollectionName.png",
            "AssetTokenName.png",
            "Global_NameKunde.png",
            "Global_LogoKunde.png",
            "Global_LogoSponsor.png",
            "SouvenirInfo_1.png",
            "SouvenirInfo_2.png",
            "RarityBezeichnung_2.png",
            "Global_CollectionActive.png",
        ],
    }
