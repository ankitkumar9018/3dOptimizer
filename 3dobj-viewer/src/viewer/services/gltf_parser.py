"""GLTF file parser to extract dependencies."""

import json
from pathlib import Path
from typing import Optional

from viewer.utils.logger import get_logger

logger = get_logger(__name__)


class GLTFParser:
    """Parse GLTF files and extract dependency information."""

    def __init__(self, gltf_path: Path):
        """Initialize parser with GLTF file path.

        Args:
            gltf_path: Path to the GLTF file
        """
        self.gltf_path = gltf_path
        self.gltf_data = None
        self._load()

    def _load(self) -> None:
        """Load and parse the GLTF JSON file."""
        try:
            with open(self.gltf_path, 'r', encoding='utf-8') as f:
                self.gltf_data = json.load(f)
            logger.info(f"Loaded GLTF file: {self.gltf_path.name}")
        except Exception as e:
            logger.error(f"Failed to load GLTF file: {e}")
            raise

    def get_buffer_dependencies(self) -> list[str]:
        """Extract buffer file dependencies.

        Returns:
            List of buffer file URIs
        """
        buffers = []

        if not self.gltf_data or 'buffers' not in self.gltf_data:
            return buffers

        for buffer in self.gltf_data['buffers']:
            if 'uri' in buffer and not buffer['uri'].startswith('data:'):
                # Skip data URIs (embedded buffers)
                buffers.append(buffer['uri'])

        logger.info(f"Found {len(buffers)} buffer dependencies")
        return buffers

    def get_image_dependencies(self) -> list[str]:
        """Extract image/texture file dependencies.

        Returns:
            List of image file URIs
        """
        images = []

        if not self.gltf_data or 'images' not in self.gltf_data:
            return images

        for image in self.gltf_data['images']:
            if 'uri' in image and not image['uri'].startswith('data:'):
                # Skip data URIs (embedded images)
                images.append(image['uri'])

        logger.info(f"Found {len(images)} image dependencies")
        return images

    def get_all_dependencies(self) -> dict:
        """Get all file dependencies from the GLTF file.

        Returns:
            Dictionary with dependency information:
            {
                'buffers': [...],
                'images': [...],
                'all_files': [...]  # Combined list
            }
        """
        buffers = self.get_buffer_dependencies()
        images = self.get_image_dependencies()

        all_files = buffers + images

        return {
            'buffers': buffers,
            'images': images,
            'all_files': all_files,
            'count': len(all_files),
        }

    def check_dependencies_exist(self, base_dir: Optional[Path] = None) -> dict:
        """Check if all dependencies exist in the given directory.

        Args:
            base_dir: Directory to check for dependencies (defaults to GLTF directory)

        Returns:
            Dictionary with check results:
            {
                'complete': bool,
                'missing': [...],
                'found': [...]
            }
        """
        if base_dir is None:
            base_dir = self.gltf_path.parent

        dependencies = self.get_all_dependencies()
        missing = []
        found = []

        for dep in dependencies['all_files']:
            dep_path = base_dir / dep
            if dep_path.exists():
                found.append(dep)
            else:
                missing.append(dep)

        return {
            'complete': len(missing) == 0,
            'missing': missing,
            'found': found,
            'total': len(dependencies['all_files']),
        }


def parse_gltf_dependencies(gltf_path: Path) -> dict:
    """Convenience function to parse GLTF dependencies.

    Args:
        gltf_path: Path to GLTF file

    Returns:
        Dictionary with all dependencies
    """
    try:
        parser = GLTFParser(gltf_path)
        return parser.get_all_dependencies()
    except Exception as e:
        logger.error(f"Error parsing GLTF dependencies: {e}")
        return {'buffers': [], 'images': [], 'all_files': [], 'count': 0, 'error': str(e)}


def check_gltf_complete(gltf_path: Path, base_dir: Optional[Path] = None) -> dict:
    """Check if GLTF file has all its dependencies.

    Args:
        gltf_path: Path to GLTF file
        base_dir: Directory where dependencies should be

    Returns:
        Dictionary with completeness check results
    """
    try:
        parser = GLTFParser(gltf_path)
        return parser.check_dependencies_exist(base_dir)
    except Exception as e:
        logger.error(f"Error checking GLTF completeness: {e}")
        return {'complete': False, 'missing': [], 'found': [], 'total': 0, 'error': str(e)}
