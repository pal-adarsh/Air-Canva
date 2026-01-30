import cv2
import numpy as np
import mediapipe as mp
import time
from collections import deque

class FingerCanvas:
    def __init__(self):
        # Initialize camera with proper error handling
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Cannot open camera")
            
        # Set camera properties for better quality
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 60)
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)
        
        # Initialize canvas
        self.canvas = None
        self.prev_x, self.prev_y = 0, 0
        self.drawing = False
        
        # MediaPipe Hands configuration - Enhanced for better accuracy
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.7,
            model_complexity=1
        )
        self.mp_drawing = mp.solutions.drawing_utils
        
        # Drawing settings
        self.colors = {
            'black': (0, 0, 0),
            'blue': (255, 0, 0),
            'green': (0, 255, 0),
            'red': (0, 0, 255),
            'yellow': (0, 255, 255),
            'purple': (128, 0, 128),
            'orange': (0, 165, 255),
            'pink': (203, 192, 255),
            'cyan': (255, 255, 0),
            'white': (255, 255, 255)
        }
        self.current_color = 'blue'
        self.brush_size = 5
        
        # Drawing modes
        self.drawing_mode = 'pen'  # pen, eraser, shapes
        self.eraser_size = 30
        
        # Smoothing for better drawing accuracy
        self.smoothing_window = 5
        self.point_buffer = deque(maxlen=self.smoothing_window)
        
        # History for undo/redo
        self.canvas_history = []
        self.history_index = -1
        self.max_history = 20
        
        # Gesture detection
        self.pinch_threshold = 40
        self.pinch_cooldown = 0
        self.last_pinch_state = False
        
        # Performance optimization
        self.frame_counter = 0
        self.skip_frames = 1  # Process every frame for smoother experience

    def init_canvas(self, frame):
        if self.canvas is None:
            self.canvas = np.ones_like(frame) * 255  # White background
            self.save_to_history()

    def smooth_points(self, x, y):
        """Apply smoothing to reduce jitter in drawing"""
        self.point_buffer.append((x, y))
        if len(self.point_buffer) < 2:
            return x, y
        
        # Average the points in buffer
        avg_x = int(sum(p[0] for p in self.point_buffer) / len(self.point_buffer))
        avg_y = int(sum(p[1] for p in self.point_buffer) / len(self.point_buffer))
        return avg_x, avg_y

    def detect_finger(self, frame):
        # Mirror the frame
        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process with MediaPipe
        results = self.hands.process(rgb_frame)
        x, y = None, None
        gesture_status = ""
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand landmarks for better visual feedback
                self.mp_drawing.draw_landmarks(
                    frame, 
                    hand_landmarks, 
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                    self.mp_drawing.DrawingSpec(color=(255, 0, 255), thickness=2)
                )
                
                # Get landmarks
                landmarks = hand_landmarks.landmark
                index_tip = landmarks[8]
                thumb_tip = landmarks[4]
                middle_tip = landmarks[12]
                
                h, w = frame.shape[:2]
                index_x = int(index_tip.x * w)
                index_y = int(index_tip.y * h)
                thumb_x = int(thumb_tip.x * w)
                thumb_y = int(thumb_tip.y * h)
                middle_x = int(middle_tip.x * w)
                middle_y = int(middle_tip.y * h)
                
                # Check pinch gesture (thumb + index)
                distance = np.sqrt((index_x - thumb_x)**2 + (index_y - thumb_y)**2)
                
                # Pinch cooldown to prevent rapid toggling
                if self.pinch_cooldown > 0:
                    self.pinch_cooldown -= 1
                
                if distance < self.pinch_threshold:
                    if not self.last_pinch_state and self.pinch_cooldown == 0:
                        self.drawing = True
                        self.last_pinch_state = True
                        self.pinch_cooldown = 5
                        gesture_status = "Drawing"
                    x, y = index_x, index_y
                else:
                    if self.last_pinch_state:
                        self.save_to_history()
                        self.point_buffer.clear()
                    self.drawing = False
                    self.last_pinch_state = False
                    gesture_status = "Ready"
                
                # Visual feedback - show cursor at index finger
                cursor_color = self.colors[self.current_color] if self.drawing_mode == 'pen' else (128, 128, 128)
                cv2.circle(frame, (index_x, index_y), 10, cursor_color, -1)
                cv2.circle(frame, (index_x, index_y), 12, (255, 255, 255), 2)
                
                # Show distance indicator
                cv2.line(frame, (thumb_x, thumb_y), (index_x, index_y), (0, 255, 255), 2)
                
                if x is not None and y is not None:
                    return x, y, frame, gesture_status
        
        return x, y, frame, gesture_status

    def process_frame(self):
        # Read frame from camera
        ret, frame = self.cap.read()
        if not ret:
            print("Failed to grab frame")
            return None, None
        
        self.init_canvas(frame)
        x, y, frame, gesture_status = self.detect_finger(frame)
        
        # Apply smoothing to coordinates
        if x is not None and y is not None:
            x, y = self.smooth_points(x, y)
        
        # Draw on canvas if pinching
        if x is not None and y is not None:
            if self.prev_x == 0 and self.prev_y == 0:
                self.prev_x, self.prev_y = x, y
            
            if self.drawing:
                if self.drawing_mode == 'pen':
                    # Smooth line drawing with anti-aliasing
                    cv2.line(self.canvas, (self.prev_x, self.prev_y), (x, y), 
                             self.colors[self.current_color], self.brush_size, 
                             lineType=cv2.LINE_AA)
                elif self.drawing_mode == 'eraser':
                    # Eraser mode - draw white
                    cv2.circle(self.canvas, (x, y), self.eraser_size, (255, 255, 255), -1)
            
            self.prev_x, self.prev_y = x, y
        else:
            self.prev_x, self.prev_y = 0, 0
        
        # Combine canvas and camera feed with better blending
        # Create mask for non-white areas
        gray_canvas = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(gray_canvas, 250, 255, cv2.THRESH_BINARY_INV)
        
        # Apply canvas on top of frame
        output = frame.copy()
        output = cv2.bitwise_and(output, output, mask=cv2.bitwise_not(mask))
        canvas_colored = cv2.bitwise_and(self.canvas, self.canvas, mask=mask)
        output = cv2.add(output, canvas_colored)
        
        # Add UI overlays
        self._add_ui_overlay(output, gesture_status)
        
        # Encode frames
        _, jpeg = cv2.imencode('.jpg', output, [cv2.IMWRITE_JPEG_QUALITY, 90])
        _, canvas_jpeg = cv2.imencode('.png', self.canvas)
        return jpeg.tobytes(), canvas_jpeg.tobytes()

    def _add_ui_overlay(self, frame, gesture_status):
        """Add UI information overlay on frame"""
        h, w = frame.shape[:2]
        
        # Status bar background
        cv2.rectangle(frame, (10, 10), (350, 100), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (350, 100), (255, 255, 255), 2)
        
        # Mode and status
        cv2.putText(frame, f"Mode: {self.drawing_mode.upper()}", (20, 35), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Status: {gesture_status}", (20, 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, f"Color: {self.current_color.upper()}", (20, 85), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.colors[self.current_color], 2)
        
        # Brush preview
        if self.drawing_mode == 'pen':
            cv2.circle(frame, (w - 50, 50), self.brush_size, 
                      self.colors[self.current_color], -1)
            cv2.circle(frame, (w - 50, 50), self.brush_size + 2, (255, 255, 255), 2)
        else:
            cv2.circle(frame, (w - 50, 50), self.eraser_size, (200, 200, 200), -1)
            cv2.circle(frame, (w - 50, 50), self.eraser_size + 2, (255, 255, 255), 2)

    def save_to_history(self):
        """Save current canvas state to history for undo/redo"""
        if self.canvas is not None:
            # Remove any redo states if we're not at the end
            self.canvas_history = self.canvas_history[:self.history_index + 1]
            
            # Add current state
            self.canvas_history.append(self.canvas.copy())
            
            # Limit history size
            if len(self.canvas_history) > self.max_history:
                self.canvas_history.pop(0)
            else:
                self.history_index += 1
            
            # Update index
            self.history_index = len(self.canvas_history) - 1

    def undo(self):
        """Undo last drawing action"""
        if self.history_index > 0:
            self.history_index -= 1
            self.canvas = self.canvas_history[self.history_index].copy()
            return True
        return False

    def redo(self):
        """Redo previously undone action"""
        if self.history_index < len(self.canvas_history) - 1:
            self.history_index += 1
            self.canvas = self.canvas_history[self.history_index].copy()
            return True
        return False

    def clear_canvas(self):
        if self.cap.isOpened() and self.canvas is not None:
            self.canvas = np.ones_like(self.canvas) * 255  # Reset to white
            self.save_to_history()
        self.prev_x, self.prev_y = 0, 0
        self.point_buffer.clear()

    def change_color(self, color):
        if color in self.colors:
            self.current_color = color
            self.drawing_mode = 'pen'

    def change_brush_size(self, size):
        self.brush_size = max(1, min(int(size), 50))  # Clamp between 1 and 50

    def change_mode(self, mode):
        """Change drawing mode: pen, eraser"""
        if mode in ['pen', 'eraser']:
            self.drawing_mode = mode
            return True
        return False

    def set_eraser_size(self, size):
        """Set eraser size"""
        self.eraser_size = max(10, min(int(size), 100))

    def get_state(self):
        """Get current canvas state"""
        return {
            'mode': self.drawing_mode,
            'color': self.current_color,
            'brush_size': self.brush_size,
            'eraser_size': self.eraser_size,
            'can_undo': self.history_index > 0,
            'can_redo': self.history_index < len(self.canvas_history) - 1
        }

    def release(self):
        if self.cap.isOpened():
            self.cap.release()
        if hasattr(self, 'hands'):
            self.hands.close()

# Test the camera
if __name__ == "__main__":
    canvas = FingerCanvas()
    try:
        while True:
            frame_data, _ = canvas.process_frame()
            if frame_data:
                frame = cv2.imdecode(np.frombuffer(frame_data, np.uint8), cv2.IMREAD_COLOR)
                cv2.imshow('Test Camera', frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
    finally:
        canvas.release()
        cv2.destroyAllWindows()