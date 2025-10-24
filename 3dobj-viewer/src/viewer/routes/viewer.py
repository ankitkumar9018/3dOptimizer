"""Routes for serving the 3D viewer interface."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from viewer.config import settings
from viewer.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory=str(settings.templates_dir))


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main 3D viewer page.

    Args:
        request: FastAPI request object

    Returns:
        HTML response with the viewer interface
    """
    logger.info("Serving 3D viewer page")
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "version": settings.app_version,
        },
    )


@router.get("/health")
async def health_check():
    """Health check endpoint for monitoring.

    Returns:
        Status information
    """
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }
