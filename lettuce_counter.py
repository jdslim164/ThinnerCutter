import cv2
import numpy as np
from math import sqrt

# Load the image
image = cv2.imread("Lettuce.jpg")
if image is None:
    raise FileNotFoundError("Could not load lettuce_field.jpg - make sure it's in this folder")

# Convert to HSV
hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

# Define green color range
lower_green = np.array([35, 52, 80])# Lowering the second and third number sees more plants.
upper_green = np.array([53, 255, 255])
mask = cv2.inRange(hsv, lower_green, upper_green)

# Find contours
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

plant_centers = []
count = 0

for cnt in contours:
    area = cv2.contourArea(cnt)
    if area > 500:  # filter noise
        x, y, w, h = cv2.boundingRect(cnt)
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Mark center
        cx, cy = x + w // 2, y + h // 2
        plant_centers.append((cx, cy))
        cv2.circle(image, (cx, cy), 5, (0, 0, 255), -1)

        # Label area size
        cv2.putText(image, f"A:{int(area)}", (x, y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

        count += 1

print("Lettuce plants counted:", count)

# Measure distances between detected centers
for i in range(len(plant_centers)):
    for j in range(i + 1, len(plant_centers)):
        (x1, y1), (x2, y2) = plant_centers[i], plant_centers[j]
        dist = sqrt((x2 - x1)**2 + (y2 - y1)**2)
        if dist < 80:  # only show lines for nearby plants (tweak this)
            cv2.line(image, (x1, y1), (x2, y2), (255, 0, 255), 1)
            midx, midy = (x1 + x2)//2, (y1 + y2)//2
            cv2.putText(image, f"{int(dist)}px", (midx, midy),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)

# Show results
cv2.imshow("Lettuce Counter", image)
cv2.waitKey(0)
cv2.destroyAllWindows()
