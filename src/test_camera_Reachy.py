
import cv2
import time

from reachy_mini import ReachyMini

# Use the same IP address as in test_robot.py
ROBOT_IP = "YOUR_REACHY_IP"

with ReachyMini(
    host=ROBOT_IP,
    connection_mode="network",
    media_backend="default"
) as robot:

    print("Connected to Reachy Mini")

    # Wait for the first camera frame
    frame = None

    for i in range(30):
        frame = robot.media.get_frame()

        if frame is not None:
            break

        time.sleep(0.5)

    if frame is None:
        raise RuntimeError("No camera frames received")

    height, width = frame.shape[:2]

    # Create the video file
    video = cv2.VideoWriter(
        "reachy_camera_test.avi",
        cv2.VideoWriter_fourcc(*"MJPG"),
        20,
        (width, height)
    )

    if not video.isOpened():
        raise RuntimeError("Could not create video file")

    print("Recording for 10 seconds...")

    start = time.monotonic()

    try:
        while time.monotonic() - start < 10:
            frame = robot.media.get_frame()

            if frame is not None:
                video.write(frame)
    finally:
        video.release()

print("Recording saved!")
