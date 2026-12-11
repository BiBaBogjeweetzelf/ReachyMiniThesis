import csv
from pathlib import Path

CSV_FILE = (
    Path(__file__).resolve().parent.parent
    / "stimuli"
    / "NEMO_Reachy_trial_schedule.csv"
)

CONDITIONS = {
    "Neutral": "neutral",
    "Expressive confusion": "expressive",
    "Correct guess": "correct"
}


def load_trials(participant_id):

    with open(CSV_FILE, newline="", encoding="utf-8-sig") as file:
        rows = [
            row for row in csv.DictReader(file)
            if row["participant_id"] == participant_id
        ]

    rows.sort(key=lambda row: int(row["trial"]))

    if len(rows) != 18:
        raise ValueError(
            f"Expected 24 trials for {participant_id}, got {len(rows)}"
        )

    trials = []

    for row in rows:
        trials.append({
            "concept": row["target"],
            "first_guess": row["robot_guess"],
            "second_guess": row["second_guess"] or None,
            "condition": CONDITIONS[row["trial_type"]],
            "target_image": row["target_image"],
            "guess_image": row["guess_image"],
            "second_guess_image": row["second_guess_image"]
        })

    return trials


if __name__ == "__main__":
    trials = load_trials("P01")
    print(f"Loaded {len(trials)} trials")
    print(trials[0])
