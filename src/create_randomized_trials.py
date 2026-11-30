
import csv
import random
from pathlib import Path

# File locations
root = Path(__file__).resolve().parent.parent

pool_file = root / "stimuli" / "NEMO_Reachy_stimulus_pool.csv"
output_file = root / "stimuli" / "NEMO_Reachy_trial_schedule.csv"
# Use the same randomization every time
random.seed(20261025)

# Load all 35 concepts
with open(pool_file, newline="", encoding="utf-8-sig") as file:
    concepts = list(csv.DictReader(file))

# Shuffle the concepts
random.shuffle(concepts)

# Store the image path for each concept
images = {}

for concept in concepts:
    name = concept["display_label"]
    images[name] = concept["image_relpath"]

labels = list(images.keys())

conditions = ["Neutral", "Expressive confusion", "Correct guess"]

all_trials = []


# Create trials for 25 participants
for participant in range(1, 26):

    trials = []

    # Create 24 trials per participant
    for i in range(24):

        # Select concepts without repeating within a participant
        index = ((participant - 1) * 24 + i) % 35
        concept = concepts[index]

        target = concept["display_label"]
        condition = conditions[i % 3]

        if condition == "Correct guess":
            first_guess = target
            second_guess = ""

        else:
            # Select a random incorrect first guess
            first_guess = random.choice(labels)

            while first_guess == target:
                first_guess = random.choice(labels)

            # Select a different incorrect second guess
            second_guess = random.choice(labels)

            while second_guess == target or second_guess == first_guess:
                second_guess = random.choice(labels)

        # Add this trial
        trials.append({
            "participant_id": f"P{participant:02d}",
            "target": target,
            "trial_type": condition,
            "robot_guess": first_guess,
            "second_guess": second_guess,
            "target_image": images[target],
            "guess_image": images[first_guess]
        })

    # Make 4 second guesses correct in each repair condition
    for condition in ["Neutral", "Expressive confusion"]:

        matching_trials = []

        for trial in trials:
            if trial["trial_type"] == condition:
                matching_trials.append(trial)

        selected_trials = random.sample(matching_trials, 4)

        for trial in selected_trials:
            trial["second_guess"] = trial["target"]

    #make sure the conditions are somewhat balanced troughout the experiment
    while True:

        random.shuffle(trials)

        order = []

        for trial in trials:
            order.append(trial["trial_type"])

        if "Correct guess" not in order[:4]:
            continue

        if "Correct guess" not in order[-4:]:
            continue

        three_in_a_row = False

        for i in range(22):
            if order[i] == order[i + 1] == order[i + 2]:
                three_in_a_row = True
                break

        if not three_in_a_row:
            break

    # Add trial numbers and second-guess images
    for number, trial in enumerate(trials, start=1):

        trial["trial"] = number

        if trial["second_guess"] == "":
            trial["second_guess_image"] = ""
        else:
            trial["second_guess_image"] = images[trial["second_guess"]]

        all_trials.append(trial)


# Save the trial schedule
columns = [
    "participant_id",
    "trial",
    "target",
    "trial_type",
    "robot_guess",
    "second_guess",
    "target_image",
    "guess_image",
    "second_guess_image"
]

with open(output_file, "w", newline="", encoding="utf-8-sig") as file:

    writer = csv.DictWriter(file, fieldnames=columns)

    writer.writeheader()
    writer.writerows(all_trials)

print("Created", len(all_trials), "trials")
print("Saved to:", output_file)


