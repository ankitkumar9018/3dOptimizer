/**
 * 3D Model Optimization Module
 * Handles model upload, optimization presets, and statistics
 */

class ModelOptimizer {
    constructor() {
        this.uploadId = null;           // Upload directory ID
        this.mainFile = null;           // Main GLTF/GLB filename
        this.uploadedFilename = null;   // For backward compatibility
        this.optimizedFilename = null;
        this.originalStats = null;
        this.optimizedStats = null;
        this.originalFormat = null;     // Track original file format

        this.setupEventListeners();
    }

    setupEventListeners() {
        console.log('Setting up optimizer event listeners...');

        // Model upload - individual files
        const uploadBtn = document.getElementById('upload-model-btn');
        const modelUpload = document.getElementById('model-upload');

        if (uploadBtn && modelUpload) {
            uploadBtn.addEventListener('click', () => {
                console.log('Upload files button clicked');
                modelUpload.click();
            });

            modelUpload.addEventListener('change', async (e) => {
                const files = Array.from(e.target.files);
                if (files.length > 0) {
                    await this.uploadModel(files);
                }
            });
        }

        // Folder upload
        const uploadFolderBtn = document.getElementById('upload-folder-btn');
        const folderUpload = document.getElementById('folder-upload');

        if (uploadFolderBtn && folderUpload) {
            uploadFolderBtn.addEventListener('click', () => {
                console.log('Upload folder button clicked');
                folderUpload.click();
            });

            folderUpload.addEventListener('change', async (e) => {
                const files = Array.from(e.target.files);
                if (files.length > 0) {
                    console.log('Folder selected, processing files...');
                    await this.uploadModel(files, true); // Pass true to indicate folder upload
                }
            });
        }

        // Optimization preset buttons
        document.getElementById('optimize-aggressive')?.addEventListener('click', () => {
            this.optimizeWithPreset('aggressive');
        });

        document.getElementById('optimize-balanced')?.addEventListener('click', () => {
            this.optimizeWithPreset('balanced');
        });

        document.getElementById('optimize-quality')?.addEventListener('click', () => {
            this.optimizeWithPreset('quality');
        });

        // Download optimized model
        document.getElementById('download-optimized')?.addEventListener('click', () => {
            this.downloadOptimized();
        });

        console.log('Optimizer event listeners set up');
    }

    async uploadModel(files, isFolderUpload = false) {
        // files is an array of File objects
        const fileNames = files.map(f => f.name).join(', ');
        console.log('Uploading files:', fileNames);

        if (isFolderUpload) {
            console.log('Folder upload detected, preserving paths:');
            files.forEach(f => {
                console.log(`  ${f.webkitRelativePath || f.name}`);
            });
        }

        const statusEl = document.getElementById('upload-status');
        statusEl.textContent = 'Uploading...';
        statusEl.style.color = '#9ca3af';

        try {
            const formData = new FormData();

            // Check if multiple files or single file
            if (files.length > 1) {
                // Multi-file upload - append all files
                files.forEach(file => {
                    formData.append('files', file);
                });

                const response = await fetch('/api/optimize/upload-with-assets', {
                    method: 'POST',
                    body: formData,
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Upload failed');
                }

                const result = await response.json();
                console.log('Multi-file upload successful:', result);

                // Store upload information
                this.uploadId = result.upload_id;
                this.mainFile = result.main_file;
                this.uploadedFilename = result.main_file; // For backward compatibility
                this.originalStats = result.stats;
                // Detect original format
                this.originalFormat = result.main_file.toLowerCase().endsWith('.glb') ? 'glb' : 'gltf';

                // Build status message
                let statusMsg = `Uploaded: ${result.main_file} + ${result.files_uploaded - 1} asset(s)`;

                // Check if dependencies are complete
                if (result.dependencies && !result.dependencies.complete) {
                    statusMsg += ` ⚠️ Missing ${result.dependencies.missing.length} file(s)`;
                    statusEl.style.color = '#f59e0b'; // Orange for warning

                    // Log missing files for debugging
                    console.warn('Missing dependencies:', result.dependencies.missing);

                    // Show warning to user
                    alert(`Warning: Some dependencies are missing:\n${result.dependencies.missing.join('\n')}\n\nOptimization may fail. Please upload all required files.`);
                } else {
                    statusEl.style.color = '#16a34a'; // Green for success
                }

                statusEl.textContent = statusMsg;

            } else {
                // Single file upload - use legacy endpoint
                formData.append('file', files[0]);

                const response = await fetch('/api/optimize/upload', {
                    method: 'POST',
                    body: formData,
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Upload failed');
                }

                const result = await response.json();
                console.log('Single-file upload successful:', result);

                // For single file, use filename as both uploadId and mainFile
                this.uploadId = result.filename.replace(/\.[^/.]+$/, ''); // Remove extension
                this.mainFile = result.filename;
                this.uploadedFilename = result.filename;
                this.originalStats = result.stats;
                // Detect original format
                this.originalFormat = result.filename.toLowerCase().endsWith('.glb') ? 'glb' : 'gltf';

                statusEl.textContent = `Uploaded: ${result.filename} (${result.size_mb} MB)`;
                statusEl.style.color = '#16a34a';
            }

            // Enable optimization buttons
            document.getElementById('optimize-aggressive').disabled = false;
            document.getElementById('optimize-balanced').disabled = false;
            document.getElementById('optimize-quality').disabled = false;

            // Update original stats display
            const sizeMb = this.originalStats.file_size_mb || 0;
            document.getElementById('original-size').textContent = `${sizeMb} MB`;

            if (this.originalStats.triangles) {
                document.getElementById('original-triangles').textContent =
                    this.originalStats.triangles.toLocaleString();
            }

            // Load the uploaded model into the viewer
            const viewerUrl = files.length > 1
                ? `/uploads/${this.uploadId}/${this.mainFile}`
                : `/uploads/${this.uploadedFilename}`;
            await this.loadModelIntoViewer(viewerUrl);

        } catch (error) {
            console.error('Upload error:', error);
            statusEl.textContent = `Error: ${error.message}`;
            statusEl.style.color = '#dc2626';
        }
    }

    async loadModelIntoViewer(url) {
        console.log('Loading model into viewer:', url);

        // Call the viewer's loadModel method
        if (window.viewer && typeof window.viewer.loadModel === 'function') {
            try {
                await window.viewer.loadModel(url);
                console.log('Model loaded into viewer successfully');
            } catch (error) {
                console.error('Failed to load model into viewer:', error);
            }
        } else {
            console.warn('Viewer not available yet');
        }
    }

    async optimizeWithPreset(preset) {
        if (!this.uploadId || !this.mainFile) {
            alert('Please upload a model first');
            return;
        }

        // Get selected output format
        const selectedFormat = document.querySelector('input[name="output-format"]:checked').value;
        let outputFormat = selectedFormat;

        // If "original" is selected, use the detected original format
        if (selectedFormat === 'original') {
            outputFormat = this.originalFormat || 'glb';
        }

        // Get lossy compression setting
        const enableLossy = document.getElementById('enable-lossy').checked;

        console.log('Optimizing with preset:', preset, 'upload_id:', this.uploadId, 'main_file:', this.mainFile, 'output_format:', outputFormat, 'lossy:', enableLossy);

        const statusEl = document.getElementById('optimization-status');
        const statsEl = document.getElementById('optimization-stats');

        // Disable buttons during optimization
        this.setOptimizationButtonsState(true);

        const formatLabel = selectedFormat === 'original' ? `original format (${outputFormat.toUpperCase()})` : outputFormat.toUpperCase();
        const lossyLabel = enableLossy ? ' (lossy compression)' : '';
        statusEl.textContent = `Optimizing with ${preset} preset to ${formatLabel}${lossyLabel}...`;
        statusEl.style.color = '#2563eb';

        try {
            const formData = new FormData();
            formData.append('upload_id', this.uploadId);
            formData.append('main_file', this.mainFile);
            formData.append('output_format', outputFormat);
            formData.append('lossy', enableLossy);

            const response = await fetch(`/api/optimize/preset/${preset}`, {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Optimization failed');
            }

            const result = await response.json();
            console.log('Optimization successful:', result);

            this.optimizedFilename = result.output_filename;
            this.optimizedStats = result.optimized;

            // Update UI
            statusEl.textContent = `Optimized! ${result.size_reduction_percent}% smaller`;
            statusEl.style.color = '#16a34a';

            // Show stats
            statsEl.style.display = 'block';
            document.getElementById('optimized-size').textContent =
                `${result.optimized.file_size_mb} MB`;

            if (result.optimized.triangles) {
                document.getElementById('optimized-triangles').textContent =
                    result.optimized.triangles.toLocaleString();
            }

            document.getElementById('savings-percent').textContent =
                `-${result.size_reduction_percent}%`;

            // Enable download button
            document.getElementById('download-optimized').disabled = false;

            // Load optimized model into viewer
            await this.loadModelIntoViewer(result.output_url);

        } catch (error) {
            console.error('Optimization error:', error);
            statusEl.textContent = `Error: ${error.message}`;
            statusEl.style.color = '#dc2626';
        } finally {
            this.setOptimizationButtonsState(false);
        }
    }

    setOptimizationButtonsState(disabled) {
        document.getElementById('optimize-aggressive').disabled = disabled;
        document.getElementById('optimize-balanced').disabled = disabled;
        document.getElementById('optimize-quality').disabled = disabled;
    }

    downloadOptimized() {
        if (!this.optimizedFilename) {
            alert('No optimized model available');
            return;
        }

        console.log('Downloading optimized model:', this.optimizedFilename);

        // Build download URL - include upload_id if it's a folder upload
        let downloadUrl;
        if (this.uploadId && this.uploadId !== this.optimizedFilename.replace(/\.[^/.]+$/, '')) {
            // Folder upload - include upload_id in path
            downloadUrl = `/api/optimize/download/${this.uploadId}/${this.optimizedFilename}`;
        } else {
            // Direct file upload
            downloadUrl = `/api/optimize/download/${this.optimizedFilename}`;
        }

        console.log('Download URL:', downloadUrl);

        // Create download link
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = this.optimizedFilename;
        link.click();
    }
}

// Initialize optimizer when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.modelOptimizer = new ModelOptimizer();
    });
} else {
    window.modelOptimizer = new ModelOptimizer();
}
