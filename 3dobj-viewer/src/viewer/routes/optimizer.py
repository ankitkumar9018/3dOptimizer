"""API routes for 3D model optimization."""

import tempfile
from pathlib import Path
from typing import Annotated

import aiofiles
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from viewer.config import settings
from viewer.services.gltf_parser import check_gltf_complete, parse_gltf_dependencies
from viewer.services.optimization import OptimizationPreset, optimization_service
from viewer.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/optimize")


@router.post("/upload")
async def upload_model(file: Annotated[UploadFile, File(description="3D model file (GLTF/GLB)")]):
    """Upload a 3D model for optimization.

    Args:
        file: Uploaded GLTF or GLB file

    Returns:
        Upload status and model statistics

    Raises:
        HTTPException: If file type is invalid or upload fails
    """
    logger.info(f"Model upload requested: {file.filename}")

    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    allowed_extensions = {".gltf", ".glb"}

    if file_ext not in allowed_extensions:
        logger.warning(f"Invalid file extension: {file_ext}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}",
        )

    # Read file contents
    contents = await file.read()

    # Check file size (max 500MB for models)
    max_size = 500 * 1024 * 1024
    if len(contents) > max_size:
        logger.warning(f"File too large: {len(contents)} bytes")
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: 500MB",
        )

    try:
        # Save to uploads directory
        file_path = settings.uploads_dir / file.filename
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(contents)

        logger.info(f"Model uploaded successfully: {file.filename}")

        # Get model statistics
        stats = optimization_service.get_model_stats(file_path)

        return {
            "status": "success",
            "filename": file.filename,
            "size": len(contents),
            "size_mb": round(len(contents) / (1024 * 1024), 2),
            "url": f"/uploads/{file.filename}",
            "stats": stats,
        }

    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail="Upload failed")


@router.post("/upload-with-assets")
async def upload_model_with_assets(
    files: list[UploadFile] = File(description="Multiple files (GLTF + dependencies)")
):
    """Upload GLTF/GLB model with all its asset dependencies.

    Handles folder uploads with proper structure (tex/ subfolder, etc.)

    Args:
        files: List of uploaded files (GLTF + bin + textures)

    Returns:
        Upload status, dependency check, and file information

    Raises:
        HTTPException: If no GLTF/GLB file found or upload fails
    """
    logger.info(f"Multi-file upload requested: {len(files)} files")

    # Find the main GLTF/GLB file
    main_file = None
    for file in files:
        ext = Path(file.filename).suffix.lower()
        if ext in [".gltf", ".glb"]:
            main_file = file
            break

    if not main_file:
        raise HTTPException(
            status_code=400,
            detail="No GLTF or GLB file found in upload"
        )

    # Detect and strip common root folder from folder uploads
    # When using webkitdirectory, browser sends paths like: folder_name/file.gltf
    # We need to strip the folder_name part
    file_paths = [file.filename for file in files]
    common_root = None

    # Check if all files have a common root folder
    if len(file_paths) > 1:
        # Get first path component from each file
        path_parts = [Path(fp).parts for fp in file_paths if '/' in fp or '\\' in fp]
        if path_parts and len(path_parts) == len(file_paths):
            # All files have at least one path separator
            first_components = [parts[0] for parts in path_parts]
            if len(set(first_components)) == 1:
                # All files share the same root folder
                common_root = first_components[0]
                logger.info(f"Detected common root folder: {common_root}")

    try:
        # Create unique directory for this model
        import uuid
        upload_id = uuid.uuid4().hex[:8]
        model_dir = settings.uploads_dir / upload_id
        model_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Created upload directory: {upload_id}")

        # Helper function to strip common root folder
        def strip_root_folder(filename: str) -> str:
            """Strip common root folder from filename if present."""
            if common_root:
                path = Path(filename)
                if len(path.parts) > 0 and path.parts[0] == common_root:
                    # Remove first component
                    return str(Path(*path.parts[1:]))
            return filename

        # First pass: save main GLTF/GLB file and get its dependencies
        saved_files = []
        main_file_path = None
        gltf_dependencies = {}

        # Save the main GLTF/GLB file first
        clean_main_filename = strip_root_folder(main_file.filename)
        main_file_path = model_dir / clean_main_filename

        # Create parent directories if needed
        main_file_path.parent.mkdir(parents=True, exist_ok=True)

        main_contents = await main_file.read()
        async with aiofiles.open(main_file_path, "wb") as f:
            await f.write(main_contents)
        saved_files.append(clean_main_filename)
        logger.info(f"Saved main file: {clean_main_filename} (original: {main_file.filename}, {len(main_contents)} bytes)")

        # Parse GLTF dependencies to know expected paths
        if main_file_path.suffix.lower() == ".gltf":
            dependencies = parse_gltf_dependencies(main_file_path)
            gltf_dependencies = {Path(dep).name: dep for dep in dependencies.get("all_files", [])}
            logger.info(f"GLTF expects {len(gltf_dependencies)} dependencies with paths: {list(gltf_dependencies.values())}")

        # Second pass: save other files, placing them in correct subdirectories
        for file in files:
            if file.filename == main_file.filename:
                continue  # Already saved

            # Strip root folder from filename
            clean_filename = strip_root_folder(file.filename)
            file_basename = Path(clean_filename).name

            # Check if this file is referenced in GLTF dependencies
            if file_basename in gltf_dependencies:
                # Use the path from GLTF file
                relative_path = gltf_dependencies[file_basename]
                logger.info(f"Matched dependency: {file_basename} -> {relative_path}")
            else:
                # Not in GLTF or GLB file, use cleaned path
                relative_path = clean_filename

            file_path = model_dir / relative_path

            # Create subdirectories if needed (e.g., tex/)
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Save file
            contents = await file.read()
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(contents)

            saved_files.append(relative_path)
            logger.info(f"Saved: {relative_path} (original: {file.filename}, {len(contents)} bytes)")

        # For GLTF files, check dependencies
        dependencies_check = None
        if main_file_path.suffix.lower() == ".gltf":
            dependencies = parse_gltf_dependencies(main_file_path)
            dependencies_check = check_gltf_complete(main_file_path, model_dir)

            logger.info(
                f"GLTF dependencies: {dependencies['count']} total, "
                f"{len(dependencies_check.get('missing', []))} missing"
            )

        # Get stats
        stats = optimization_service.get_model_stats(main_file_path)

        response = {
            "status": "success",
            "upload_id": upload_id,
            "main_file": clean_main_filename,
            "files_uploaded": len(saved_files),
            "saved_files": saved_files,
            "size_mb": stats.get("file_size_mb", 0),
            "stats": stats,
        }

        # Add dependency info for GLTF
        if dependencies_check:
            response["dependencies"] = {
                "complete": dependencies_check["complete"],
                "missing": dependencies_check.get("missing", []),
                "found": dependencies_check.get("found", []),
                "total": dependencies_check.get("total", 0),
            }

            if not dependencies_check["complete"]:
                response["status"] = "incomplete"
                response["message"] = f"Missing {len(dependencies_check['missing'])} dependencies"

        return response

    except Exception as e:
        logger.error(f"Multi-file upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/preset/{preset}")
async def optimize_preset(
    preset: OptimizationPreset,
    upload_id: Annotated[str, Form(description="Upload ID or filename")],
    main_file: Annotated[str, Form(description="Main GLTF/GLB filename")],
    output_format: Annotated[str, Form(description="Output format (glb or gltf)")] = "glb",
    lossy: Annotated[bool, Form(description="Enable lossy compression (smaller files with quality loss)")] = False,
):
    """Optimize model using a preset configuration.

    Args:
        preset: Optimization preset (aggressive/balanced/quality)
        upload_id: Upload ID (folder name) or direct filename
        main_file: Main GLTF/GLB filename within the upload
        output_format: Output format (glb or gltf), default glb
        lossy: Enable lossy compression (default False)

    Returns:
        Optimization results and statistics

    Raises:
        HTTPException: If file not found or optimization fails
    """
    logger.info(f"Optimization requested: {upload_id}/{main_file} with preset {preset}, output format: {output_format}, lossy: {lossy}")

    # Validate output format
    if output_format not in ["glb", "gltf"]:
        raise HTTPException(status_code=400, detail="Invalid output format. Must be 'glb' or 'gltf'")

    # Check if this is a folder-based upload (has upload_id)
    model_dir = settings.uploads_dir / upload_id
    if model_dir.is_dir():
        # Folder upload - find the main file
        input_path = model_dir / main_file
    else:
        # Legacy single-file upload
        input_path = settings.uploads_dir / upload_id

    if not input_path.exists():
        logger.warning(f"File not found: {input_path}")
        raise HTTPException(status_code=404, detail="Model file not found")

    try:
        # Create output filename with correct extension
        stem = input_path.stem
        output_filename = f"{stem}_optimized_{preset.value}.{output_format}"

        # Output goes in same directory as input
        if model_dir.is_dir():
            output_path = model_dir / output_filename
        else:
            output_path = settings.uploads_dir / output_filename

        # Perform optimization (working directory is the model folder)
        if model_dir.is_dir():
            # For folder uploads, run optimization from the model directory
            # so it can find all dependencies
            result = optimization_service.optimize_preset_in_dir(
                input_path, output_path, preset, working_dir=model_dir, output_format=output_format, lossy=lossy
            )
        else:
            result = optimization_service.optimize_preset(input_path, output_path, preset, output_format=output_format, lossy=lossy)

        if not result.get("success"):
            raise HTTPException(status_code=500, detail=result.get("error", "Optimization failed"))

        logger.info(f"Optimization completed: {output_filename}")

        # Return URL relative to uploads directory
        if model_dir.is_dir():
            output_url = f"/uploads/{upload_id}/{output_filename}"
        else:
            output_url = f"/uploads/{output_filename}"

        return {
            **result,
            "output_filename": output_filename,
            "output_url": output_url,
            "upload_id": upload_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimization error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/target-size")
async def optimize_target_size(
    filename: Annotated[str, Form(description="Filename to optimize")],
    target_mb: Annotated[float, Form(description="Target file size in MB")],
):
    """Optimize model to target file size.

    Args:
        filename: Name of uploaded file
        target_mb: Target file size in MB

    Returns:
        Optimization results

    Raises:
        HTTPException: If file not found or optimization fails
    """
    logger.info(f"Target size optimization: {filename} to {target_mb} MB")

    input_path = settings.uploads_dir / filename

    if not input_path.exists():
        raise HTTPException(status_code=404, detail="Model file not found")

    if target_mb <= 0 or target_mb > 500:
        raise HTTPException(status_code=400, detail="Target size must be between 0 and 500 MB")

    try:
        output_filename = f"{input_path.stem}_optimized_target.glb"
        output_path = settings.uploads_dir / output_filename

        result = optimization_service.optimize_to_target_size(input_path, output_path, target_mb)

        return {
            **result,
            "output_filename": output_filename,
            "output_url": f"/uploads/{output_filename}",
        }

    except Exception as e:
        logger.error(f"Target size optimization error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{filename}")
async def get_model_stats(filename: str):
    """Get statistics for a model file.

    Args:
        filename: Name of the model file

    Returns:
        Model statistics
    """
    file_path = settings.uploads_dir / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Model file not found")

    try:
        stats = optimization_service.get_model_stats(file_path)
        return {"filename": filename, "stats": stats}

    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{filename:path}")
async def download_optimized(filename: str):
    """Download an optimized model file.

    For GLB files: Returns the single file
    For GLTF files: Returns a ZIP containing GLTF + all dependencies

    Args:
        filename: Name of the file to download

    Returns:
        File download response
    """
    # Handle both direct filenames and upload_id/filename paths
    # Try direct path first
    file_path = settings.uploads_dir / filename

    # If not found, try as upload_id/filename pattern
    if not file_path.exists() and "/" in filename:
        parts = filename.split("/")
        file_path = settings.uploads_dir / parts[0] / parts[1]

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    # Check if it's a GLTF file with external dependencies
    if file_path.suffix.lower() == ".gltf":
        # Create a ZIP file containing GLTF + dependencies
        import zipfile
        from viewer.services.gltf_parser import parse_gltf_dependencies

        try:
            # Parse dependencies
            deps = parse_gltf_dependencies(file_path)
            base_dir = file_path.parent

            # Create temporary ZIP file
            zip_filename = f"{file_path.stem}.zip"
            zip_path = base_dir / zip_filename

            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Add main GLTF file
                zipf.write(file_path, file_path.name)

                # Add all dependency files
                for dep_file in deps.get("all_files", []):
                    dep_path = base_dir / dep_file
                    if dep_path.exists():
                        # Preserve folder structure in ZIP
                        zipf.write(dep_path, dep_file)

            logger.info(f"Created ZIP for GLTF: {zip_filename}")

            # Return ZIP file and schedule cleanup
            async def cleanup_zip():
                """Clean up temporary ZIP file after download."""
                await asyncio.sleep(5)  # Wait a bit for download to complete
                if zip_path.exists():
                    zip_path.unlink()

            # Start cleanup task in background
            import asyncio
            asyncio.create_task(cleanup_zip())

            return FileResponse(
                path=zip_path,
                filename=zip_filename,
                media_type="application/zip",
            )

        except Exception as e:
            logger.error(f"Error creating ZIP: {e}")
            # Fall back to single file download
            return FileResponse(
                path=file_path,
                filename=filename,
                media_type="application/octet-stream",
            )
    else:
        # GLB or other single file
        return FileResponse(
            path=file_path,
            filename=file_path.name,
            media_type="application/octet-stream",
        )
