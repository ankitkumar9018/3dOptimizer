"""3D Model Optimization Service using gltf-transform and gltfpack."""

import json
import os
import shutil
import subprocess
import tempfile
from enum import Enum
from pathlib import Path
from typing import Optional

from viewer.config import settings
from viewer.utils.logger import get_logger

logger = get_logger(__name__)


class OptimizationPreset(str, Enum):
    """Optimization preset levels."""

    AGGRESSIVE = "aggressive"  # 90% smaller - Web/mobile
    BALANCED = "balanced"  # 70% smaller - General web
    QUALITY = "quality"  # 40% smaller - High quality


class OptimizationService:
    """Service for optimizing 3D models using external tools."""

    def __init__(self):
        self._check_tools()

    def _check_tools(self) -> None:
        """Check if required optimization tools are installed."""
        tools = ["gltf-transform", "gltfpack"]
        missing = []

        for tool in tools:
            if not shutil.which(tool):
                missing.append(tool)

        if missing:
            logger.warning(f"Missing optimization tools: {', '.join(missing)}")
            logger.warning("Run: npm install -g @gltf-transform/cli gltfpack")

    def get_model_stats(self, file_path: Path) -> dict:
        """Get statistics about a 3D model.

        Args:
            file_path: Path to the model file

        Returns:
            Dictionary with model statistics
        """
        try:
            # Use gltf-transform inspect command
            result = subprocess.run(
                ["gltf-transform", "inspect", str(file_path)],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                # Parse the output
                stats = self._parse_inspect_output(result.stdout)
            else:
                stats = {}

            # Calculate total file size (including dependencies for GLTF files)
            file_size = file_path.stat().st_size

            # For GLTF files with external dependencies, include their sizes
            if file_path.suffix.lower() == ".gltf":
                try:
                    from viewer.services.gltf_parser import parse_gltf_dependencies
                    deps = parse_gltf_dependencies(file_path)
                    base_dir = file_path.parent

                    # Add sizes of all dependency files
                    for dep_file in deps.get("all_files", []):
                        dep_path = base_dir / dep_file
                        if dep_path.exists():
                            file_size += dep_path.stat().st_size

                    logger.info(f"Total size including dependencies: {file_size / (1024 * 1024):.2f} MB")
                except Exception as e:
                    logger.warning(f"Could not calculate dependency sizes: {e}")

            stats["file_size"] = file_size
            stats["file_size_mb"] = round(file_size / (1024 * 1024), 2)

            return stats

        except Exception as e:
            logger.error(f"Error getting model stats: {e}")
            return {
                "file_size": file_path.stat().st_size,
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2),
                "error": str(e),
            }

    def _parse_inspect_output(self, output: str) -> dict:
        """Parse gltf-transform inspect output.

        Args:
            output: Command output

        Returns:
            Parsed statistics dictionary
        """
        import re

        stats = {}

        try:
            # Strip ANSI color codes
            ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
            output = ansi_escape.sub('', output)

            lines = output.split("\n")
            total_triangles = 0
            total_vertices = 0
            in_meshes_section = False

            for line in lines:
                # Check if we're in the MESHES section
                if " MESHES" in line and "─" not in line:
                    in_meshes_section = True
                    continue
                # Exit when we hit another section header (starts with space, no table chars)
                elif in_meshes_section and line.strip() and line[0] == " " and "│" not in line and "─" not in line:
                    in_meshes_section = False

                # Parse mesh data rows in the MESHES section
                if in_meshes_section and "│" in line and "TRIANGLES" in line:
                    # Extract glPrimitives (triangle count) from the mesh row
                    # Format: │ # │ name │ mode │ meshPrimitives │ glPrimitives │ vertices │ ...
                    parts = [p.strip() for p in line.split("│")]
                    try:
                        # Find glPrimitives column (5th column in the table, index 5 due to leading │)
                        if len(parts) > 6:
                            gl_primitives = parts[5].replace(",", "").strip()
                            if gl_primitives and gl_primitives.replace(",", "").isdigit():
                                total_triangles += int(gl_primitives.replace(",", ""))
                            # Get vertices (6th column, index 6)
                            vertices = parts[6].replace(",", "").strip()
                            if vertices and vertices.replace(",", "").isdigit():
                                total_vertices += int(vertices.replace(",", ""))
                    except (ValueError, IndexError) as e:
                        continue

            if total_triangles > 0:
                stats["triangles"] = total_triangles
            if total_vertices > 0:
                stats["vertices"] = total_vertices

        except Exception as e:
            logger.warning(f"Error parsing inspect output: {e}")

        return stats

    def optimize_preset(
        self, input_path: Path, output_path: Path, preset: OptimizationPreset, output_format: str = "glb", lossy: bool = False
    ) -> dict:
        """Optimize model using a preset configuration.

        Args:
            input_path: Input model file
            output_path: Output model file
            preset: Optimization preset to use
            output_format: Output format ("glb" or "gltf")
            lossy: Enable lossy compression (default False)

        Returns:
            Dictionary with optimization results
        """
        logger.info(f"Optimizing {input_path.name} with preset: {preset}, format: {output_format}, lossy: {lossy}")

        # Get original stats
        original_stats = self.get_model_stats(input_path)

        try:
            # Build optimization command based on preset
            if preset == OptimizationPreset.AGGRESSIVE:
                success = self._optimize_aggressive(input_path, output_path, output_format, lossy)
            elif preset == OptimizationPreset.BALANCED:
                success = self._optimize_balanced(input_path, output_path, output_format, lossy)
            else:  # QUALITY
                success = self._optimize_quality(input_path, output_path, output_format, lossy)

            if not success:
                return {"success": False, "error": "Optimization command failed"}

            # Get optimized stats
            optimized_stats = self.get_model_stats(output_path)

            # Calculate savings
            original_size = original_stats.get("file_size", 0)
            optimized_size = optimized_stats.get("file_size", 0)
            size_reduction = (
                ((original_size - optimized_size) / original_size * 100)
                if original_size > 0
                else 0
            )

            return {
                "success": True,
                "preset": preset,
                "original": original_stats,
                "optimized": optimized_stats,
                "size_reduction_percent": round(size_reduction, 1),
                "bytes_saved": original_size - optimized_size,
            }

        except Exception as e:
            logger.error(f"Optimization error: {e}")
            return {"success": False, "error": str(e)}

    def optimize_preset_in_dir(
        self,
        input_path: Path,
        output_path: Path,
        preset: OptimizationPreset,
        working_dir: Path,
        output_format: str = "glb",
        lossy: bool = False,
    ) -> dict:
        """Optimize model using a preset configuration with a specific working directory.

        This is used for GLTF files with external dependencies (textures, bin files).
        The optimization commands are run from the working directory so relative paths work.

        Args:
            input_path: Input model file (absolute path)
            output_path: Output model file (absolute path)
            preset: Optimization preset to use
            working_dir: Directory to run commands from (where dependencies are)
            output_format: Output format ("glb" or "gltf")
            lossy: Enable lossy compression (default False)

        Returns:
            Dictionary with optimization results
        """
        logger.info(
            f"Optimizing {input_path.name} with preset: {preset}, format: {output_format}, lossy: {lossy} (working_dir: {working_dir})"
        )

        # Get original stats
        original_stats = self.get_model_stats(input_path)

        try:
            # Build optimization command based on preset
            if preset == OptimizationPreset.AGGRESSIVE:
                success = self._optimize_aggressive_in_dir(
                    input_path, output_path, working_dir, output_format, lossy
                )
            elif preset == OptimizationPreset.BALANCED:
                success = self._optimize_balanced_in_dir(
                    input_path, output_path, working_dir, output_format, lossy
                )
            else:  # QUALITY
                success = self._optimize_quality_in_dir(input_path, output_path, working_dir, output_format, lossy)

            if not success:
                return {"success": False, "error": "Optimization command failed"}

            # Get optimized stats
            optimized_stats = self.get_model_stats(output_path)

            # Calculate savings
            original_size = original_stats.get("file_size", 0)
            optimized_size = optimized_stats.get("file_size", 0)
            size_reduction = (
                ((original_size - optimized_size) / original_size * 100)
                if original_size > 0
                else 0
            )

            return {
                "success": True,
                "preset": preset,
                "original": original_stats,
                "optimized": optimized_stats,
                "size_reduction_percent": round(size_reduction, 1),
                "bytes_saved": original_size - optimized_size,
            }

        except Exception as e:
            logger.error(f"Optimization error: {e}")
            return {"success": False, "error": str(e)}

    def _optimize_aggressive(self, input_path: Path, output_path: Path, output_format: str = "glb", lossy: bool = False) -> bool:
        """Aggressive optimization (90% reduction).

        Args:
            input_path: Input file
            output_path: Output file
            output_format: Output format (glb or gltf)
            lossy: Enable lossy compression (default False)

        Returns:
            Success status
        """
        try:
            # Build gltfpack command based on lossy setting
            base_cmd = ["gltfpack", "-i", str(input_path)]

            if lossy:
                # Aggressive lossy: Maximum compression with quality loss
                # -cc: Draco mesh compression
                # -si 0.3: Simplify to 30% triangles (70% reduction)
                # Note: npm gltfpack doesn't support texture compression (-tc/-tw)
                compression_args = ["-cc", "-si", "0.3"]
                logger.info("Using aggressive lossy compression (Draco + 70% mesh reduction)")
            else:
                # Lossless aggressive: Draco compression without simplification
                # -cc: Draco compression (Scene Viewer compatible)
                # No -si flag: No mesh simplification, preserves all geometry
                compression_args = ["-cc"]
                logger.info("Using lossless aggressive compression (Draco only, no simplification - Scene Viewer compatible)")

            # gltfpack always outputs GLB format
            # If GLTF output is requested, we need to unpack after compression
            if output_format == "gltf":
                # Step 1: gltfpack to temporary GLB
                temp_glb = output_path.with_suffix(".temp.glb")

                result = subprocess.run(
                    base_cmd + ["-o", str(temp_glb)] + compression_args,
                    capture_output=True,
                    timeout=300,
                )

                if result.returncode != 0:
                    logger.error(f"gltfpack error: {result.stderr.decode()}")
                    return False

                # Step 2: Convert GLB to GLTF with external files
                # Using 'copy' command automatically unpacks to separate files when output is .gltf
                result = subprocess.run(
                    [
                        "gltf-transform",
                        "copy",
                        str(temp_glb),
                        str(output_path),
                    ],
                    capture_output=True,
                    timeout=300,
                )

                # Clean up temp file
                if temp_glb.exists():
                    temp_glb.unlink()

                if result.returncode != 0:
                    stderr = result.stderr.decode() if result.stderr else "No error output"
                    stdout = result.stdout.decode() if result.stdout else "No stdout"
                    logger.error(f"copy (GLB to GLTF) error - stderr: {stderr}, stdout: {stdout}")
                    return False

                # Step 3: Restore original folder structure
                self._restore_gltf_structure(input_path, output_path)

                logger.info(f"Aggressive optimization completed (gltf)")
                return True
            else:
                # GLB output - direct gltfpack
                result = subprocess.run(
                    base_cmd + ["-o", str(output_path)] + compression_args,
                    capture_output=True,
                    timeout=300,
                )

                if result.returncode != 0:
                    logger.error(f"gltfpack error: {result.stderr.decode()}")
                    return False

                logger.info(f"Aggressive optimization completed (glb)")
                return True

        except Exception as e:
            logger.error(f"Aggressive optimization failed: {e}")
            return False

    def _optimize_balanced(self, input_path: Path, output_path: Path, output_format: str = "glb", lossy: bool = False) -> bool:
        """Balanced optimization (70% reduction).

        Args:
            input_path: Input file
            output_path: Output file
            output_format: Output format (glb or gltf)
            lossy: Enable lossy compression (default False)

        Returns:
            Success status
        """
        try:
            if lossy:
                # Balanced lossy: Use gltfpack with moderate compression
                # -cc: Draco mesh compression
                # -si 0.4: Simplify to 40% triangles (60% reduction)
                # Note: npm gltfpack doesn't support texture compression (-tc/-tw)
                logger.info("Using balanced lossy compression (Draco + 60% mesh reduction)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc", "-si", "0.4",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc", "-si", "0.4",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            else:
                # Lossless balanced: Use gltfpack with Draco compression (Scene Viewer compatible)
                # -cc: Draco compression (good balance of size/speed)
                # No simplification: Preserves all geometry
                logger.info("Using lossless balanced compression (Draco only, no simplification - Scene Viewer compatible)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output - direct gltfpack
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            logger.info(f"Balanced optimization completed ({output_format})")
            return True

        except Exception as e:
            logger.error(f"Balanced optimization failed: {e}")
            return False

    def _optimize_quality(self, input_path: Path, output_path: Path, output_format: str = "glb", lossy: bool = False) -> bool:
        """Quality optimization (40% reduction).

        Args:
            input_path: Input file
            output_path: Output file
            output_format: Output format (glb or gltf)
            lossy: Enable lossy compression (default False)

        Returns:
            Success status
        """
        try:
            if lossy:
                # Quality lossy: Use gltfpack with high-quality lossy compression
                # -cc: Draco mesh compression
                # -si 0.7: Simplify to 70% triangles (30% reduction)
                # Note: npm gltfpack doesn't support texture compression (-tc/-tw)
                logger.info("Using quality lossy compression (Draco + 30% mesh reduction)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc", "-si", "0.7",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc", "-si", "0.7",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            else:
                # Pure lossless quality: Use gltfpack with Draco compression (Scene Viewer compatible)
                # -cc: Draco compression
                # No simplification: Preserves all geometry perfectly
                logger.info("Using pure lossless quality compression (Draco, no simplification - Scene Viewer compatible)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output - direct gltfpack
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            logger.info(f"Quality optimization completed ({output_format})")
            return True

        except Exception as e:
            logger.error(f"Quality optimization failed: {e}")
            return False

    def _optimize_aggressive_in_dir(
        self, input_path: Path, output_path: Path, working_dir: Path, output_format: str = "glb", lossy: bool = False
    ) -> bool:
        """Aggressive optimization from working directory (90% reduction).

        Args:
            input_path: Input file (absolute path)
            output_path: Output file (absolute path)
            working_dir: Directory to run command from
            output_format: Output format (glb or gltf)
            lossy: Enable lossy compression (default False)

        Returns:
            Success status
        """
        try:
            # Build gltfpack command based on lossy setting
            base_cmd = ["gltfpack", "-i", str(input_path)]

            if lossy:
                # Aggressive lossy: Maximum compression with quality loss
                # Note: npm gltfpack doesn't support texture compression (-tc/-tw)
                compression_args = ["-cc", "-si", "0.3"]
                logger.info("Using aggressive lossy compression (Draco + 70% mesh reduction)")
            else:
                # Lossless aggressive: Draco compression without simplification
                # -cc: Draco compression (Scene Viewer compatible)
                compression_args = ["-cc"]
                logger.info("Using lossless aggressive compression (Draco only, no simplification - Scene Viewer compatible)")

            # gltfpack always outputs GLB format
            # If GLTF output is requested, we need to unpack after compression
            if output_format == "gltf":
                # Step 1: gltfpack to temporary GLB
                temp_glb = output_path.with_suffix(".temp.glb")

                result = subprocess.run(
                    base_cmd + ["-o", str(temp_glb)] + compression_args,
                    capture_output=True,
                    timeout=300,
                    cwd=str(working_dir),
                )

                if result.returncode != 0:
                    logger.error(f"gltfpack error: {result.stderr.decode()}")
                    return False

                # Step 2: Convert GLB to GLTF with external files
                # Using 'copy' command automatically unpacks to separate files when output is .gltf
                result = subprocess.run(
                    [
                        "gltf-transform",
                        "copy",
                        str(temp_glb),
                        str(output_path),
                    ],
                    capture_output=True,
                    timeout=300,
                    cwd=str(working_dir),
                )

                # Clean up temp file
                if temp_glb.exists():
                    temp_glb.unlink()

                if result.returncode != 0:
                    stderr = result.stderr.decode() if result.stderr else "No error output"
                    stdout = result.stdout.decode() if result.stdout else "No stdout"
                    logger.error(f"copy (GLB to GLTF) error - stderr: {stderr}, stdout: {stdout}")
                    return False

                # Step 3: Restore original folder structure (e.g., tex/ for textures)
                self._restore_gltf_structure(input_path, output_path)

                logger.info(f"Aggressive optimization completed (gltf, with working dir)")
                return True
            else:
                # GLB output - direct gltfpack
                result = subprocess.run(
                    base_cmd + ["-o", str(output_path)] + compression_args,
                    capture_output=True,
                    timeout=300,
                    cwd=str(working_dir),  # Run from working directory
                )

                if result.returncode != 0:
                    logger.error(f"gltfpack error: {result.stderr.decode()}")
                    return False

                logger.info(f"Aggressive optimization completed (glb, with working dir)")
                return True

        except Exception as e:
            logger.error(f"Aggressive optimization failed: {e}")
            return False

    def _optimize_balanced_in_dir(
        self, input_path: Path, output_path: Path, working_dir: Path, output_format: str = "glb", lossy: bool = False
    ) -> bool:
        """Balanced optimization from working directory (70% reduction).

        Args:
            input_path: Input file (absolute path)
            output_path: Output file (absolute path)
            working_dir: Directory to run command from
            output_format: Output format (glb or gltf)
            lossy: Enable lossy compression (default False)

        Returns:
            Success status
        """
        try:
            if lossy:
                # Balanced lossy: Use gltfpack with moderate compression
                # Note: npm gltfpack doesn't support texture compression (-tc/-tw)
                logger.info("Using balanced lossy compression (Draco + 60% mesh reduction)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc", "-si", "0.4",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc", "-si", "0.4",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            else:
                # Lossless balanced: Use gltfpack with Draco compression (Scene Viewer compatible)
                # -cc: Draco compression (good balance of size/speed)
                # No simplification: Preserves all geometry
                logger.info("Using lossless balanced compression (Draco only, no simplification - Scene Viewer compatible)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output - direct gltfpack
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            logger.info(f"Balanced optimization completed ({output_format}, with working dir)")
            return True

        except Exception as e:
            logger.error(f"Balanced optimization failed: {e}")
            return False

    def _optimize_quality_in_dir(
        self, input_path: Path, output_path: Path, working_dir: Path, output_format: str = "glb", lossy: bool = False
    ) -> bool:
        """Quality optimization from working directory (40% reduction).

        Args:
            input_path: Input file (absolute path)
            output_path: Output file (absolute path)
            working_dir: Directory to run command from
            output_format: Output format (glb or gltf)
            lossy: Enable lossy compression (default False)

        Returns:
            Success status
        """
        try:
            if lossy:
                # Quality lossy: Use gltfpack with high-quality lossy compression
                # Note: npm gltfpack doesn't support texture compression (-tc/-tw)
                logger.info("Using quality lossy compression (Draco + 30% mesh reduction)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc", "-si", "0.7",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc", "-si", "0.7",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            else:
                # Pure lossless quality: Use gltfpack with Draco compression (Scene Viewer compatible)
                # -cc: Draco compression
                # No simplification: Preserves all geometry perfectly
                logger.info("Using pure lossless quality compression (Draco, no simplification - Scene Viewer compatible)")

                if output_format == "gltf":
                    # Step 1: gltfpack to temporary GLB
                    temp_glb = output_path.with_suffix(".temp.glb")

                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(temp_glb),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

                    # Step 2: Convert GLB to GLTF
                    result = subprocess.run(
                        ["gltf-transform", "copy", str(temp_glb), str(output_path)],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if temp_glb.exists():
                        temp_glb.unlink()

                    if result.returncode != 0:
                        logger.error(f"copy error: {result.stderr.decode()}")
                        return False

                    # Step 3: Restore original folder structure
                    self._restore_gltf_structure(input_path, output_path)
                else:
                    # GLB output - direct gltfpack
                    result = subprocess.run(
                        [
                            "gltfpack",
                            "-i", str(input_path),
                            "-o", str(output_path),
                            "-cc",
                        ],
                        capture_output=True,
                        timeout=300,
                        cwd=str(working_dir),
                    )

                    if result.returncode != 0:
                        logger.error(f"gltfpack error: {result.stderr.decode()}")
                        return False

            logger.info(f"Quality optimization completed ({output_format}, with working dir)")
            return True

        except Exception as e:
            logger.error(f"Quality optimization failed: {e}")
            return False

    def optimize_to_target_size(
        self, input_path: Path, output_path: Path, target_mb: float
    ) -> dict:
        """Optimize model to target file size.

        Args:
            input_path: Input model file
            output_path: Output model file
            target_mb: Target file size in MB

        Returns:
            Optimization results dictionary
        """
        logger.info(f"Optimizing to target size: {target_mb} MB")

        target_bytes = target_mb * 1024 * 1024
        original_stats = self.get_model_stats(input_path)
        original_size = original_stats.get("file_size", 0)

        if original_size <= target_bytes:
            # Already under target
            shutil.copy(input_path, output_path)
            return {
                "success": True,
                "message": "Model already under target size",
                "original": original_stats,
                "optimized": original_stats,
            }

        # Try presets in order: quality → balanced → aggressive
        presets_to_try = [
            OptimizationPreset.QUALITY,
            OptimizationPreset.BALANCED,
            OptimizationPreset.AGGRESSIVE,
        ]

        for preset in presets_to_try:
            result = self.optimize_preset(input_path, output_path, preset)

            if result.get("success") and result["optimized"]["file_size"] <= target_bytes:
                logger.info(f"Target size achieved with {preset} preset")
                result["preset_used"] = preset
                return result

        # If still too large, return best effort (aggressive)
        logger.warning(f"Could not reach target size of {target_mb} MB")
        return {
            "success": True,
            "message": f"Could not reach target. Achieved best effort compression.",
            "preset_used": OptimizationPreset.AGGRESSIVE,
            **result,
        }

    def _restore_gltf_structure(self, original_gltf_path: Path, optimized_gltf_path: Path) -> bool:
        """Restore original folder structure AND filenames after optimization.

        When tools like gltfpack optimize models, they may:
        1. Rename textures (AssetVisual.png → baseColor_1.png)
        2. Place files flat in one directory (lose tex/ folder structure)

        This method:
        1. Matches textures by their index in the GLTF images array
        2. Renames optimized textures back to original names
        3. Moves them back to original folder structure (e.g., tex/)
        4. Updates GLTF to reference original paths

        Args:
            original_gltf_path: Path to the original GLTF file (before optimization)
            optimized_gltf_path: Path to the optimized GLTF file (after unpacking)

        Returns:
            Success status
        """
        try:
            # Load both GLTF JSON files
            with open(original_gltf_path, 'r', encoding='utf-8') as f:
                original_gltf = json.load(f)

            with open(optimized_gltf_path, 'r', encoding='utf-8') as f:
                optimized_gltf = json.load(f)

            base_dir = optimized_gltf_path.parent

            # Build mapping for images by index: optimized → original
            image_mapping = {}  # optimized_uri → original_uri

            original_images = original_gltf.get('images', [])
            optimized_images = optimized_gltf.get('images', [])

            logger.info(f"Original has {len(original_images)} images, optimized has {len(optimized_images)} images")

            # Match images by index (assuming order is preserved)
            for idx in range(min(len(original_images), len(optimized_images))):
                orig_img = original_images[idx]
                opt_img = optimized_images[idx]

                # Skip embedded images (data URIs)
                if 'uri' not in orig_img or orig_img['uri'].startswith('data:'):
                    continue
                if 'uri' not in opt_img or opt_img['uri'].startswith('data:'):
                    continue

                orig_uri = orig_img['uri']
                opt_uri = opt_img['uri']

                # Only map if filenames are different
                if Path(orig_uri).name != Path(opt_uri).name:
                    image_mapping[opt_uri] = orig_uri
                    logger.info(f"Image mapping [{idx}]: {opt_uri} → {orig_uri}")

            # Also handle buffers (usually just renamed, not restructured)
            buffer_mapping = {}  # optimized_uri → original_uri

            original_buffers = original_gltf.get('buffers', [])
            optimized_buffers = optimized_gltf.get('buffers', [])

            for idx in range(min(len(original_buffers), len(optimized_buffers))):
                orig_buf = original_buffers[idx]
                opt_buf = optimized_buffers[idx]

                if 'uri' not in orig_buf or orig_buf['uri'].startswith('data:'):
                    continue
                if 'uri' not in opt_buf or opt_buf['uri'].startswith('data:'):
                    continue

                orig_uri = orig_buf['uri']
                opt_uri = opt_buf['uri']

                if Path(orig_uri).name != Path(opt_uri).name or orig_uri != opt_uri:
                    buffer_mapping[opt_uri] = orig_uri
                    logger.info(f"Buffer mapping [{idx}]: {opt_uri} → {orig_uri}")

            # If no mappings needed, we're done
            if not image_mapping and not buffer_mapping:
                logger.info("No file renaming or restructuring needed")
                return True

            logger.info(f"Need to rename/move {len(image_mapping) + len(buffer_mapping)} files")

            # Rename and move files
            for opt_uri, orig_uri in image_mapping.items():
                opt_path = base_dir / opt_uri
                orig_path = base_dir / orig_uri

                if opt_path.exists():
                    # Create subdirectories if needed
                    orig_path.parent.mkdir(parents=True, exist_ok=True)

                    # Rename/move the file
                    shutil.move(str(opt_path), str(orig_path))
                    logger.info(f"Renamed/moved: {opt_uri} → {orig_uri}")
                else:
                    logger.warning(f"File not found: {opt_path}")

            for opt_uri, orig_uri in buffer_mapping.items():
                opt_path = base_dir / opt_uri
                orig_path = base_dir / orig_uri

                if opt_path.exists():
                    orig_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(opt_path), str(orig_path))
                    logger.info(f"Renamed/moved buffer: {opt_uri} → {orig_uri}")
                else:
                    logger.warning(f"Buffer file not found: {opt_path}")

            # Update the optimized GLTF to use original URIs
            for idx, opt_img in enumerate(optimized_images):
                if 'uri' in opt_img and opt_img['uri'] in image_mapping:
                    old_uri = opt_img['uri']
                    opt_img['uri'] = image_mapping[old_uri]
                    logger.info(f"Updated image[{idx}] URI: {old_uri} → {opt_img['uri']}")

            for idx, opt_buf in enumerate(optimized_buffers):
                if 'uri' in opt_buf and opt_buf['uri'] in buffer_mapping:
                    old_uri = opt_buf['uri']
                    opt_buf['uri'] = buffer_mapping[old_uri]
                    logger.info(f"Updated buffer[{idx}] URI: {old_uri} → {opt_buf['uri']}")

            # Write updated GLTF file
            with open(optimized_gltf_path, 'w', encoding='utf-8') as f:
                json.dump(optimized_gltf, f, indent=2)

            logger.info("Successfully restored original filenames and folder structure")
            return True

        except Exception as e:
            logger.error(f"Error restoring folder structure: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


# Global service instance
optimization_service = OptimizationService()
