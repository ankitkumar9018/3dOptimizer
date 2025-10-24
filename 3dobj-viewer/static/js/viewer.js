/**
 * 3D Object Viewer - Three.js Implementation
 * Features: GLTF loading, texture swapping, animations, export
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

class ModelViewer {
    constructor() {
        this.canvas = document.getElementById('viewer-canvas');
        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.controls = null;
        this.model = null;
        this.mixer = null;
        this.animations = [];
        this.clock = new THREE.Clock();
        this.selectedMesh = null;
        this.textures = new Map();

        // Settings
        this.showWireframe = false;
        this.showGrid = true;
        this.transparentBg = false;
        this.animationSpeed = 1.0;

        // Stats
        this.frameCount = 0;
        this.fps = 0;
        this.lastTime = performance.now();

        this.init();
    }

    init() {
        this.setupScene();
        this.setupCamera();
        this.setupRenderer();
        this.setupLights();
        this.setupControls();
        this.setupGrid();
        this.showEmptyState();  // Show empty state instead of auto-loading
        this.setupEventListeners();
        this.animate();
    }

    setupScene() {
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(0x000000); // Black background
    }

    setupCamera() {
        const aspect = this.canvas.clientWidth / this.canvas.clientHeight;
        this.camera = new THREE.PerspectiveCamera(45, aspect, 0.1, 1000);
        this.camera.position.set(5, 3, 8);
        this.initialCameraPosition = this.camera.position.clone();
    }

    setupRenderer() {
        this.renderer = new THREE.WebGLRenderer({
            canvas: this.canvas,
            antialias: true,
            preserveDrawingBuffer: true, // Required for screenshots
        });
        this.renderer.setPixelRatio(window.devicePixelRatio);
        this.renderer.setSize(this.canvas.clientWidth, this.canvas.clientHeight);
        this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
        this.renderer.toneMappingExposure = 1.2; // Moderate exposure for metallic materials
        this.renderer.outputColorSpace = THREE.SRGBColorSpace;

        // Enable better material rendering
        this.renderer.shadowMap.enabled = true;
        this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

        console.log('Renderer initialized with exposure:', this.renderer.toneMappingExposure);
    }

    setupLights() {
        // Moderate ambient light for metallic materials
        const ambient = new THREE.AmbientLight(0xffffff, 0.8);
        this.scene.add(ambient);

        // Main directional light for golden highlights
        const directional = new THREE.DirectionalLight(0xffffff, 1.5);
        directional.position.set(5, 10, 7.5);
        directional.castShadow = true;
        this.scene.add(directional);

        // Warm hemisphere light to enhance golden tones
        const hemisphere = new THREE.HemisphereLight(0xffffcc, 0x444444, 1.0);
        this.scene.add(hemisphere);

        // Point lights for highlights
        const pointLight1 = new THREE.PointLight(0xffffee, 1.2);
        pointLight1.position.set(-5, 5, 5);
        this.scene.add(pointLight1);

        const pointLight2 = new THREE.PointLight(0xffffee, 0.8);
        pointLight2.position.set(5, -5, -5);
        this.scene.add(pointLight2);

        // Front light for details
        const frontLight = new THREE.PointLight(0xffffff, 1.0);
        frontLight.position.set(0, 0, 10);
        this.scene.add(frontLight);

        console.log('Lighting setup complete - optimized for metallic materials');
    }

    setupControls() {
        this.controls = new OrbitControls(this.camera, this.renderer.domElement);
        this.controls.enableDamping = true;
        this.controls.dampingFactor = 0.05;
        this.controls.screenSpacePanning = true;
        this.controls.minDistance = 1;
        this.controls.maxDistance = 50;
        this.controls.maxPolarAngle = Math.PI;
    }

    setupGrid() {
        this.gridHelper = new THREE.GridHelper(20, 20, 0x444444, 0x222222);
        this.scene.add(this.gridHelper);
    }

    async loadModel(modelUrl) {
        if (!modelUrl) {
            console.error('No model URL provided');
            return;
        }

        const loader = new GLTFLoader();

        // Set up Draco decoder for Draco-compressed models (aggressive preset)
        const dracoLoader = new DRACOLoader();
        dracoLoader.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
        loader.setDRACOLoader(dracoLoader);

        // Set up Meshopt decoder for Meshopt-compressed models (balanced/quality presets)
        loader.setMeshoptDecoder(MeshoptDecoder);

        const loadingEl = document.getElementById('loading');

        try {
            loadingEl.classList.remove('hidden');

            // Clear previous model if exists
            if (this.model) {
                this.scene.remove(this.model);
                this.model.traverse((child) => {
                    if (child.geometry) child.geometry.dispose();
                    if (child.material) {
                        if (Array.isArray(child.material)) {
                            child.material.forEach(material => material.dispose());
                        } else {
                            child.material.dispose();
                        }
                    }
                });
                this.model = null;
            }

            console.log('Loading model from:', modelUrl);
            const gltf = await loader.loadAsync(modelUrl);

            this.model = gltf.scene;
            this.scene.add(this.model);

            // Add environment map for PBR materials
            const pmremGenerator = new THREE.PMREMGenerator(this.renderer);
            pmremGenerator.compileEquirectangularShader();

            // Create a simple gradient environment
            const scene2 = new THREE.Scene();
            scene2.background = new THREE.Color(0xffffff);
            const renderTarget = pmremGenerator.fromScene(scene2);
            this.scene.environment = renderTarget.texture;
            pmremGenerator.dispose();

            console.log('Environment map created for PBR materials');

            // Center model
            const box = new THREE.Box3().setFromObject(this.model);
            const center = box.getCenter(new THREE.Vector3());
            const size = box.getSize(new THREE.Vector3());
            this.model.position.sub(center);

            console.log('Model size:', size);
            console.log('Model center:', center);

            // Setup animations
            if (gltf.animations && gltf.animations.length > 0) {
                this.mixer = new THREE.AnimationMixer(this.model);
                this.animations = gltf.animations.map(clip => {
                    return this.mixer.clipAction(clip);
                });
                console.log('Animations loaded:', gltf.animations.length);
            } else {
                console.log('No animations found in model');
            }

            // Cache textures from model
            this.cacheModelTextures();

            // Setup mesh selection
            this.setupMeshSelection();

            // Update stats
            this.updateStats();

            console.log('Model loaded successfully:', gltf);
            console.log('Model has', gltf.scene.children.length, 'root children');
            loadingEl.classList.add('hidden');
        } catch (error) {
            console.error('Error loading model:', error);
            loadingEl.innerHTML = '<p style="color: #dc2626;">Error loading model</p>';
        }
    }

    showEmptyState() {
        // Hide loading indicator
        const loadingEl = document.getElementById('loading');
        if (loadingEl) {
            loadingEl.classList.add('hidden');
        }

        // Show empty state message
        const textureList = document.getElementById('texture-list');
        if (textureList) {
            textureList.innerHTML = '<p class="text-muted">Upload a model to get started</p>';
        }

        // Clear stats
        document.getElementById('vertex-count').textContent = '-';
        document.getElementById('triangle-count').textContent = '-';
        document.getElementById('material-count').textContent = '-';

        console.log('Empty state displayed');
    }

    cacheModelTextures() {
        this.model.traverse((child) => {
            if (child.isMesh && child.material) {
                const materials = Array.isArray(child.material) ? child.material : [child.material];
                materials.forEach(material => {
                    if (material.map) {
                        this.textures.set(child.name, material.map);
                    }
                });
            }
        });
    }

    setupMeshSelection() {
        const textureList = document.getElementById('texture-list');
        textureList.innerHTML = '';

        let meshCount = 0;
        this.model.traverse((child) => {
            if (child.isMesh) {
                meshCount++;
                const item = document.createElement('div');
                item.className = 'texture-item';
                item.textContent = child.name || 'Unnamed Mesh';
                item.dataset.meshName = child.name;

                item.addEventListener('click', () => {
                    document.querySelectorAll('.texture-item').forEach(el => {
                        el.classList.remove('selected');
                    });
                    item.classList.add('selected');
                    this.selectedMesh = child;
                    console.log('Selected mesh:', child.name);
                });

                textureList.appendChild(item);
            }
        });

        console.log(`Found ${meshCount} meshes in the model`);
    }

    async uploadTexture(file) {
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/api/textures/upload', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                throw new Error('Upload failed');
            }

            const data = await response.json();
            console.log('Texture uploaded:', data);

            // Apply texture to selected mesh
            if (this.selectedMesh) {
                const textureLoader = new THREE.TextureLoader();
                const texture = await textureLoader.loadAsync(data.url);
                texture.colorSpace = THREE.SRGBColorSpace;
                texture.flipY = false; // GLTF uses different UV coords

                if (this.selectedMesh.material) {
                    if (Array.isArray(this.selectedMesh.material)) {
                        this.selectedMesh.material.forEach(mat => {
                            mat.map = texture;
                            mat.needsUpdate = true;
                        });
                    } else {
                        this.selectedMesh.material.map = texture;
                        this.selectedMesh.material.needsUpdate = true;
                    }
                }

                console.log('Texture applied to:', this.selectedMesh.name);
            }

            return data;
        } catch (error) {
            console.error('Error uploading texture:', error);
            throw error;
        }
    }

    toggleWireframe() {
        this.showWireframe = !this.showWireframe;

        if (this.model) {
            this.model.traverse((child) => {
                if (child.isMesh) {
                    if (Array.isArray(child.material)) {
                        child.material.forEach(mat => mat.wireframe = this.showWireframe);
                    } else {
                        child.material.wireframe = this.showWireframe;
                    }
                }
            });
        }
    }

    toggleGrid() {
        this.showGrid = !this.showGrid;
        this.gridHelper.visible = this.showGrid;
    }

    resetCamera() {
        this.camera.position.copy(this.initialCameraPosition);
        this.controls.target.set(0, 0, 0);
        this.controls.update();
    }

    playAnimation() {
        if (this.animations.length > 0) {
            this.animations.forEach(action => {
                action.timeScale = this.animationSpeed;
                action.play();
            });
        }
    }

    pauseAnimation() {
        if (this.animations.length > 0) {
            this.animations.forEach(action => action.paused = true);
        }
    }

    setAnimationSpeed(speed) {
        this.animationSpeed = speed;
        if (this.animations.length > 0) {
            this.animations.forEach(action => {
                action.timeScale = speed;
            });
        }
    }

    takeScreenshot() {
        const originalBg = this.scene.background;

        if (this.transparentBg) {
            this.scene.background = null;
            this.renderer.setClearColor(0x000000, 0);
        }

        this.renderer.render(this.scene, this.camera);

        this.canvas.toBlob((blob) => {
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.download = `3d-model-${Date.now()}.png`;
            link.href = url;
            link.click();
            URL.revokeObjectURL(url);
        });

        if (this.transparentBg) {
            this.scene.background = originalBg;
        }
    }

    exportGLTF() {
        if (!this.model) return;

        const exporter = new GLTFExporter();

        exporter.parse(
            this.model,
            (result) => {
                const blob = new Blob([JSON.stringify(result)], { type: 'application/json' });
                const url = URL.createObjectURL(blob);
                const link = document.createElement('a');
                link.download = `exported-model-${Date.now()}.gltf`;
                link.href = url;
                link.click();
                URL.revokeObjectURL(url);
            },
            (error) => {
                console.error('Export failed:', error);
            },
            { binary: false }
        );
    }

    updateStats() {
        if (!this.model) return;

        let vertices = 0;
        let triangles = 0;
        let materials = new Set();

        this.model.traverse((child) => {
            if (child.isMesh) {
                const geometry = child.geometry;
                if (geometry.attributes.position) {
                    vertices += geometry.attributes.position.count;
                }
                if (geometry.index) {
                    triangles += geometry.index.count / 3;
                } else if (geometry.attributes.position) {
                    triangles += geometry.attributes.position.count / 3;
                }

                if (Array.isArray(child.material)) {
                    child.material.forEach(mat => materials.add(mat.uuid));
                } else {
                    materials.add(child.material.uuid);
                }
            }
        });

        document.getElementById('vertex-count').textContent = vertices.toLocaleString();
        document.getElementById('triangle-count').textContent = Math.floor(triangles).toLocaleString();
        document.getElementById('material-count').textContent = materials.size;
    }

    updateFPS() {
        this.frameCount++;
        const currentTime = performance.now();

        if (currentTime >= this.lastTime + 1000) {
            this.fps = Math.round((this.frameCount * 1000) / (currentTime - this.lastTime));
            document.getElementById('fps-count').textContent = this.fps;
            this.frameCount = 0;
            this.lastTime = currentTime;
        }
    }

    onWindowResize() {
        const width = this.canvas.clientWidth;
        const height = this.canvas.clientHeight;

        this.camera.aspect = width / height;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(width, height);
    }

    setupEventListeners() {
        console.log('Setting up event listeners...');

        // Window resize
        window.addEventListener('resize', () => this.onWindowResize());

        // Camera controls
        document.getElementById('reset-camera').addEventListener('click', () => {
            console.log('Reset camera button clicked');
            this.resetCamera();
        });
        document.getElementById('toggle-wireframe').addEventListener('click', () => {
            console.log('Toggle wireframe button clicked');
            this.toggleWireframe();
        });
        document.getElementById('toggle-grid').addEventListener('click', () => {
            console.log('Toggle grid button clicked');
            this.toggleGrid();
        });

        // Animation controls
        document.getElementById('play-animation').addEventListener('click', () => {
            console.log('Play animation button clicked');
            this.playAnimation();
        });
        document.getElementById('pause-animation').addEventListener('click', () => {
            console.log('Pause animation button clicked');
            this.pauseAnimation();
        });
        document.getElementById('animation-speed').addEventListener('input', (e) => {
            const speed = parseFloat(e.target.value);
            console.log('Animation speed changed to:', speed);
            this.setAnimationSpeed(speed);
            document.getElementById('speed-value').textContent = `${speed.toFixed(1)}x`;
        });

        // Texture upload
        document.getElementById('upload-btn').addEventListener('click', () => {
            console.log('Upload texture button clicked');
            document.getElementById('texture-upload').click();
        });

        document.getElementById('texture-upload').addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (file) {
                if (!this.selectedMesh) {
                    alert('Please select a mesh first');
                    return;
                }
                try {
                    await this.uploadTexture(file);
                    alert('Texture uploaded and applied successfully!');
                } catch (error) {
                    alert('Failed to upload texture');
                }
            }
        });

        // Export controls
        document.getElementById('screenshot').addEventListener('click', () => {
            console.log('Screenshot button clicked');
            this.takeScreenshot();
        });
        document.getElementById('export-gltf').addEventListener('click', () => {
            console.log('Export GLTF button clicked');
            this.exportGLTF();
        });
        document.getElementById('transparent-bg').addEventListener('change', (e) => {
            this.transparentBg = e.target.checked;
            console.log('Transparent background:', this.transparentBg);
        });

        console.log('All event listeners set up successfully');
    }

    animate() {
        requestAnimationFrame(() => this.animate());

        const delta = this.clock.getDelta();

        // Update controls
        this.controls.update();

        // Update animations
        if (this.mixer) {
            this.mixer.update(delta);
        }

        // Update FPS
        this.updateFPS();

        // Render
        this.renderer.render(this.scene, this.camera);
    }
}

// Initialize viewer when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.viewer = new ModelViewer();
    });
} else {
    window.viewer = new ModelViewer();
}
