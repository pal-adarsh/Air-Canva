document.addEventListener('DOMContentLoaded', () => {
    const state = {
        mode: 'pen',
        color: 'blue',
        canUndo: false,
        canRedo: false,
    };

    const INK_GLOWS = {
        blue: 'rgba(59, 130, 246, 0.18)',
        red: 'rgba(239, 68, 68, 0.18)',
        green: 'rgba(34, 197, 94, 0.18)',
        yellow: 'rgba(234, 179, 8, 0.16)',
        orange: 'rgba(249, 115, 22, 0.18)',
        purple: 'rgba(168, 85, 247, 0.18)',
        pink: 'rgba(236, 72, 153, 0.18)',
        cyan: 'rgba(6, 182, 212, 0.18)',
        white: 'rgba(248, 250, 252, 0.14)',
        black: 'rgba(148, 163, 184, 0.12)',
    };

    const dom = {
        stage: document.getElementById('stage'),
        toolButtons: document.querySelectorAll('.tool-btn'),
        colorButtons: document.querySelectorAll('.color-btn'),
        activeColorLabel: document.getElementById('active-color-label'),
        brushSlider: document.getElementById('brush-slider'),
        brushSize: document.getElementById('brush-size'),
        eraserSlider: document.getElementById('eraser-slider'),
        eraserSize: document.getElementById('eraser-size'),
        eraserControl: document.getElementById('eraser-control'),
        modeBadge: document.getElementById('mode-badge'),
        modeText: document.getElementById('mode-text'),
        undoBtn: document.getElementById('undo-btn'),
        redoBtn: document.getElementById('redo-btn'),
        clearBtn: document.getElementById('clear-btn'),
        clearLabel: document.getElementById('clear-label'),
        saveBtn: document.getElementById('save-btn'),
        guideToggle: document.getElementById('guide-toggle'),
        guideContent: document.getElementById('guide-content'),
        shortcutsBtn: document.getElementById('shortcuts-btn'),
        shortcutsModal: document.getElementById('shortcuts-modal'),
        closeShortcuts: document.getElementById('close-shortcuts'),
        statusPill: document.getElementById('connection-status'),
        statusText: document.getElementById('status-text'),
        video: document.getElementById('video'),
        cameraFallback: document.getElementById('camera-fallback'),
        retryCameraBtn: document.getElementById('retry-camera-btn'),
        toast: document.getElementById('toast'),
    };

    let toastTimer = null;
    let clearConfirmTimer = null;
    let isConfirmingClear = false;

    function showToast(message, isError = false) {
        if (!dom.toast) return;
        dom.toast.textContent = message;
        dom.toast.classList.toggle('is-error', isError);
        dom.toast.hidden = false;

        window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(() => {
            dom.toast.hidden = true;
        }, 2200);
    }

    function getErrorMessage(error, fallback) {
        if (error instanceof Error && (error.name === 'TimeoutError' || error.name === 'AbortError')) {
            return 'Request timed out — please try again';
        }
        return error instanceof Error && error.message ? error.message : fallback;
    }

    const api = {
        async postForm(url, params = {}, expectJson = false) {
            const response = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: new URLSearchParams(params).toString(),
                signal: AbortSignal.timeout(8000),
            });
            if (!response.ok) {
                const payload = await response.json().catch(() => null);
                const msg = payload?.error?.message || `Request failed (${response.status})`;
                throw new Error(msg);
            }
            return expectJson ? response.json() : null;
        },

        async getState() {
            const response = await fetch('/get_state', {
                signal: AbortSignal.timeout(5000),
            });
            if (!response.ok) {
                throw new Error(`State request failed (${response.status})`);
            }
            return response.json();
        },
    };

    function setConnectionStatus(connected) {
        if (!dom.statusPill || !dom.statusText) return;
        dom.statusPill.classList.toggle('is-disconnected', !connected);
        dom.statusText.textContent = connected ? 'Connected' : 'Disconnected';
    }

    function renderMode(mode) {
        state.mode = mode;
        const isEraser = mode === 'eraser';
        const icon = dom.modeBadge?.querySelector('i');
        if (icon) {
            icon.className = isEraser ? 'fas fa-eraser' : 'fas fa-pen';
        }
        if (dom.modeText) {
            dom.modeText.textContent = isEraser ? 'Eraser mode' : 'Pen mode';
        }
        if (dom.eraserControl) {
            dom.eraserControl.hidden = !isEraser;
        }
        dom.toolButtons.forEach((btn) => {
            const active = btn.dataset.mode === mode;
            btn.classList.toggle('active', active);
            btn.setAttribute('aria-pressed', String(active));
        });
    }

    function renderColor(color) {
        state.color = color;
        document.documentElement.style.setProperty(
            '--ink-glow',
            INK_GLOWS[color] || INK_GLOWS.blue
        );
        if (dom.activeColorLabel) {
            dom.activeColorLabel.textContent = color.charAt(0).toUpperCase() + color.slice(1);
        }
        dom.colorButtons.forEach((btn) => {
            const active = btn.dataset.color === color;
            btn.classList.toggle('active', active);
            btn.setAttribute('aria-pressed', String(active));
        });
    }

    async function syncState() {
        try {
            const serverState = await api.getState();
            state.canUndo = Boolean(serverState.can_undo);
            state.canRedo = Boolean(serverState.can_redo);
            if (dom.undoBtn) dom.undoBtn.disabled = !state.canUndo;
            if (dom.redoBtn) dom.redoBtn.disabled = !state.canRedo;
            setConnectionStatus(true);
        } catch {
            setConnectionStatus(false);
        }
    }

    // Tool selection
    dom.toolButtons.forEach((button) => {
        button.addEventListener('click', async () => {
            const mode = button.dataset.mode;
            if (!mode) return;
            try {
                const data = await api.postForm('/change_mode', { mode }, true);
                if (data?.success) {
                    renderMode(mode);
                    showToast(mode === 'eraser' ? 'Eraser active' : 'Pen active');
                }
            } catch {
                showToast('Could not switch tool', true);
            }
        });
    });

    // Color selection
    dom.colorButtons.forEach((button) => {
        button.addEventListener('click', async () => {
            const color = button.dataset.color;
            if (!color) return;
            try {
                await api.postForm('/change_color', { color });
                renderColor(color);
                renderMode('pen');
                showToast(`Ink: ${color}`);
            } catch {
                showToast('Could not change ink color', true);
            }
        });
    });

    // Brush & Eraser sliders (debounced slightly for smooth dragging)
    let brushTimer = null;
    dom.brushSlider?.addEventListener('input', () => {
        const size = dom.brushSlider.value;
        if (dom.brushSize) dom.brushSize.textContent = size;
        window.clearTimeout(brushTimer);
        brushTimer = window.setTimeout(async () => {
            try {
                await api.postForm('/change_brush', { size });
            } catch {
                showToast('Could not update brush size', true);
            }
        }, 60);
    });

    let eraserTimer = null;
    dom.eraserSlider?.addEventListener('input', () => {
        const size = dom.eraserSlider.value;
        if (dom.eraserSize) dom.eraserSize.textContent = size;
        window.clearTimeout(eraserTimer);
        eraserTimer = window.setTimeout(async () => {
            try {
                await api.postForm('/set_eraser_size', { size });
            } catch {
                showToast('Could not update eraser size', true);
            }
        }, 60);
    });

    // Undo / Redo
    dom.undoBtn?.addEventListener('click', async () => {
        try {
            const data = await api.postForm('/undo', {}, true);
            showToast(data?.success ? 'Undid last stroke' : 'Nothing to undo');
            await syncState();
        } catch {
            showToast('Undo failed', true);
        }
    });

    dom.redoBtn?.addEventListener('click', async () => {
        try {
            const data = await api.postForm('/redo', {}, true);
            showToast(data?.success ? 'Redid stroke' : 'Nothing to redo');
            await syncState();
        } catch {
            showToast('Redo failed', true);
        }
    });

    // Two-step Clear confirmation
    function resetClearButton() {
        isConfirmingClear = false;
        dom.clearBtn?.classList.remove('is-confirming');
        if (dom.clearLabel) dom.clearLabel.textContent = 'Clear';
    }

    dom.clearBtn?.addEventListener('click', async () => {
        if (!isConfirmingClear) {
            isConfirmingClear = true;
            dom.clearBtn.classList.add('is-confirming');
            if (dom.clearLabel) dom.clearLabel.textContent = 'Confirm?';
            window.clearTimeout(clearConfirmTimer);
            clearConfirmTimer = window.setTimeout(resetClearButton, 3000);
            return;
        }

        window.clearTimeout(clearConfirmTimer);
        resetClearButton();
        try {
            await api.postForm('/clear');
            showToast('Canvas cleared');
            await syncState();
        } catch {
            showToast('Could not clear canvas', true);
        }
    });

    dom.saveBtn?.addEventListener('click', () => {
        showToast('Downloading drawing.png…');
    });

    // Collapsible Quick Guide
    dom.guideToggle?.addEventListener('click', () => {
        const expanded = dom.guideToggle.getAttribute('aria-expanded') === 'true';
        dom.guideToggle.setAttribute('aria-expanded', String(!expanded));
        if (dom.guideContent) {
            dom.guideContent.hidden = expanded;
        }
    });

    // Shortcuts Modal
    function openShortcuts() {
        if (!dom.shortcutsModal) return;
        dom.shortcutsModal.hidden = false;
        dom.closeShortcuts?.focus();
    }

    function closeShortcuts() {
        if (!dom.shortcutsModal) return;
        dom.shortcutsModal.hidden = true;
        dom.shortcutsBtn?.focus();
    }

    dom.shortcutsBtn?.addEventListener('click', openShortcuts);
    dom.closeShortcuts?.addEventListener('click', closeShortcuts);
    dom.shortcutsModal?.addEventListener('click', (event) => {
        if (event.target === dom.shortcutsModal) closeShortcuts();
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && dom.shortcutsModal && !dom.shortcutsModal.hidden) {
            closeShortcuts();
            return;
        }

        const tag = event.target?.tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA') return;

        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
            event.preventDefault();
            dom.undoBtn?.click();
            return;
        }

        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'y') {
            event.preventDefault();
            dom.redoBtn?.click();
            return;
        }

        if (event.ctrlKey || event.metaKey || event.altKey) return;

        const key = event.key.toLowerCase();
        if (key === 'e') {
            event.preventDefault();
            document.querySelector('[data-mode="eraser"]')?.click();
        } else if (key === 'p') {
            event.preventDefault();
            document.querySelector('[data-mode="pen"]')?.click();
        } else if (key === 'c') {
            event.preventDefault();
            dom.clearBtn?.click();
        } else if (event.key === '?') {
            event.preventDefault();
            openShortcuts();
        }
    });

    // Video feed connectivity & retry
    dom.video?.addEventListener('error', () => {
        setConnectionStatus(false);
        if (dom.cameraFallback) dom.cameraFallback.hidden = false;
    });

    dom.video?.addEventListener('load', () => {
        setConnectionStatus(true);
        if (dom.cameraFallback) dom.cameraFallback.hidden = true;
    });

    dom.retryCameraBtn?.addEventListener('click', () => {
        if (!dom.video) return;
        if (dom.cameraFallback) dom.cameraFallback.hidden = true;
        dom.video.src = `/video_feed?t=${Date.now()}`;
        showToast('Reconnecting camera…');
    });

    // Offline / online detection
    window.addEventListener('offline', () => {
        setConnectionStatus(false);
        showToast('Offline — waiting for connection', true);
    });

    window.addEventListener('online', () => {
        showToast('Back online — syncing');
        void syncState();
    });

    // Dev fallback switch (?fx=off) and tab visibility pause
    const fxOff = new URLSearchParams(window.location.search).get('fx') === 'off';
    if (fxOff) {
        document.documentElement.dataset.fx = 'off';
    }

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            document.documentElement.dataset.tabHidden = 'true';
        } else {
            delete document.documentElement.dataset.tabHidden;
            void syncState();
        }
    });

    // Pointer-reactive studio spotlight (fine pointers + motion enabled only)
    const canSpotlight =
        !fxOff &&
        window.matchMedia('(hover: hover) and (pointer: fine)').matches &&
        !window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (canSpotlight && dom.stage) {
        let rafId = 0;
        let nextX = '50%';
        let nextY = '50%';

        dom.stage.addEventListener('pointermove', (event) => {
            const rect = dom.stage.getBoundingClientRect();
            nextX = `${Math.round(event.clientX - rect.left)}px`;
            nextY = `${Math.round(event.clientY - rect.top)}px`;
            if (!rafId) {
                rafId = window.requestAnimationFrame(() => {
                    dom.stage.style.setProperty('--mx', nextX);
                    dom.stage.style.setProperty('--my', nextY);
                    rafId = 0;
                });
            }
        });
    }

    // Initial state & periodic sync
    void syncState();
    window.setInterval(() => {
        if (!document.hidden) void syncState();
    }, 2000);
});
