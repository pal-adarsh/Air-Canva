document.addEventListener('DOMContentLoaded', function() {
    // State management
    let currentMode = 'pen';
    let currentColor = 'blue';
    
    // DOM Elements
    const colorButtons = document.querySelectorAll('.color-btn');
    const toolButtons = document.querySelectorAll('.tool-btn');
    const brushSlider = document.getElementById('brush-slider');
    const brushSizeDisplay = document.getElementById('brush-size');
    const eraserSlider = document.getElementById('eraser-slider');
    const eraserSizeDisplay = document.getElementById('eraser-size');
    const eraserControl = document.getElementById('eraser-control');
    const modeBadge = document.getElementById('mode-badge');
    const modeText = document.getElementById('mode-text');
    const customColorPicker = document.getElementById('custom-color');
    
    // Action buttons
    const clearBtn = document.getElementById('clear-btn');
    const saveBtn = document.getElementById('save-btn');
    const undoBtn = document.getElementById('undo-btn');
    const redoBtn = document.getElementById('redo-btn');
    
    // Utility Functions
    function showNotification(message, type = 'info') {
        // Simple notification - can be enhanced with a library
        console.log(`[${type.toUpperCase()}] ${message}`);
    }
    
    function updateModeUI(mode) {
        currentMode = mode;
        const icons = {
            'pen': 'fa-pen',
            'eraser': 'fa-eraser'
        };
        const texts = {
            'pen': 'Pen Mode',
            'eraser': 'Eraser Mode'
        };
        
        modeBadge.querySelector('i').className = `fas ${icons[mode]}`;
        modeText.textContent = texts[mode];
        
        // Show/hide appropriate controls
        if (mode === 'eraser') {
            eraserControl.style.display = 'block';
        } else {
            eraserControl.style.display = 'none';
        }
    }
    
    async function fetchState() {
        try {
            const response = await fetch('/get_state');
            const state = await response.json();
            
            // Update UI based on state
            undoBtn.disabled = !state.can_undo;
            redoBtn.disabled = !state.can_redo;
            
            return state;
        } catch (error) {
            console.error('Error fetching state:', error);
        }
    }
    
    // Tool Selection
    toolButtons.forEach(button => {
        button.addEventListener('click', function() {
            const mode = this.dataset.mode;
            
            // Update active state
            toolButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // Send to backend
            fetch('/change_mode', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `mode=${mode}`
            }).then(response => response.json())
              .then(data => {
                  if (data.success) {
                      updateModeUI(mode);
                      showNotification(`Switched to ${mode} mode`, 'success');
                  }
              });
        });
    });
    
    // Color Selection
    colorButtons.forEach(button => {
        button.addEventListener('click', function() {
            const color = this.dataset.color;
            
            // Update active state
            colorButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // Animation
            this.style.animation = 'none';
            setTimeout(() => {
                this.style.animation = '';
            }, 10);
            
            currentColor = color;
            
            fetch('/change_color', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `color=${color}`
            }).then(() => {
                updateModeUI('pen');
                toolButtons.forEach(btn => {
                    if (btn.dataset.mode === 'pen') btn.classList.add('active');
                    else btn.classList.remove('active');
                });
                showNotification(`Color changed to ${color}`, 'success');
            });
        });
    });
    
    // Custom Color Picker
    customColorPicker.addEventListener('change', function() {
        const hexColor = this.value;
        // For custom colors, we'd need to add backend support
        // This is a placeholder for future enhancement
        showNotification('Custom color picker - feature coming soon!', 'info');
    });
    
    // Brush Size Control
    brushSlider.addEventListener('input', function() {
        const size = this.value;
        brushSizeDisplay.textContent = size;
        
        fetch('/change_brush', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: `size=${size}`
        });
    });
    
    // Eraser Size Control
    if (eraserSlider) {
        eraserSlider.addEventListener('input', function() {
            const size = this.value;
            eraserSizeDisplay.textContent = size;
            
            fetch('/set_eraser_size', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `size=${size}`
            });
        });
    }
    
    // Clear Canvas
    clearBtn.addEventListener('click', function(e) {
        e.preventDefault();
        
        // Confirmation
        if (!confirm('Are you sure you want to clear the canvas? This cannot be undone.')) {
            return;
        }
        
        this.style.animation = 'pulse 0.5s ease';
        setTimeout(() => {
            this.style.animation = '';
        }, 500);
        
        fetch('/clear', { 
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            }
        }).then(() => {
            showNotification('Canvas cleared', 'success');
            fetchState();
        });
    });
    
    // Save Image
    saveBtn.addEventListener('click', function() {
        this.style.animation = 'pulse 0.5s ease';
        setTimeout(() => {
            this.style.animation = '';
        }, 500);
        showNotification('Downloading image...', 'info');
    });
    
    // Undo
    undoBtn.addEventListener('click', function() {
        fetch('/undo', { 
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            }
        }).then(response => response.json())
          .then(data => {
              if (data.success) {
                  showNotification('Undo successful', 'success');
              } else {
                  showNotification('Nothing to undo', 'info');
              }
              fetchState();
          });
    });
    
    // Redo
    redoBtn.addEventListener('click', function() {
        fetch('/redo', { 
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            }
        }).then(response => response.json())
          .then(data => {
              if (data.success) {
                  showNotification('Redo successful', 'success');
              } else {
                  showNotification('Nothing to redo', 'info');
              }
              fetchState();
          });
    });
    
    // Keyboard Shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl+Z - Undo
        if (e.ctrlKey && e.key === 'z') {
            e.preventDefault();
            undoBtn.click();
        }
        
        // Ctrl+Y - Redo
        if (e.ctrlKey && e.key === 'y') {
            e.preventDefault();
            redoBtn.click();
        }
        
        // E - Eraser
        if (e.key === 'e' || e.key === 'E') {
            e.preventDefault();
            const eraserBtn = document.querySelector('[data-mode="eraser"]');
            if (eraserBtn) eraserBtn.click();
        }
        
        // P - Pen
        if (e.key === 'p' || e.key === 'P') {
            e.preventDefault();
            const penBtn = document.querySelector('[data-mode="pen"]');
            if (penBtn) penBtn.click();
        }
        
        // C - Clear
        if (e.key === 'c' || e.key === 'C') {
            if (!e.ctrlKey) {
                e.preventDefault();
                clearBtn.click();
            }
        }
    });
    
    // Panel Collapse/Expand
    window.togglePanel = function(header) {
        const panel = header.closest('.panel');
        const content = panel.querySelector('.panel-content');
        const icon = header.querySelector('.toggle-icon');
        
        panel.classList.toggle('collapsed');
        
        if (panel.classList.contains('collapsed')) {
            content.style.maxHeight = '0';
            icon.style.transform = 'rotate(-90deg)';
        } else {
            content.style.maxHeight = content.scrollHeight + 'px';
            icon.style.transform = 'rotate(0deg)';
        }
    };
    
    // Initialize state
    fetchState();
    
    // Update state periodically
    setInterval(fetchState, 2000);
    
    // Connection status monitoring
    let lastUpdate = Date.now();
    const statusIndicator = document.querySelector('.status-indicator');
    const statusText = document.getElementById('status-text');
    const videoElement = document.getElementById('video');
    
    // Monitor video feed for connectivity
    if (videoElement) {
        videoElement.addEventListener('error', function() {
            statusIndicator.style.background = '#ef4444';
            statusText.textContent = 'Disconnected';
        });
        
        videoElement.addEventListener('load', function() {
            statusIndicator.style.background = '#22c55e';
            statusText.textContent = 'Connected';
        });
    }
    
    // Add smooth scroll to sidebar
    const sidebar = document.querySelector('.sidebar');
    if (sidebar) {
        sidebar.style.scrollBehavior = 'smooth';
    }
    
    console.log('Air Canvas v2.0 initialized successfully!');
    console.log('Keyboard shortcuts:');
    console.log('  Ctrl+Z: Undo');
    console.log('  Ctrl+Y: Redo');
    console.log('  E: Eraser mode');
    console.log('  P: Pen mode');
    console.log('  C: Clear canvas');
});
