# 🎨 Air Canvas v2.0 - Enhanced

An advanced air drawing application that lets you draw using hand gestures detected through your webcam. Now with improved accuracy, smoother performance, and enhanced UI/UX!

## ✨ New Features (v2.0)

### 🎯 Enhanced Accuracy & Performance
- **Higher Resolution**: Upgraded to 1280x720 @ 60fps for smoother tracking
- **Improved Hand Detection**: Enhanced MediaPipe configuration with higher confidence thresholds (0.8/0.7)
- **Coordinate Smoothing**: Implemented moving average filter to reduce jitter and create smoother lines
- **Anti-aliasing**: Lines are now drawn with anti-aliasing for professional quality
- **Better Visual Feedback**: Real-time hand landmarks and gesture indicators

### 🖌️ Drawing Enhancements
- **10 Colors**: Black, Blue, Green, Red, Yellow, Purple, Orange, Pink, Cyan, White
- **Eraser Mode**: Dedicated eraser tool with adjustable size (10-100px)
- **Brush Size Control**: Fine-grained control (1-30px) with visual preview
- **White Canvas Background**: Professional white background instead of transparent
- **Smart Blending**: Better canvas overlay with mask-based blending

### 🔄 Undo/Redo System
- **Full History**: Up to 20 levels of undo/redo
- **Automatic Snapshots**: Canvas state saved after each drawing stroke
- **Keyboard Shortcuts**: Ctrl+Z (undo) and Ctrl+Y (redo)

### 🎨 Modern UI/UX
- **Redesigned Interface**: Clean, modern glassmorphism design
- **Organized Sidebar**: Tools, colors, settings, and instructions in collapsible panels
- **Visual Feedback**: Mode badges, status indicators, and smooth animations
- **Responsive Design**: Works on various screen sizes
- **Dark Theme**: Professional dark theme with accent colors

### ⌨️ Keyboard Shortcuts
- `Ctrl + Z` - Undo last action
- `Ctrl + Y` - Redo
- `E` - Switch to Eraser mode
- `P` - Switch to Pen mode
- `C` - Clear canvas (with confirmation)

### 🎯 Gesture Recognition Improvements
- **Pinch Detection**: More accurate pinch threshold with cooldown mechanism
- **Visual Cursor**: Color-coded cursor at index finger position
- **Distance Indicator**: Line showing thumb-index distance
- **Gesture Status**: Real-time status display (Ready/Drawing)

## 🚀 Getting Started

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd Air-Canva

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

### Usage

1. **Start the Server**: Run `python app.py`
2. **Open Browser**: Navigate to `http://localhost:5000`
3. **Position Hand**: Show your hand to the camera
4. **Pinch to Draw**: Bring thumb and index finger together
5. **Move to Create**: Draw by moving your pinched fingers

## 📊 Current Capabilities

| Feature | Status | Description |
|---------|--------|-------------|
| Hand Tracking | ✅ Enhanced | MediaPipe with improved confidence |
| Color Selection | ✅ 10 Colors | Expanded color palette |
| Brush Control | ✅ Advanced | 1-30px with real-time preview |
| Eraser | ✅ NEW | Dedicated eraser mode |
| Undo/Redo | ✅ NEW | 20-level history |
| Save Image | ✅ Working | PNG export |
| Clear Canvas | ✅ Enhanced | With confirmation dialog |
| Keyboard Shortcuts | ✅ NEW | Multiple shortcuts |
| Responsive UI | ✅ Enhanced | Modern, clean design |
| Gesture Smoothing | ✅ NEW | Reduced jitter |

## 🎯 Suggested Future Enhancements

### High Priority Features

#### 1. **Shape Drawing Tools** 🔴 HIGH IMPACT
Draw geometric shapes with gestures:
- Rectangle, Circle, Triangle, Arrow, Line tools
- Two-finger gesture to activate shape mode
- Click start and end points to define shape
- Hold gesture for perfect/constrained shapes (square, circle)

**Implementation Guide:**
```python
# Add to finger_canvas.py
self.shape_mode = 'none'  # rectangle, circle, line, etc.
self.shape_start_point = None

# In process_frame, detect shape start/end points
# Draw preview shape while dragging
# Finalize shape on release
```

#### 2. **Text Tool** 🔴 HIGH IMPACT
Add text labels to drawings:
- Gesture-based text mode activation (show 3 fingers)
- Click to position text
- Virtual keyboard or voice input
- Font size, style, and color options

**Implementation:**
- Use OpenCV `cv2.putText()` for rendering
- Create popup keyboard UI
- Store text as overlay layer

#### 3. **Fill Tool (Bucket Fill)** 🟡 MEDIUM IMPACT
Fill enclosed areas with color:
- Magic wand style flood fill
- Pattern and gradient fills
- Tolerance adjustment

**Implementation:**
```python
def flood_fill(self, x, y, fill_color):
    # Use cv2.floodFill()
    mask = np.zeros((h+2, w+2), np.uint8)
    cv2.floodFill(self.canvas, mask, (x,y), fill_color)
```

#### 4. **Layer System** 🔴 HIGH IMPACT
Work with multiple layers:
- Background, drawing, and overlay layers
- Layer visibility toggle
- Opacity control per layer
- Merge/flatten layers
- Import reference images as background

**Benefits:**
- Non-destructive editing
- Better workflow for complex drawings
- Ability to add reference images

#### 5. **Shape Recognition** 🟡 MEDIUM IMPACT
Auto-correct hand-drawn shapes:
- Detect circles, squares, triangles
- Convert rough sketches to perfect shapes
- "Shape snap" mode

**Implementation:**
- Use contour detection
- Fit geometric shapes to drawn paths
- Replace with perfect versions

### Medium Priority Features

#### 6. **Advanced Gestures** 🟢 LOW EFFORT
- **Two-finger pinch**: Zoom in/out on canvas
- **Two-finger drag**: Pan across canvas
- **Fist**: Toggle drawing on/off
- **Peace sign**: Take screenshot
- **Open palm**: Pause/freeze canvas
- **Thumbs up**: Confirm action

#### 7. **Export Options** 🟡 MEDIUM
- PDF export with multiple pages
- SVG vector export for scalability
- Animated GIF creation
- Video recording of drawing process
- Cloud storage integration (Google Drive, Dropbox)

#### 8. **Drawing Aids** 🟢 LOW EFFORT
- Grid overlay (customizable spacing)
- Ruler and measuring tools
- Symmetry mode (mirror drawing)
- Snap to grid
- Guides and rulers

#### 9. **Brush Varieties** 🟡 MEDIUM
- Spray paint/airbrush effect
- Calligraphy brush
- Texture brushes (chalk, charcoal, watercolor)
- Custom brush creation
- Pressure sensitivity (if using tablet/stylus)

#### 10. **Animation Mode** 🔴 HIGH EFFORT
- Frame-by-frame animation
- Onion skinning (see previous/next frames)
- Timeline control
- Export as GIF or MP4
- Playback controls (play, pause, loop)

### Advanced Features

#### 11. **Multi-User Collaboration** 🔴 COMPLEX
- Real-time collaborative drawing
- WebSocket-based synchronization
- User cursors and colors
- Chat integration
- Permission controls (view-only, edit)

**Tech Stack:**
- Flask-SocketIO for real-time communication
- Redis for state management
- Room-based sessions

#### 12. **AI Integration** 🔴 COMPLEX
- **Auto-shape correction**: AI improves drawn shapes
- **Sketch-to-image**: Convert sketches to realistic images
- **Smart fill**: AI suggests fill colors
- **Object recognition**: Identify and label drawn objects
- **Style transfer**: Apply artistic styles to drawings

**Technologies:**
- TensorFlow/PyTorch
- Pre-trained models (StyleGAN, Pix2Pix)
- Custom training on drawing datasets

#### 13. **Templates & Backgrounds** 🟢 EASY
- Pre-made templates (calendars, graphs, diagrams)
- Custom background upload
- Photo tracing mode
- Template library
- Save custom templates

#### 14. **Accessibility Features** 🟡 IMPORTANT
- Voice commands for tool selection
- One-handed mode optimization
- Colorblind-friendly palettes
- Screen reader support
- High contrast mode
- Adjustable gesture sensitivity

#### 15. **Performance Optimizations** 🟡 TECHNICAL
- **WebSocket streaming**: Replace HTTP polling
- **Video codec optimization**: Use H.264 encoding
- **GPU acceleration**: CUDA for OpenCV operations
- **Progressive Web App**: Offline capability
- **Mobile app**: React Native or Flutter version
- **Caching**: Canvas state caching

## 🔧 Technical Improvements Made

### Backend (finger_canvas.py)
```python
# Key improvements:
- Camera: 640x480 → 1280x720 @ 60fps
- MediaPipe confidence: 0.7/0.5 → 0.8/0.7
- Added smoothing buffer (deque)
- Undo/redo with 20-level history
- Eraser mode implementation
- White canvas background
- Smart mask-based blending
- UI overlays (status, brush preview)
```

### Frontend
```
HTML/CSS/JS Complete Redesign:
- Glassmorphism UI design
- Sidebar with collapsible panels
- 10-color palette grid
- Tool mode selection UI
- Keyboard shortcut system
- Smooth animations
- Responsive layout
- Better error handling
```

### API Enhancements
```python
New endpoints:
- POST /undo - Undo last action
- POST /redo - Redo action
- POST /change_mode - Switch pen/eraser
- POST /set_eraser_size - Adjust eraser
- GET /get_state - Canvas state info
```

## 💡 Implementation Priorities

### Quick Wins (1-2 days each)
1. ✅ Undo/Redo - **COMPLETED**
2. ✅ Eraser Mode - **COMPLETED**
3. Shape drawing (basic)
4. Grid overlay
5. More gestures (zoom, pan)

### Medium Projects (3-5 days each)
6. Layer system
7. Fill tool
8. Text tool
9. Templates
10. Export options

### Major Projects (1-2 weeks each)
11. Animation mode
12. Collaboration
13. AI features
14. Mobile app
15. Shape recognition

## 🎓 Learning Resources

### For Shape Drawing:
- OpenCV Drawing Functions: `cv2.rectangle()`, `cv2.circle()`, `cv2.ellipse()`
- Drag & drop UI patterns

### For AI Features:
- TensorFlow Object Detection
- GANs for sketch-to-image
- MediaPipe Holistic for body tracking

### For Collaboration:
- Flask-SocketIO documentation
- WebRTC for peer-to-peer
- Redis for state management

## 🤝 Development Workflow

When adding new features:

1. **Backend** (`finger_canvas.py`):
   - Add processing logic
   - Implement gesture detection
   - Handle state management

2. **API** (`app.py`):
   - Create endpoint
   - Add request validation
   - Return JSON responses

3. **Frontend** (`templates/index.html`):
   - Add UI controls
   - Wire up event listeners

4. **Styling** (`static/css/style.css`):
   - Match existing design
   - Add hover effects
   - Ensure responsiveness

5. **JavaScript** (`static/js/script.js`):
   - Handle user interactions
   - Make API calls
   - Update UI state

## 📜 License

Open source - Feel free to use, modify, and distribute.

## 🙏 Credits

- **MediaPipe** - Hand tracking
- **OpenCV** - Computer vision
- **Flask** - Web framework
- **Font Awesome** - Icons
- **Animate.css** - Animations

---

**Version**: 2.0  
**Last Updated**: January 2026  
**Status**: Production Ready ✅  
**Maintainer**: Air Canvas Team

**Happy Drawing! 🎨✨**
