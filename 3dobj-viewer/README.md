# 3D Model Editor & Optimizer

A production-grade web application for viewing, editing, and optimizing 3D GLTF models. Built with FastAPI and Three.js, featuring professional-grade optimization, texture management, and export capabilities.

## ✨ Key Features

### 🚀 Model Optimization (NEW!)
- **Professional-Grade Compression**: Uses industry-standard tools (gltf-transform, gltfpack)
- **Three Optimization Presets**:
  - **Aggressive** (-90% file size) - Perfect for web/mobile
  - **Balanced** (-70% file size) - Great for general use
  - **Quality** (-40% file size) - High-quality with optimization
- **Folder Upload Support**: Upload GLTF models with all dependencies (textures, bins)
- **Format Selection**: Choose output format (GLB single file, GLTF with assets, or preserve original format)
- **Lossy Compression Option**: Enable aggressive lossy compression for maximum file size reduction (opt-in with quality warning)
- **Quality-Focused by Default**: Presets prioritize quality preservation unless lossy mode is enabled
- **Upload & Optimize Workflow**: Upload GLTF/GLB models up to 500MB
- **Before/After Statistics**: See exact file size reduction and polygon counts
- **Smart Downloads**: Automatic ZIP creation for GLTF files with external dependencies
- **Download Optimized Models**: Export optimized versions with one click

### 🎨 Interactive Viewing & Editing
- **3D Viewer**: Rotate, zoom, and pan using mouse/touch controls
- **Texture Management**: Upload and swap textures on different model parts
- **Animation Controls**: Play, pause, and adjust animation speed
- **Export Options**: Take screenshots or export modified models
- **Real-time Stats**: View model statistics (vertices, triangles, materials, FPS)

### ⚙️ Production Ready
- **Structured Logging**: Detailed logs with loguru
- **Health Checks**: API monitoring endpoints
- **Comprehensive Testing**: pytest test suite
- **Streaming Uploads**: Handle large files (up to 500MB) efficiently

## Technology Stack

### Backend
- **FastAPI** - Modern Python web framework
- **Uvicorn** - ASGI server with hot-reload
- **Pydantic** - Settings management and validation
- **Loguru** - Structured logging
- **pytest** - Testing framework

### Frontend
- **Three.js** - 3D rendering engine
- **GLTFLoader** - Load GLTF/GLB models
- **OrbitControls** - Camera controls
- **GLTFExporter** - Export modified models

## Project Structure

```
3dobj-viewer/
├── pyproject.toml              # uv package configuration
├── README.md                   # This file
├── .gitignore                  # Git ignore rules
├── .python-version             # Python version specification
│
├── src/viewer/                 # Main application package
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration management
│   ├── routes/                 # API route handlers
│   │   ├── __init__.py
│   │   ├── viewer.py           # Viewer page routes
│   │   └── api.py              # API endpoints
│   └── utils/                  # Utility modules
│       ├── __init__.py
│       └── logger.py           # Logging setup
│
├── static/                     # Static assets
│   ├── js/
│   │   └── viewer.js           # Three.js viewer implementation
│   ├── css/
│   │   └── style.css           # Application styles
│   └── models/                 # 3D model files
│       ├── 20251021_DEINS_Card.gltf
│       ├── 20251021_DEINS_Card.bin
│       └── tex/                # Model textures
│
├── templates/                  # Jinja2 HTML templates
│   └── index.html              # Main viewer page
│
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── conftest.py             # Pytest configuration
│   └── test_api.py             # API tests
│
└── uploads/                    # User-uploaded textures
    └── .gitkeep
```

## Quick Start

### Prerequisites

- **Python 3.11 or higher**
- **[uv](https://github.com/astral-sh/uv)** package manager
- **Node.js** (for 3D model optimization features)

### Installation

1. **Install uv** (if not already installed):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. **Install Node.js** (if not already installed):
```bash
# macOS
brew install node

# Or download from: https://nodejs.org/
```

3. **Install optimization tools** (required for model optimization):
```bash
npm install -g @gltf-transform/cli gltfpack

# Verify installation
gltf-transform --help
gltfpack --version
```

4. **Clone or navigate to the project**:
```bash
cd 3dobj-viewer
```

5. **Create virtual environment and install Python dependencies**:
```bash
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e .
```

6. **Install development dependencies** (optional):
```bash
uv pip install -e ".[dev]"
```

### Running the Application

**Development mode** (with hot-reload):
```bash
python -m viewer.main
```

Or using uvicorn directly:
```bash
uvicorn viewer.main:app --reload --host 0.0.0.0 --port 8000
```

**Production mode**:
```bash
uvicorn viewer.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The application will be available at: **http://localhost:8000**

### Running Tests

```bash
pytest
```

With coverage report:
```bash
pytest --cov=src/viewer --cov-report=html
```

## Usage Guide

### Viewing the 3D Model

1. Open http://localhost:8000 in your browser
2. The 3D model will load automatically
3. Use your mouse to interact:
   - **Left-click + drag**: Rotate the model
   - **Scroll wheel**: Zoom in/out
   - **Right-click + drag**: Pan the view

### View Controls

- **Reset Camera**: Return to the default camera position
- **Toggle Wireframe**: Show/hide wireframe overlay
- **Toggle Grid**: Show/hide ground grid

### Animation Controls

- **Play/Pause**: Control model animations (if present)
- **Speed Slider**: Adjust animation playback speed (0.1x - 3.0x)

### Model Upload & Optimization 🚀

#### Upload a Model

You have two upload options:

**Option 1: Upload Folder** (Recommended for GLTF with dependencies)
1. Click **"Upload Folder"** button
2. Select a folder containing your GLTF file + all assets (textures, .bin files, etc.)
3. The system automatically detects the main GLTF/GLB file and preserves folder structure
4. Dependency check: Shows which files are found/missing

**Option 2: Upload Files** (For GLB or multiple files)
1. Click **"Upload Files"** button
2. Select one or multiple files (GLTF + dependencies)
3. For GLB files: Upload just the single .glb file
4. For GLTF files: Select all related files together

The model will load and display original file size and statistics.

#### Choose Output Format

Before optimizing, select your preferred output format:
- **Original format** (default): Maintains the original format of your uploaded file
- **GLB (single file)**: Bundles everything into one compact binary file
- **GLTF (separate files)**: Keeps textures as separate files for easier editing

#### Enable Lossy Compression (Optional)

For maximum file size reduction, check the **"Enable Lossy Compression"** checkbox:
- ⚠️ **Warning**: Produces smaller files but with visible quality loss
- Applies aggressive mesh simplification (reduces triangle count)
- Uses Draco mesh compression
- **Note**: Texture compression not supported in npm gltfpack build
- Only use when file size is the top priority

**By default**, all presets use quality-focused compression that preserves visual fidelity.

#### Optimize the Model

Choose from three optimization presets:

**🚀 Aggressive (-90% file size)**

*Without Lossy Compression (default):*
- Compression: Draco + permissive simplification
- Mesh reduction: 40% triangles removed
- Quality: High-quality with good compression
- Best for: Web applications requiring fast load times

*With Lossy Compression:*
- Compression: Draco mesh compression
- Mesh reduction: 70% triangles removed
- Quality: Noticeable quality loss, smallest file size
- Best for: Mobile apps with strict size limits

**⚡ Balanced (-70% file size)**

*Without Lossy Compression (default):*
- Compression: Meshopt + texture resize to 1536px
- Mesh reduction: None (lossless geometry)
- Quality: Excellent visual quality maintained
- Best for: General web use with quality focus

*With Lossy Compression:*
- Compression: Draco mesh compression
- Mesh reduction: 60% triangles removed
- Quality: Minor quality loss, very small files
- Best for: E-commerce product previews

**💎 Quality (-40% file size)**

*Without Lossy Compression (default):*
- Compression: Meshopt only (pure lossless)
- Mesh reduction: None
- Quality: Perfect visual fidelity preserved
- Best for: High-quality showcases and portfolios

*With Lossy Compression:*
- Compression: Draco mesh compression
- Mesh reduction: 30% triangles removed
- Quality: Minimal quality loss, good compression
- Best for: High-quality web with moderate size constraints

#### View Statistics

After optimization, you'll see:
- Original file size vs. optimized size
- Percentage reduction (savings)
- Triangle count comparison
- Download button for optimized model

#### Download Optimized Model

Click **"Download Optimized"** to save the compressed model:
- **GLB files**: Downloads the single .glb file
- **GLTF files**: Automatically creates a ZIP containing the .gltf + all dependencies (textures, bins)

### Texture Swapping

1. **Select a mesh**: Click on a mesh name in the texture list
2. **Upload texture**: Click "Upload Texture" and select an image file
3. The texture will be applied to the selected mesh automatically

Supported formats: PNG, JPEG, JPG, WebP (max 10MB)

### Export Options

- **Take Screenshot**: Capture the current view as PNG
- **Export GLTF**: Export the modified model with new textures
- **Transparent Background**: Enable for screenshots with transparency

## API Documentation

### Health Check
```
GET /health
```
Returns application status and version information.

### Model Information
```
GET /api/model/info
```
Returns metadata about the loaded 3D model.

### List Textures
```
GET /api/textures
```
Returns list of available textures (original + uploaded).

### Upload Texture
```
POST /api/textures/upload
Content-Type: multipart/form-data

file: <image file>
```
Upload a texture file. Returns uploaded file information.

### Delete Texture
```
DELETE /api/textures/{filename}
```
Delete an uploaded texture file.

### Optimization API

#### Upload Model for Optimization (Single File)
```
POST /api/optimize/upload
Content-Type: multipart/form-data

file: <GLTF/GLB file>
```
Upload a single 3D model file for optimization. Returns file info and statistics.

#### Upload Model with Assets (Folder Upload)
```
POST /api/optimize/upload-with-assets
Content-Type: multipart/form-data

files: <Array of files (GLTF + dependencies)>
```
Upload GLTF model with all dependencies (textures, bins). Automatically:
- Detects the main GLTF/GLB file
- Strips common root folder from paths
- Validates dependencies and checks completeness
- Returns upload_id for later optimization

Returns:
```json
{
  "status": "success",
  "upload_id": "abc123",
  "main_file": "model.gltf",
  "files_uploaded": 5,
  "stats": {...},
  "dependencies": {
    "complete": true,
    "missing": [],
    "found": ["texture.png", "model.bin"],
    "total": 2
  }
}
```

#### Optimize with Preset
```
POST /api/optimize/preset/{preset}
Content-Type: application/x-www-form-urlencoded

upload_id: <upload_id or filename>
main_file: <main GLTF/GLB filename>
output_format: glb | gltf (default: glb)
lossy: true | false (default: false)
preset: aggressive | balanced | quality
```
Optimize model using preset. New parameters:
- `output_format`: Choose GLB (single file) or GLTF (separate files)
- `lossy`: Enable lossy compression (Draco mesh compression + aggressive mesh simplification - note: npm gltfpack doesn't support texture compression)

Returns optimization results, download URL, and statistics.

#### Optimize to Target Size
```
POST /api/optimize/target-size
Content-Type: application/x-www-form-urlencoded

filename: <uploaded_filename>
target_mb: <target size in MB>
```
Optimize model to hit specific file size. Returns best effort optimization.

#### Get Model Statistics
```
GET /api/optimize/stats/{filename}
```
Get detailed statistics about a model file (triangles, vertices, file size).

#### Download Optimized Model
```
GET /api/optimize/download/{filename:path}
```
Download an optimized model file.
- For GLB files: Returns the single .glb file
- For GLTF files: Automatically creates and returns a ZIP containing GLTF + all dependencies

Supports paths like: `/api/optimize/download/upload_id/model.gltf`

## Configuration

Configuration can be customized via environment variables or a `.env` file:

```env
# Application
APP_NAME="3D Object Viewer"
ENVIRONMENT=development
DEBUG=true

# Server
HOST=0.0.0.0
PORT=8000
RELOAD=true

# File Upload
MAX_UPLOAD_SIZE=10485760  # 10MB in bytes

# Logging
LOG_LEVEL=INFO
```

### Available Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | "3D Object Viewer" | Application name |
| `ENVIRONMENT` | development | Environment (development/production) |
| `DEBUG` | true | Enable debug mode |
| `HOST` | 0.0.0.0 | Server host |
| `PORT` | 8000 | Server port |
| `RELOAD` | true | Enable hot-reload |
| `MAX_UPLOAD_SIZE` | 10485760 | Max upload size in bytes |
| `LOG_LEVEL` | INFO | Logging level |

## Development

### Code Style

The project uses `ruff` for linting and formatting:

```bash
# Check code
ruff check .

# Format code
ruff format .
```

### Adding New Features

1. Create feature branch
2. Implement changes with tests
3. Run test suite: `pytest`
4. Check code style: `ruff check .`
5. Submit pull request

### Project Dependencies

**Core dependencies:**
- `fastapi` - Web framework
- `uvicorn[standard]` - ASGI server
- `jinja2` - Template engine
- `python-multipart` - Form data parsing
- `loguru` - Logging
- `pydantic-settings` - Settings management
- `aiofiles` - Async file operations

**Development dependencies:**
- `pytest` - Testing framework
- `pytest-asyncio` - Async test support
- `pytest-cov` - Coverage reporting
- `httpx` - HTTP client for testing
- `ruff` - Linting and formatting

## Deployment

### Production Checklist

1. **Set environment variables**:
```bash
export ENVIRONMENT=production
export DEBUG=false
export LOG_LEVEL=WARNING
```

2. **Use production server**:
```bash
uvicorn viewer.main:app --host 0.0.0.0 --port 8000 --workers 4
```

3. **Enable HTTPS** (use reverse proxy like Nginx)

4. **Configure CORS** if needed:
```env
CORS_ORIGINS=["https://yourdomain.com"]
```

### Using a Reverse Proxy

**Nginx configuration example**:
```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /static {
        alias /path/to/3dobj-viewer/static;
    }
}
```

### Performance Optimization

1. **Use multiple workers**: `--workers 4`
2. **Enable caching** for static files
3. **Use CDN** for Three.js libraries (already configured)
4. **Compress responses**: Enable gzip in reverse proxy
5. **Optimize textures**: Use compressed formats (WebP)

## Troubleshooting

### Model Not Loading

- Check that model files exist in `static/models/`
- Verify file permissions are readable
- Check browser console for errors
- Ensure GLTF file path is correct

### Texture Upload Fails

- Verify file size is under 10MB
- Check file format (PNG, JPEG, JPG, WebP only)
- Ensure `uploads/` directory is writable
- Check server logs for errors

### Performance Issues

- Reduce model complexity (decimate geometry)
- Optimize textures (reduce resolution)
- Use compressed texture formats
- Lower animation sample rate

### Optimization Not Working

- Verify Node.js tools are installed: `gltf-transform --help` and `gltfpack --version`
- Check server logs for optimization errors
- Ensure uploaded model is valid GLTF/GLB format
- Try with a smaller model first to verify setup
- Re-install optimization tools: `npm install -g @gltf-transform/cli gltfpack`

## Roadmap

### ✅ Completed (Week 1-2 MVP)
- [x] Professional-grade model optimization (3 presets)
- [x] Model upload & download system
- [x] Before/after statistics display
- [x] Integration with industry-standard tools (gltf-transform, gltfpack)
- [x] API endpoints for optimization
- [x] Streaming file uploads (up to 500MB)
- [x] Folder upload support for GLTF with dependencies
- [x] Format selection (GLB ↔ GLTF conversion)
- [x] Lossy compression option with quality warnings
- [x] Quality-focused compression by default
- [x] Automatic ZIP downloads for GLTF with dependencies
- [x] Dependency validation and completeness checks

### 🚧 In Progress (Week 3-4)
- [ ] Manual optimization controls (custom compression settings)
- [ ] LOD (Level of Detail) generation
- [ ] Target file size optimization (auto-preset selection)
- [ ] Format conversion (OBJ ↔ STL ↔ USDZ support)
- [ ] Batch export (multiple versions at once)
- [ ] Side-by-side model comparison view

### 📋 Planned (Week 4-6)
- [ ] Advanced editing features:
  - [ ] Transform controls (move/rotate/scale meshes)
  - [ ] Material & color editor
  - [ ] Mesh duplication/deletion
  - [ ] Vertex-level editing
- [ ] Template system (save/load model configurations)
- [ ] Part library & mixing (combine parts from different models)
- [ ] Variant generator (auto-create color/size variations)
- [ ] Batch processing (apply changes to multiple models)
- [ ] Project file export (.zip with model + settings)

### 💡 Future Ideas
- [ ] Real-time collaboration
- [ ] Cloud storage integration
- [ ] Animation timeline editor
- [ ] Material library/presets
- [ ] UV unwrapping tools
- [ ] Automated quality checks

## License

This project is provided as-is for educational and commercial use.

## Credits

- **Three.js** - https://threejs.org - 3D rendering engine
- **FastAPI** - https://fastapi.tiangolo.com - Python web framework
- **uv** - https://github.com/astral-sh/uv - Package manager
- **glTF-Transform** - https://gltf-transform.dev - GLTF optimization library
- **gltfpack** - https://meshoptimizer.org/gltf - Mesh compression tool
- **Khronos Group** - https://www.khronos.org/gltf - GLTF specification

## Support

For issues, questions, or contributions, please refer to the project repository.

---

**Version**: 0.3.0 (Quality & Format Release)
**Last Updated**: October 23, 2025

## What's New in v0.3.0

- 📁 **Folder Upload Support**: Upload entire GLTF projects with all dependencies
- 🔄 **Format Selection**: Choose output format (GLB, GLTF, or preserve original)
- ⚠️ **Lossy Compression Option**: Opt-in aggressive lossy compression for maximum size reduction
- 💎 **Quality-First Approach**: All presets now default to quality-focused compression
- 📦 **Smart ZIP Downloads**: Automatic ZIP creation for GLTF files with external dependencies
- ✅ **Dependency Validation**: Automatic checking for missing texture/bin files
