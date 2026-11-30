
import cv2

# 0 is usually the laptop camera
# Try 1 if you want to use an external webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    raise RuntimeError("Could not open camera")

print("Camera connected!")
print("Press Q to close the camera.")

while True:
    success, frame = camera.read()

    if not success:
        print("Could not read camera frame")
        break

    cv2.imshow("Camera Test", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
