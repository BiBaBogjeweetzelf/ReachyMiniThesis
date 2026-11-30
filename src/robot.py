
import time
import cv2
import mediapipe as mp
import numpy as np

from scipy.spatial.transform import Rotation
from reachy_mini import ReachyMini


# Robot settings
ROBOT_IP = "145.101.105.147"
USE_ROBOT = True

# Tracking settings
TRACKING_SPEED = 0.025
SMOOTH_RETURN = 0.97
DEAD_ZONE = 0.06
MAX_YAW = np.radians(35)
MAX_PITCH = np.radians(20)
FPS = 20

# Change these if the robot moves in the wrong direction
YAW_DIRECTION = -1
PITCH_DIRECTION = 1

mp_hands = mp.solutions.hands


def track_hand(robot):

    yaw = 0.0
    pitch = 0.0
    last_seen = time.monotonic()

    # Start with head facing forward
    robot.goto_target(
        head=np.eye(4),
        duration=1.0
    )

    print("Hand tracking started.")
    print("Press Q or Ctrl+C to stop.")

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=0,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    ) as hands:

        try:
            while True:

                start = time.monotonic()

                # Get image from Reachy's camera
                frame = robot.media.get_frame()

                if frame is None:
                    time.sleep(0.05)
                    continue

                frame = cv2.resize(frame, (640, 360))

                # Detect hand
                rgb = cv2.cvtColor(
                    frame, cv2.COLOR_BGR2RGB
                )

                results = hands.process(rgb)

                if results.multi_hand_landmarks:

                    hand = results.multi_hand_landmarks[0]

                    # Calculate palm center
                    palm_points = [0, 5, 9, 13, 17]

                    hand_x = np.mean([
                        hand.landmark[i].x
                        for i in palm_points
                    ])

                    hand_y = np.mean([
                        hand.landmark[i].y
                        for i in palm_points
                    ])

                    # Calculate distance from image center
                    error_x = 2 * hand_x - 1
                    error_y = 2 * hand_y - 1

                    # Ignore small movements
                    if abs(error_x) < DEAD_ZONE:
                        error_x = 0

                    if abs(error_y) < DEAD_ZONE:
                        error_y = 0

                    # Update head orientation
                    yaw += (
                        YAW_DIRECTION
                        * TRACKING_SPEED
                        * error_x
                    )

                    pitch += (
                        PITCH_DIRECTION
                        * TRACKING_SPEED
                        * error_y
                    )

                    last_seen = time.monotonic()

                    # Draw detected hand
                    mp.solutions.drawing_utils.draw_landmarks(
                        frame,
                        hand,
                        mp_hands.HAND_CONNECTIONS
                    )

                    cv2.circle(
                        frame,
                        (
                            int(hand_x * frame.shape[1]),
                            int(hand_y * frame.shape[0])
                        ),
                        8,
                        (0, 255, 0),
                        -1
                    )

                elif time.monotonic() - last_seen > 1.5:

                    # Return to neutral if hand disappears
                    yaw *= SMOOTH_RETURN
                    pitch *= SMOOTH_RETURN

                # Limit head movement
                yaw = np.clip(
                    yaw, -MAX_YAW, MAX_YAW
                )

                pitch = np.clip(
                    pitch, -MAX_PITCH, MAX_PITCH
                )

                # Construct head pose
                head_pose = np.eye(4)

                head_pose[:3, :3] = Rotation.from_euler(
                    "xyz", [0, pitch, yaw]
                ).as_matrix()

                # Move robot
                robot.set_target(head=head_pose)

                # Draw center of camera image
                cv2.circle(
                    frame,
                    (
                        frame.shape[1] // 2,
                        frame.shape[0] // 2
                    ),
                    5,
                    (0, 0, 255),
                    -1
                )

                # Display camera feed
                cv2.imshow("Reachy Mini Hand Tracking", frame)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

                # Maintain tracking frequency
                elapsed = time.monotonic() - start
                time.sleep(max(0, 1 / FPS - elapsed))

        except KeyboardInterrupt:
            print("Stopping hand tracking.")

        finally:

            # Return head to neutral
            robot.goto_target(
                head=np.eye(4),
                duration=1.0
            )

            cv2.destroyAllWindows()


def main():

    if not USE_ROBOT:
        print("Physical robot disabled.")
        return

    print(f"Connecting to Reachy Mini at {ROBOT_IP}")

    with ReachyMini(
        host=ROBOT_IP,
        connection_mode="network",
        media_backend="default"
    ) as robot:

        robot.enable_motors()

        print("Robot connected successfully.")

        track_hand(robot)

    print("Robot disconnected.")


if __name__ == "__main__":
    main()
