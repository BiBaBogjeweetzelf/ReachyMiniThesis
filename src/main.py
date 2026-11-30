import math        
import time
from pathlib import Path
from threading import Lock
from src.robot import robot_response 

from fastapi import FastAPI, HTTPException, Request
from fastapi.templating import Jinja2Templates
from .trials import load_trials 
from fastapi.staticfiles import StaticFiles

app = FastAPI()
STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

templates = Jinja2Templates(
    directory=str(Path(__file__).parent / "templates")
)

# Example trials. Later, load these from your randomized CSV.
TRIALS = load_trials("P01")

# Shared experiment state
lock = Lock()

state = {
    "participant_id": "P01",
    "trial_index": 0,
    "stage": "ready",
    "countdown_end": None
}

def current_trial():
    return TRIALS[state["trial_index"]]


def update_countdown():
    """Advance the countdown when three seconds have passed."""

    if state["stage"] not in ("countdown", "repair_countdown"):
        return

    if time.monotonic() >= state["countdown_end"]:

        if state["stage"] == "countdown":
            state["stage"] = "gesturing"
        else:
            state["stage"] = "repair_gesturing"

        state["countdown_end"] = None


def state_response(experimenter=False):
    """Return information about the current experiment state."""

    update_countdown()

    response = {
        "stage": state["stage"],
        "trial_number": min(
            state["trial_index"] + 1, len(TRIALS)
        ),
        "total_trials": len(TRIALS),
        "concept": None,
        "guess": None,
        "guess_correct": None,
        "countdown": None
    }

    if experimenter:
        response["participant_id"] = state["participant_id"]

    if state["stage"] == "session_finished":

        if experimenter:
            response.update(
                condition=None,
                first_guess=None,
                second_guess=None
            )

        return response

    trial = current_trial()

    response["concept"] = trial["concept"]


    # Select the image based on the experiment stage
    if state["stage"] == "guess":
        image_path = trial["guess_image"]

    elif state["stage"] == "repair_guess":
        image_path = trial["second_guess_image"]

    elif state["stage"] == "finished":
        image_path = None

    else:
        image_path = trial["target_image"]

    # Send the image URL to the participant interface
    response["image"] = (
        "/static/" + image_path
        if image_path else None
    )


    # Determine which picture to display
    image_path = trial["target_image"]

    if state["stage"] == "guess":
        image_path = trial["guess_image"]

    elif state["stage"] == "repair_guess":
        image_path = trial["second_guess_image"]

    # Create the URL for the participant's browser
    response["image"] = (
        "/static/" + image_path.replace("\\", "/")
        if image_path else None
    )

    # First guess or second guess
    if state["stage"] == "guess":
        response["guess"] = trial["first_guess"]

    elif state["stage"] == "repair_guess":
        response["guess"] = trial["second_guess"]

    # Check whether the displayed guess is correct
    if response["guess"] is not None:
        response["guess_correct"] = (
            response["guess"].casefold()
            == trial["concept"].casefold()
        )

    # Countdown information
    if state["countdown_end"] is not None:
        response["countdown"] = max(
            1,
            math.ceil(
                state["countdown_end"] - time.monotonic()
            )
        )

    # Additional information for experimenter only
    if experimenter:
        response.update(
            condition=trial["condition"],
            first_guess=trial["first_guess"],
            second_guess=trial["second_guess"]
        )

    return response


# ---------------------------------------
# WEB PAGES
# ---------------------------------------

@app.get("/")
def participant_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="participant.html"
    )


@app.get("/experimenter")
def experimenter_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="experimenter.html"
    )


# ---------------------------------------
# EXPERIMENT STATE
# ---------------------------------------

@app.get("/api/state")
def participant_state():
    with lock:
        return state_response()


@app.get("/api/experimenter-state")
def experimenter_state():
    with lock:
        return state_response(experimenter=True)


# ---------------------------------------
# START GESTURE
# ---------------------------------------

@app.post("/api/gesture/start")
def start_gesture():
    with lock:

        if state["stage"] == "ready":
            state["stage"] = "countdown"

        elif state["stage"] == "repair_ready":
            state["stage"] = "repair_countdown"

        else:
            raise HTTPException(
                status_code=409,
                detail="Cannot start gesture now"
            )

        state["countdown_end"] = time.monotonic() + 3

        return state_response()


# ---------------------------------------
# END GESTURE
# ---------------------------------------

@app.post("/api/gesture/end")
def end_gesture():
    with lock:

        update_countdown()

        if state["stage"] == "gesturing":
            # First gesture finished
            state["stage"] = "guess"

        elif state["stage"] == "repair_gesturing":
            # Second gesture finished: show second guess!
            state["stage"] = "repair_guess"

        else:
            raise HTTPException(
                status_code=409,
                detail="No gesture in progress"
            )

        return state_response(experimenter=True)


# ---------------------------------------
# CONTINUE AFTER GUESS
# ---------------------------------------


@app.post("/api/guess/continue")
def continue_guess():

    with lock:
        trial = current_trial()

        if state["stage"] == "guess":

            if trial["condition"] == "correct":
                state["stage"] = "finished"
                condition = None

            else:
                condition = trial["condition"]
                state["stage"] = "robot_response"

        elif state["stage"] == "repair_guess":
            state["stage"] = "finished"
            condition = None

        else:
            raise HTTPException(
                status_code=400,
                detail="Cannot continue at this stage"
            )

    # Only incorrect first guesses need a response
    if condition is not None:

        try:
            robot_response(condition)

        except Exception as error:
            with lock:
                state["stage"] = "guess"

            raise HTTPException(
                status_code=503,
                detail=f"Robot error: {error}"
            )

        with lock:
            if state["stage"] == "robot_response":
                state["stage"] = "repair_ready"

    return state_response(experimenter=True)



# ---------------------------------------
# NEXT TRIAL
# ---------------------------------------

@app.post("/api/trial/next")
def next_trial():
    with lock:

        if state["stage"] != "finished":
            raise HTTPException(
                status_code=409,
                detail="Finish this trial first"
            )

        if state["trial_index"] == len(TRIALS) - 1:
            state["stage"] = "session_finished"

        else:
            state["trial_index"] += 1
            state["stage"] = "ready"

        state["countdown_end"] = None

        return state_response(experimenter=True)


# ---------------------------------------
# RESET CURRENT TRIAL
# ---------------------------------------

@app.post("/api/trial/reset")
def reset_trial():
    with lock:

        if state["stage"] == "session_finished":
            raise HTTPException(
                status_code=409,
                detail="Session has finished"
            )

        state["stage"] = "ready"
        state["countdown_end"] = None

        return state_response(experimenter=True)


# ---------------------------------------
# RESTART DEMO
# ---------------------------------------

@app.post("/api/session/reset")
def reset_session():
    with lock:

        state.update(
            trial_index=0,
            stage="ready",
            countdown_end=None
        )

        return state_response(experimenter=True)


@app.post("/api/session/load")
def load_participant(participant_id: str):

    global TRIALS

    try:
        new_trials = load_trials(participant_id)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    with lock:
        TRIALS = new_trials

        state.update(
            participant_id=participant_id,
            trial_index=0,
            stage="ready",
            countdown_end=None
        )

        return state_response(experimenter=True)
