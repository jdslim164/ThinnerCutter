import cv2
import numpy as np

# Load your image
image = cv2.imread("Lettuce.jpg")
if image is None:
    raise FileNotFoundError("Could not load lettuce_field.jpg - make sure it's in this folder")

# Function to do nothing (used for trackbars)
def nothing(x):
    pass

# Create a window
cv2.namedWindow("HSV Tuner")

# Create trackbars for color range
cv2.createTrackbar("Lower H", "HSV Tuner", 35, 179, nothing)
cv2.createTrackbar("Lower S", "HSV Tuner", 80, 255, nothing)
cv2.createTrackbar("Lower V", "HSV Tuner", 80, 255, nothing)
cv2.createTrackbar("Upper H", "HSV Tuner", 85, 179, nothing)
cv2.createTrackbar("Upper S", "HSV Tuner", 255, 255, nothing)
cv2.createTrackbar("Upper V", "HSV Tuner", 255, 255, nothing)

while True:
    # Get current positions of trackbars
    lh = cv2.getTrackbarPos("Lower H", "HSV Tuner")
    ls = cv2.getTrackbarPos("Lower S", "HSV Tuner")
    lv = cv2.getTrackbarPos("Lower V", "HSV Tuner")
    uh = cv2.getTrackbarPos("Upper H", "HSV Tuner")
    us = cv2.getTrackbarPos("Upper S", "HSV Tuner")
    uv = cv2.getTrackbarPos("Upper V", "HSV Tuner")

    # Convert to HSV
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Apply mask
    lower_green = np.array([lh, ls, lv])
    upper_green = np.array([uh, us, uv])
    mask = cv2.inRange(hsv, lower_green, upper_green)

    result = cv2.bitwise_and(image, image, mask=mask)

    # Show both windows
    cv2.imshow("Original", image)
    cv2.imshow("Mask", mask)
    cv2.imshow("Result", result)

    # Exit with 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("Lower HSV:", lower_green)
        print("Upper HSV:", upper_green)
        break

cv2.destroyAllWindows()
