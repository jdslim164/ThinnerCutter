from picamera2 import Picamera2, encoders, outputs
import cv2
import numpy as np
import os
import time

# Initialize camera in preview mode
picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (1280, 720)})
picam2.configure(config)

# Output folder
output_dir = os.path.expanduser("~/Desktop/incomingvideo")
os.makedirs(output_dir, exist_ok=True)

# Recording state
recording = False
encoder = None
output = None

# Frame size
frame_w, frame_h = config["main"]["size"]

# Square (1" ~ 96px)
square_size = 96
half_square = square_size // 2
center_x, center_y = frame_w // 2, frame_h // 2
x1, y1 = center_x - half_square, center_y - half_square
x2, y2 = center_x + half_square, center_y + half_square

# Button position
btn_x1, btn_y1 = 20, 20
btn_x2, btn_y2 = 140, 70

def mouse_callback(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        if btn_x1 <= x <= btn_x2 and btn_y1 <= y <= btn_y2:
            toggle_recording()

def toggle_recording():
    global recording, encoder, output
    if recording:
        print("Stopping recording...")
        picam2.stop_encoder(encoder)   # <-- stops encoder only, not preview
        recording = False
        print("Recording stopped ✅")
    else:
        print("Starting recording...")
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        output_file = os.path.join(output_dir, f"recorded_{timestamp}.mp4")
        encoder = encoders.H264Encoder()
        output = outputs.FfmpegOutput(output_file)
        picam2.start_encoder(encoder, output)   # <-- starts encoder while preview continues
        recording = True
        print(f"Recording to {output_file}")

cv2.namedWindow("Plant Recorder")
cv2.setMouseCallback("Plant Recorder", mouse_callback)

picam2.start()  # always running

while True:
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    # Draw overlays
    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.line(frame, (0, center_y), (frame_w, center_y), (0, 255, 0), 1)

    # Draw button
    btn_color = (0, 0, 255) if recording else (0, 200, 0)
    cv2.rectangle(frame, (btn_x1, btn_y1), (btn_x2, btn_y2), btn_color, -1)
    label = "Stop" if recording else "Start"
    cv2.putText(frame, label, (btn_x1 + 20, btn_y1 + 35),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    if recording:
        cv2.putText(frame, "REC", (frame_w - 80, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

    cv2.imshow("Plant Recorder", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('s'):
        toggle_recording()
    elif key == ord('q'):
        break

# Cleanup
if recording:
    picam2.stop_encoder(encoder)
picam2.stop()
picam2.close()
cv2.destroyAllWindows()

