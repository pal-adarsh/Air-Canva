from flask import Flask, render_template, Response, request, send_file, jsonify
from finger_canvas import FingerCanvas
import time
import io

app = Flask(__name__)
canvas = FingerCanvas()


def json_error(code, message, status):
    return jsonify({'error': {'code': code, 'message': message}}), status


@app.route('/')
def index():
    return render_template('index.html')


def generate_frames():
    while True:
        frame = canvas.process_frame()
        if frame is None:
            time.sleep(0.05)
            continue
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n'
        )


@app.route('/video_feed')
def video_feed():
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame',
    )


@app.route('/clear', methods=['POST'])
def clear_canvas():
    canvas.clear_canvas()
    return '', 204


@app.route('/save_image')
def save_image():
    canvas_img = canvas.get_canvas_png()
    if not canvas_img:
        return json_error('NO_CANVAS', 'Canvas image is not ready yet. Check camera connection.', 503)
    return send_file(
        io.BytesIO(canvas_img),
        mimetype='image/png',
        as_attachment=True,
        download_name='drawing.png',
    )


@app.route('/change_color', methods=['POST'])
def change_color():
    color = request.form.get('color', '').strip().lower()
    if color not in canvas.colors:
        return json_error('INVALID_COLOR', f'Unsupported ink color: {color or "empty"}', 400)
    canvas.change_color(color)
    return '', 204


@app.route('/change_brush', methods=['POST'])
def change_brush():
    raw_size = request.form.get('size', '')
    try:
        size = int(raw_size)
    except (TypeError, ValueError):
        return json_error('INVALID_SIZE', 'Brush size must be a whole number.', 400)
    if not 1 <= size <= 50:
        return json_error('INVALID_SIZE', 'Brush size must be between 1 and 50.', 400)
    canvas.change_brush_size(size)
    return '', 204


@app.route('/undo', methods=['POST'])
def undo():
    success = canvas.undo()
    return {'success': success}, 200


@app.route('/redo', methods=['POST'])
def redo():
    success = canvas.redo()
    return {'success': success}, 200


@app.route('/change_mode', methods=['POST'])
def change_mode():
    mode = request.form.get('mode', '').strip().lower()
    if mode not in ('pen', 'eraser'):
        return json_error('INVALID_MODE', 'Mode must be pen or eraser.', 400)
    success = canvas.change_mode(mode)
    return {'success': success}, 200


@app.route('/set_eraser_size', methods=['POST'])
def set_eraser_size():
    raw_size = request.form.get('size', '')
    try:
        size = int(raw_size)
    except (TypeError, ValueError):
        return json_error('INVALID_SIZE', 'Eraser size must be a whole number.', 400)
    if not 10 <= size <= 100:
        return json_error('INVALID_SIZE', 'Eraser size must be between 10 and 100.', 400)
    canvas.set_eraser_size(size)
    return '', 204


@app.route('/get_state')
def get_state():
    return canvas.get_state(), 200


@app.errorhandler(404)
def handle_not_found(_error):
    if request.accept_mimetypes.best == 'application/json' or request.path.startswith('/api/'):
        return json_error('NOT_FOUND', 'Requested endpoint was not found.', 404)
    return render_template('index.html'), 404


@app.errorhandler(500)
def handle_server_error(_error):
    return json_error('INTERNAL_ERROR', 'Unexpected server error. Please try again.', 500)


if __name__ == '__main__':
    # Disable reloader so the webcam is only opened once by the serving process
    app.run(host='0.0.0.0', debug=True, use_reloader=False)
