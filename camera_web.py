from flask import Flask, Response, render_template_string
from picamera2 import Picamera2
import cv2
import numpy as np
import time

app = Flask(__name__)

# Camera setup
picam2 = Picamera2()
config = picam2.create_video_configuration(
    main={"size": (640, 480), "format": "RGB888"},
    buffer_count=4
)
picam2.configure(config)
picam2.start()

time.sleep(1)

# Detection settings
LOWER_GREEN = np.array([35, 100, 100])
UPPER_GREEN = np.array([85, 255, 255])
GREEN_THRESHOLD = 500
BOX_SIZE = 100

def generate_frames():
    while True:
        frame = picam2.capture_array("main")

        # Correct sideways camera orientation
        frame = cv2.rotate(frame, cv2.ROTATE_180)

        # Detect green vegetation
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, LOWER_GREEN, UPPER_GREEN)

        height, width = frame.shape[:2]

        x1 = width // 2 - BOX_SIZE // 2
        y1 = height // 2 - BOX_SIZE // 2
        x2 = x1 + BOX_SIZE
        y2 = y1 + BOX_SIZE

        green_pixels = cv2.countNonZero(mask[y1:y2, x1:x2])
        detected = green_pixels > GREEN_THRESHOLD

        color = (0, 255, 0) if detected else (0, 0, 255)

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        status = "PLANT DETECTED" if detected else "WAITING"
        cv2.putText(
            frame,
            f"{status} | Green: {green_pixels}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2
        )

        # No GPIO or relay activation in this version
        success, jpeg = cv2.imencode(
            ".jpg", frame,
            [cv2.IMWRITE_JPEG_QUALITY, 80]
        )

        if success:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + jpeg.tobytes()
                + b"\r\n"
            )

@app.route("/")
def index():
    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>AgThinner Camera</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                background: #111;
                color: white;
                font-family: Arial, sans-serif;
                text-align: center;
                margin: 20px;
            }
            img {
                max-width: 95vw;
                max-height: 85vh;
                object-fit: contain;
                border: 2px solid #555;
            }
        </style>
    </head>
    <body>
        <h2>AgThinner - Live Camera</h2>
        <p>IMX500 | Green Detection | Relay Disabled</p>
        <img src="/video_feed">
    </body>
    </html>
    """)

@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

if __name__ == "__main__":
    try:
        app.run(
            host="0.0.0.0",
            port=5001,
            threaded=True,
            use_reloader=False
        )
    finally:
        picam2.stop()
