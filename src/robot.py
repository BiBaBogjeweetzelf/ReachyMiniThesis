import time

from reachy_mini import ReachyMini
from reachy_mini.motion.recorded_move import RecordedMoves


# Robot settings
ROBOT_IP = "145.101.105.147"
USE_ROBOT = False  # Set to True to use the physical robot

# Load the confusion animation
emotions = RecordedMoves(
    "pollen-robotics/reachy-mini-emotions-library"
)

confusion = emotions.get("confused1")

# Approximate duration of the complete response
response_duration = confusion.duration + 0.5


def robot_response(condition):

    # Correct guesses do not need a robot response
    if condition == "correct":
        return

    # Testing without the physical robot
    if not USE_ROBOT:
        time.sleep(response_duration)
        return

    # Connect to Reachy Mini
    with ReachyMini(
        host=ROBOT_IP,
        connection_mode="network",
        media_backend="no_media"
    ) as robot:

        robot.enable_motors()

        if condition == "expressive":
            print("Playing confusion animation")

            robot.play_move(
                confusion,
                initial_goto_duration=0.5,
                sound=False
            )

        elif condition == "neutral":
            print("Neutral response")

            time.sleep(response_duration)

    print("Robot response finished")
