import cv2
import numpy as np
from picamera2 import Picamera2, Preview
from gpiozero import LED

relay = LED(17)

picam2 = Picamera2()

# Configure with main stream (color processed)
config = picam2.create_preview_configuration(main={"format": "RGB888", "size": (640, 480)})
picam2.configure(config)
picam2.start()

while True:
    frame = picam2.capture_array("main")  # capture processed frames

    # Convert to HSV for green detection
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    lower_green = np.array([35, 100, 100])
    upper_green = np.array([85, 255, 255])
    mask = cv2.inRange(hsv, lower_green, upper_green)

    h, w, _ = frame.shape
    box_size = 100
    x1, y1 = w//2 - box_size//2, h//2 - box_size//2
    x2, y2 = w//2 + box_size//2, h//2 + box_size//2

    trigger_region = mask[y1:y2, x1:x2]
    green_pixels = cv2.countNonZero(trigger_region)

    color = (0, 255, 0) if green_pixels > 500 else (0, 0, 255)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

    if green_pixels > 500:
        relay.on()
    else:
        relay.off()

    cv2.imshow("TriggerBox Green Detector", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
relay.off()
