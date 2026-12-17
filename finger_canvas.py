import cv2
import numpy as np
import mediapipe as mp
import math
import time
import threading


class OneEuroFilter:
    """Velocity-adaptive low-pass filter for low-jitter, low-lag fingertip tracking."""

    def __init__(self, min_cutoff=1.2, beta=0.025, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_prev = None
        self.dx_prev = 0.0
        self.t_prev = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def reset(self):
        self.x_prev = None
        self.dx_prev = 0.0
        self.t_prev = None

    def __call__(self, x, t):
        if self.t_prev is None or self.x_prev is None:
            self.x_prev = float(x)
            self.dx_prev = 0.0
            self.t_prev = t
            return float(x)

        dt = max(1e-4, t - self.t_prev)
        self.t_prev = t

        dx = (x - self.x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self.dx_prev
        self.dx_prev = dx_hat

        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self.x_prev
        self.x_prev = x_hat
        return x_hat


class FingerCanvas:
    def __init__(self):
        # Initialize camera (default MSMF backend on Windows; fallback to DSHOW)
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            raise RuntimeError("Cannot open camera")

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 60)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self._lock = threading.Lock()

        # Initialize canvas
        self.canvas = None
        self.drawing = False
        self.stroke_points = []
        self.max_jump_px = 180.0
        self.prev_raw_index = None
        self.prev_raw_thumb = None

        # MediaPipe Hands tuned for accurate index vs middle separation
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.8,
            model_complexity=1,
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
            'white': (255, 255, 255),
        }
        self.current_color = 'blue'
        self.brush_size = 5
        self.drawing_mode = 'pen'
        self.eraser_size = 30

        # One-Euro filters for X and Y + micro-jitter deadband
        self.filter_x = OneEuroFilter(min_cutoff=1.4, beta=0.03)
        self.filter_y = OneEuroFilter(min_cutoff=1.4, beta=0.03)
        self.deadband_px = 1.2

        # History for undo/redo
        self.canvas_history = []
        self.history_index = -1
        self.max_history = 20

        # Scale-invariant pinch detection with hysteresis
        self.last_pinch_state = False
        self.pinch_engage_ratio = 0.36
        self.pinch_release_ratio = 0.48

        # FPS tracking
        self._last_frame_time = time.perf_counter()
        self.fps = 0.0

    def init_canvas(self, frame):
        if self.canvas is None:
            self.canvas = np.full_like(frame, 255)
            self.save_to_history()

    def smooth_points(self, raw_x, raw_y, timestamp):
        """Filter raw coordinates with One-Euro filter and micro-tremor deadband."""
        sx = self.filter_x(raw_x, timestamp)
        sy = self.filter_y(raw_y, timestamp)
        ix, iy = int(round(sx)), int(round(sy))

        if self.stroke_points:
            last_x, last_y = self.stroke_points[-1]
            if math.hypot(ix - last_x, iy - last_y) < self.deadband_px:
                return last_x, last_y

        return ix, iy

    def _reset_stroke(self):
        self.filter_x.reset()
        self.filter_y.reset()
        self.stroke_points.clear()
        self.prev_raw_index = None
        self.prev_raw_thumb = None

    def _draw_bezier_segment(self, color, thickness):
        """Draw a smooth quadratic Bezier curve across the last 3 stroke points."""
        n = len(self.stroke_points)
        if n < 2:
            return
        if n == 2:
            cv2.line(
                self.canvas,
                self.stroke_points[0],
                self.stroke_points[1],
                color,
                thickness,
                lineType=cv2.LINE_AA,
            )
            return

        p0, p1, p2 = self.stroke_points[-3], self.stroke_points[-2], self.stroke_points[-1]
        m0 = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        m1 = ((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5)

        steps = max(4, min(12, int(math.hypot(m1[0] - m0[0], m1[1] - m0[1]) / 3)))
        pts = []
        for i in range(steps + 1):
            t = i / steps
            inv = 1.0 - t
            bx = inv * inv * m0[0] + 2.0 * inv * t * p1[0] + t * t * m1[0]
            by = inv * inv * m0[1] + 2.0 * inv * t * p1[1] + t * t * m1[1]
            pts.append([int(round(bx)), int(round(by))])

        curve = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(self.canvas, [curve], False, color, thickness, lineType=cv2.LINE_AA)

    def detect_finger(self, frame):
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        # Run MediaPipe on downscaled 640x360 frame for 2-3x higher FPS
        detect_w = 640
        detect_h = max(1, int(h * (detect_w / w)))
        small_rgb = cv2.cvtColor(
            cv2.resize(frame, (detect_w, detect_h), interpolation=cv2.INTER_LINEAR),
            cv2.COLOR_BGR2RGB,
        )
        small_rgb.flags.writeable = False
        results = self.hands.process(small_rgb)

        x, y = None, None
        gesture_status = "Show hand"

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            self.mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_drawing.DrawingSpec(color=(56, 189, 248), thickness=2, circle_radius=2),
                self.mp_drawing.DrawingSpec(color=(148, 163, 184), thickness=1),
            )

            landmarks = hand_landmarks.landmark
            index_tip = landmarks[8]
            thumb_tip = landmarks[4]
            wrist = landmarks[0]
            middle_mcp = landmarks[9]

            index_x = int(index_tip.x * w)
            index_y = int(index_tip.y * h)
            thumb_x = int(thumb_tip.x * w)
            thumb_y = int(thumb_tip.y * h)

            # Scale-invariant pinch ratio normalized by palm size
            palm_size = max(
                20.0,
                float(math.hypot((middle_mcp.x - wrist.x) * w, (middle_mcp.y - wrist.y) * h)),
            )

            # Guard against MediaPipe swapping index_tip onto middle_tip while thumb stays put
            if (
                self.last_pinch_state
                and self.prev_raw_index is not None
                and self.prev_raw_thumb is not None
            ):
                index_jump = math.hypot(index_x - self.prev_raw_index[0], index_y - self.prev_raw_index[1])
                thumb_move = math.hypot(thumb_x - self.prev_raw_thumb[0], thumb_y - self.prev_raw_thumb[1])
                if index_jump > 0.45 * palm_size and thumb_move < 0.2 * palm_size:
                    index_x, index_y = self.prev_raw_index

            self.prev_raw_index = (index_x, index_y)
            self.prev_raw_thumb = (thumb_x, thumb_y)

            pinch_dist = float(math.hypot(index_x - thumb_x, index_y - thumb_y))
            pinch_ratio = pinch_dist / palm_size

            # Hysteresis prevents accidental stroke breaks
            if self.last_pinch_state:
                is_pinching = pinch_ratio < self.pinch_release_ratio
            else:
                is_pinching = pinch_ratio < self.pinch_engage_ratio

            if is_pinching:
                if not self.last_pinch_state:
                    self._reset_stroke()
                    self.prev_raw_index = (index_x, index_y)
                    self.prev_raw_thumb = (thumb_x, thumb_y)
                self.drawing = True
                self.last_pinch_state = True
                gesture_status = "Drawing"
                # Anchor slightly toward thumb-index contact to resist occlusion drift
                x = int(round(0.7 * index_x + 0.3 * thumb_x))
                y = int(round(0.7 * index_y + 0.3 * thumb_y))
            else:
                if self.last_pinch_state:
                    self.save_to_history()
                    self._reset_stroke()
                self.drawing = False
                self.last_pinch_state = False
                gesture_status = "Ready"

            # Exact footprint cursor + pinch proximity feedback
            if self.drawing_mode == 'pen':
                cursor_radius = max(4, self.brush_size // 2)
                cursor_color = self.colors[self.current_color]
            else:
                cursor_radius = self.eraser_size
                cursor_color = (220, 220, 220)

            if self.drawing:
                ring_color = (56, 189, 248)
            elif pinch_ratio < 0.55:
                ring_color = (0, 215, 255)  # Close to engaging
            else:
                ring_color = (255, 255, 255)

            if self.drawing_mode == 'pen':
                cv2.circle(frame, (index_x, index_y), cursor_radius, cursor_color, -1)
            cv2.circle(frame, (index_x, index_y), cursor_radius + 3, ring_color, 2, lineType=cv2.LINE_AA)
            cv2.line(frame, (thumb_x, thumb_y), (index_x, index_y), ring_color, 1, lineType=cv2.LINE_AA)
        else:
            if self.last_pinch_state:
                self.save_to_history()
            self.drawing = False
            self.last_pinch_state = False
            self._reset_stroke()

        return x, y, frame, gesture_status

    def process_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return None

        now = time.perf_counter()
        dt = max(1e-6, now - self._last_frame_time)
        self._last_frame_time = now
        instant_fps = 1.0 / dt
        self.fps = instant_fps if self.fps == 0.0 else (0.85 * self.fps + 0.15 * instant_fps)

        with self._lock:
            self.init_canvas(frame)
            x, y, frame, gesture_status = self.detect_finger(frame)

            if x is not None and y is not None and self.drawing:
                sx, sy = self.smooth_points(x, y, now)

                # Guard against single-frame MediaPipe landmark spikes
                if self.stroke_points:
                    lx, ly = self.stroke_points[-1]
                    if math.hypot(sx - lx, sy - ly) > self.max_jump_px:
                        sx, sy = lx, ly

                if not self.stroke_points or self.stroke_points[-1] != (sx, sy):
                    self.stroke_points.append((sx, sy))
                    if len(self.stroke_points) > 4:
                        self.stroke_points.pop(0)

                    if self.drawing_mode == 'pen':
                        self._draw_bezier_segment(self.colors[self.current_color], self.brush_size)
                    elif self.drawing_mode == 'eraser':
                        self._draw_bezier_segment((255, 255, 255), self.eraser_size * 2)

            # Fast in-place compositing of non-white canvas pixels onto camera frame
            gray_canvas = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray_canvas, 250, 255, cv2.THRESH_BINARY_INV)
            cv2.copyTo(self.canvas, mask, frame)

        self._add_ui_overlay(frame, gesture_status)

        _, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return jpeg.tobytes()

    def get_canvas_png(self):
        """Encode the current canvas as PNG only when requested by /save_image."""
        with self._lock:
            if self.canvas is None:
                return None
            ok, canvas_png = cv2.imencode('.png', self.canvas)
            return canvas_png.tobytes() if ok else None

    def _add_ui_overlay(self, frame, gesture_status):
        h, w = frame.shape[:2]

        cv2.rectangle(frame, (12, 12), (280, 96), (11, 13, 18), -1)
        cv2.rectangle(frame, (12, 12), (280, 96), (70, 82, 102), 1)

        cv2.putText(
            frame,
            f"Mode: {self.drawing_mode.upper()}  |  {int(round(self.fps))} FPS",
            (22, 36),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (241, 245, 249),
            1,
            cv2.LINE_AA,
        )
        status_color = (56, 189, 248) if gesture_status == "Drawing" else (148, 163, 184)
        cv2.putText(
            frame,
            f"Status: {gesture_status}",
            (22, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            status_color,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            f"Ink: {self.current_color.upper()}",
            (22, 84),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            self.colors[self.current_color],
            1,
            cv2.LINE_AA,
        )

        if self.drawing_mode == 'pen':
            cv2.circle(frame, (w - 46, 46), self.brush_size, self.colors[self.current_color], -1)
            cv2.circle(frame, (w - 46, 46), self.brush_size + 2, (255, 255, 255), 1)
        else:
            cv2.circle(frame, (w - 46, 46), min(self.eraser_size, 32), (200, 200, 200), -1)
            cv2.circle(frame, (w - 46, 46), min(self.eraser_size, 32) + 2, (255, 255, 255), 1)

    def save_to_history(self):
        if self.canvas is not None:
            self.canvas_history = self.canvas_history[:self.history_index + 1]
            self.canvas_history.append(self.canvas.copy())
            if len(self.canvas_history) > self.max_history:
                self.canvas_history.pop(0)
            self.history_index = len(self.canvas_history) - 1

    def undo(self):
        with self._lock:
            if self.history_index > 0:
                self.history_index -= 1
                self.canvas = self.canvas_history[self.history_index].copy()
                return True
            return False

    def redo(self):
        with self._lock:
            if self.history_index < len(self.canvas_history) - 1:
                self.history_index += 1
                self.canvas = self.canvas_history[self.history_index].copy()
                return True
            return False

    def clear_canvas(self):
        with self._lock:
            if self.cap.isOpened() and self.canvas is not None:
                self.canvas.fill(255)
                self.save_to_history()
            self._reset_stroke()

    def change_color(self, color):
        with self._lock:
            if color in self.colors:
                self.current_color = color
                self.drawing_mode = 'pen'

    def change_brush_size(self, size):
        with self._lock:
            self.brush_size = max(1, min(int(size), 50))

    def change_mode(self, mode):
        with self._lock:
            if mode in ['pen', 'eraser']:
                self.drawing_mode = mode
                return True
            return False

    def set_eraser_size(self, size):
        with self._lock:
            self.eraser_size = max(10, min(int(size), 100))

    def get_state(self):
        with self._lock:
            return {
                'mode': self.drawing_mode,
                'color': self.current_color,
                'brush_size': self.brush_size,
                'eraser_size': self.eraser_size,
                'fps': round(self.fps, 1),
                'can_undo': self.history_index > 0,
                'can_redo': self.history_index < len(self.canvas_history) - 1,
            }

    def release(self):
        if self.cap.isOpened():
            self.cap.release()
        if hasattr(self, 'hands'):
            self.hands.close()


if __name__ == "__main__":
    canvas = FingerCanvas()
    try:
        while True:
            frame_data = canvas.process_frame()
            if frame_data:
                frame = cv2.imdecode(np.frombuffer(frame_data, np.uint8), cv2.IMREAD_COLOR)
                cv2.imshow('Test Camera', frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
    finally:
        canvas.release()
        cv2.destroyAllWindows()
