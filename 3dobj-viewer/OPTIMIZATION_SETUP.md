# Optimization Tools Setup

## Required: Node.js Optimization Tools

The optimization engine uses industry-standard Node.js CLI tools for GLTF optimization.

### 1. Install Node.js

If you don't have Node.js installed:
```bash
# macOS (using Homebrew)
brew install node

# Or download from: https://nodejs.org/
```

### 2. Install Optimization Tools

```bash
# Install gltf-transform CLI (primary optimizer)
npm install -g @gltf-transform/cli

# Install gltfpack (mesh compression)
npm install -g gltfpack

# Verify installation
gltf-transform --version
gltfpack --version
```

### 3. Test Installation

```bash
# Test gltf-transform
gltf-transform --help

# Should show available commands:
# - optimize
# - draco
# - meshopt
# - resize
# - etc.
```

## Optimization Capabilities

Once installed, the system can perform:

**Geometry Optimization:**
- Draco compression (70-90% size reduction)
- Meshopt compression (fast, 50-70% reduction)
- Mesh simplification (polygon reduction)

**Texture Optimization:**
- WebP conversion (50-80% smaller than PNG/JPG)
- KTX2 + Basis compression (GPU-optimized)
- Resolution reduction
- Quality adjustment

**Model Cleanup:**
- Remove duplicate vertices/materials
- Prune unused nodes
- Optimize draw calls
- Flatten transforms

## Troubleshooting

**Issue:** `command not found: gltf-transform`
**Solution:** Make sure npm global bin is in your PATH
```bash
npm config get prefix
# Add /bin to your PATH if needed
```

**Issue:** Permission errors during npm install
**Solution:** Use `sudo npm install -g` or fix npm permissions
```bash
sudo npm install -g @gltf-transform/cli gltfpack
```

## Optional: Image Optimization

For advanced texture optimization:
```bash
npm install -g sharp-cli
```

## Manual Testing

Test the optimization manually:
```bash
cd static/models

# Basic optimization
gltf-transform optimize 20251021_DEINS_Card.gltf test_output.glb

# With Draco compression
gltf-transform draco 20251021_DEINS_Card.gltf test_draco.glb

# Check file sizes
ls -lh *.glb
```

You should see significant file size reductions!
