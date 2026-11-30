
from reachy_mini import ReachyMini
from reachy_mini.motion.recorded_move import RecordedMoves


ROBOT_IP = "145.101.105.147"


emotions = RecordedMoves(
    "pollen-robotics/reachy-mini-emotions-library"
)

confusion = emotions.get("dance3")

input("Press Enter when Reachy Mini is ready...")

with ReachyMini(
    host=ROBOT_IP,
    connection_mode="network",
    media_backend="no_media"
) as robot:

    print("Connected to Reachy Mini!")

    robot.enable_motors()

    print("Playing confusion animation...")

    robot.play_move(
        confusion,
        initial_goto_duration=0.5,
        sound=False
    )

    print("Animation finished!")

print("Disconnected from Reachy Mini.")
