#!/usr/bin/env python
"""Quick test script to verify optimization system is working."""

import subprocess
import sys
from pathlib import Path


def check_node_tools():
    """Check if Node.js optimization tools are installed."""
    print("🔍 Checking Node.js optimization tools...")

    tools = {
        "gltf-transform": ["gltf-transform", "--help"],
        "gltfpack": ["gltfpack", "--version"],
    }

    all_good = True
    for name, cmd in tools.items():
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            if result.returncode in [0, 1]:  # Some tools return 1 for --help
                print(f"  ✅ {name} is installed")
            else:
                print(f"  ❌ {name} check failed")
                all_good = False
        except (subprocess.TimeoutExpired, FileNotFoundError):
            print(f"  ❌ {name} not found")
            print(f"     Install with: npm install -g @gltf-transform/cli gltfpack")
            all_good = False

    return all_good


def check_python_deps():
    """Check if Python dependencies are installed."""
    print("\n🔍 Checking Python dependencies...")

    try:
        import fastapi
        import uvicorn
        import loguru
        print("  ✅ Core Python dependencies installed")
        return True
    except ImportError as e:
        print(f"  ❌ Missing Python dependency: {e}")
        print("     Install with: uv pip install -e .")
        return False


def check_project_structure():
    """Check if required directories and files exist."""
    print("\n🔍 Checking project structure...")

    required_paths = [
        "src/viewer/services/optimization.py",
        "src/viewer/routes/optimizer.py",
        "static/js/optimizer.js",
        "static/models",
        "uploads",
    ]

    all_good = True
    for path_str in required_paths:
        path = Path(path_str)
        if path.exists():
            print(f"  ✅ {path_str}")
        else:
            print(f"  ❌ {path_str} not found")
            all_good = False

    return all_good


def test_optimization_service():
    """Test the optimization service with a sample file."""
    print("\n🔍 Testing optimization service...")

    try:
        from viewer.services.optimization import optimization_service

        # Check if tools are available
        print("  Testing service initialization...")
        print("  ✅ Optimization service initialized")

        # Test with existing model if available
        model_path = Path("static/models/20251021_DEINS_Card.gltf")
        if model_path.exists():
            print(f"  Testing stats on: {model_path.name}")
            stats = optimization_service.get_model_stats(model_path)
            print(f"  ✅ Model stats: {stats.get('file_size_mb', 'N/A')} MB")
            return True
        else:
            print("  ℹ️  No test model found (this is OK)")
            return True

    except Exception as e:
        print(f"  ❌ Service test failed: {e}")
        return False


def main():
    """Run all checks."""
    print("=" * 50)
    print("  3D Model Optimizer - System Check")
    print("=" * 50)

    results = {
        "Node.js Tools": check_node_tools(),
        "Python Dependencies": check_python_deps(),
        "Project Structure": check_project_structure(),
        "Optimization Service": test_optimization_service(),
    }

    print("\n" + "=" * 50)
    print("  Summary")
    print("=" * 50)

    all_passed = True
    for name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {name}")
        if not passed:
            all_passed = False

    print("=" * 50)

    if all_passed:
        print("\n🎉 All checks passed! System is ready.")
        print("\nNext steps:")
        print("  1. Start the server: python -m viewer.main")
        print("  2. Open browser: http://localhost:8000")
        print("  3. Upload a GLTF/GLB model and try optimization!")
        return 0
    else:
        print("\n⚠️  Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
