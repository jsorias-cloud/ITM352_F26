import csv
import json
import os
import random
import re
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

if __package__:
    from .auth import auth, login_required
else:
    from auth import auth, login_required

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)
app.register_blueprint(auth)

DATA_DIR = Path(__file__).resolve().parent
USER_MBTI_FILE = DATA_DIR / "user_mbti.json"
MBTI_FILE = DATA_DIR / "mbti.json"
IDOL_CSV_FILE = DATA_DIR / "idol_mbti.csv"

DIMENSIONS = {
    "EI": ("E", "I"),
    "SN": ("S", "N"),
    "TF": ("T", "F"),
    "JP": ("J", "P"),
}
MBTI_PATTERN = re.compile(r"\b([EI][SN][TF][JP])(?:-[AT])?\b", re.IGNORECASE)


def opposite_letter(letter):
    return next(
        other_letter
        for letters in DIMENSIONS.values()
        if letter in letters
        for other_letter in letters
        if other_letter != letter
    )

with MBTI_FILE.open(encoding="utf-8") as file:
    MBTI_CONFIG = json.load(file)

QUESTIONS = MBTI_CONFIG["questions"]
SCALE = MBTI_CONFIG["scale"]


def parse_mbti_types(value):
    current_types = value.split("(", 1)[0].split("->", 1)[0]
    return tuple(
        dict.fromkeys(
            match.group(1).upper()
            for match in MBTI_PATTERN.finditer(current_types)
        )
    )


def load_idols():
    with IDOL_CSV_FILE.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required_fields = ("group", "name", "mbti")
        if not reader.fieldnames or not set(required_fields).issubset(
            reader.fieldnames
        ):
            raise ValueError(
                f"{IDOL_CSV_FILE} must contain group, name, and mbti columns."
            )

        idols = []
        for line_number, row in enumerate(reader, start=2):
            idol = {
                field: (row.get(field) or "").strip() for field in required_fields
            }
            if not all(idol.values()):
                raise ValueError(
                    f"Missing idol data in {IDOL_CSV_FILE}, line {line_number}."
                )

            idol["types"] = parse_mbti_types(idol["mbti"])
            if not idol["types"]:
                raise ValueError(
                    f"No valid MBTI type in {IDOL_CSV_FILE}, line {line_number}."
                )
            idol["id"] = f"{idol['group']}::{idol['name']}"
            idols.append(idol)

    if not idols:
        raise ValueError(f"No idol records found in {IDOL_CSV_FILE}.")
    return idols


IDOLS = load_idols()


def empty_user_mbti():
    return {
        dimension: {letter: 0 for letter in letters}
        for dimension, letters in DIMENSIONS.items()
    }


def load_all_user_mbti():
    with USER_MBTI_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def load_user_mbti(username):
    return load_all_user_mbti()[username]


def save_user_mbti(username, user_mbti):
    all_user_mbti = load_all_user_mbti()
    all_user_mbti[username] = user_mbti
    with USER_MBTI_FILE.open("w", encoding="utf-8") as file:
        json.dump(all_user_mbti, file, indent=4)


def get_winning_letters(user_mbti):
    return {
        dimension: max(
            letters,
            key=lambda letter: user_mbti[dimension][letter],
        )
        for dimension, letters in DIMENSIONS.items()
    }


def find_idol_matches(result_type):
    return [idol for idol in IDOLS if result_type in idol["types"]]


def find_closest_idol(result_type):
    return min(
        IDOLS,
        key=lambda idol: min(
            sum(
                user_letter != idol_letter
                for user_letter, idol_letter in zip(result_type, idol_type)
            )
            for idol_type in idol["types"]
        ),
    )


def get_result_type(username):
    winning_letters = get_winning_letters(load_user_mbti(username))
    return "".join(winning_letters.values())


@app.route("/")
def home():
    return render_template("index.html", username=session.get("username"))


@app.route("/game")
def game():
    player_image_url = url_for("static", filename="my_photo.png")
    return render_template(
        "game.html",
        player_image_url=player_image_url,
    )


@app.route("/start")
@login_required
def start_quiz():
    save_user_mbti(session["username"], empty_user_mbti())
    session.pop("selected_idol_id", None)
    question_order = list(range(len(QUESTIONS)))
    random.shuffle(question_order)
    session["question_order"] = question_order
    session["current"] = 0
    session["quiz_finished"] = False
    return redirect(url_for("quiz"))


@app.route("/quiz")
@login_required
def quiz():
    if (
        "current" not in session
        or "question_order" not in session
        or session.get("quiz_finished")
    ):
        return redirect(url_for("home"))

    current = session["current"]
    question_order = session["question_order"]
    question = QUESTIONS[question_order[current]]
    return render_template(
        "quiz.html",
        question=question,
        question_number=current + 1,
        total=len(question_order),
        scale=SCALE,
    )


@app.route("/submit", methods=["POST"])
@login_required
def submit():
    if (
        "current" not in session
        or "question_order" not in session
        or session.get("quiz_finished")
    ):
        return redirect(url_for("home"))

    current = session["current"]
    question_order = session["question_order"]
    question = QUESTIONS[question_order[current]]
    answer = request.form.get("answer")
    valid_ratings = {str(choice["value"]) for choice in SCALE}
    if answer not in valid_ratings:
        abort(400, description="Choose one of the scale options shown.")

    username = session["username"]
    user_mbti = load_user_mbti(username)
    score = int(answer) - 3
    dimension = question["dimension"]
    agree_letter = question["agree_letter"]
    if score > 0:
        user_mbti[dimension][agree_letter] += score
    elif score < 0:
        user_mbti[dimension][opposite_letter(agree_letter)] += abs(score)
    save_user_mbti(username, user_mbti)

    session["current"] = current + 1
    if session["current"] == len(question_order):
        session["quiz_finished"] = True
        return redirect(url_for("results"))
    return redirect(url_for("quiz"))


@app.route("/results")
@login_required
def results():
    if not session.get("quiz_finished"):
        return redirect(url_for("home"))

    result_type = get_result_type(session["username"])
    matching_idols = find_idol_matches(result_type)
    selected_idol = next(
        (
            idol
            for idol in matching_idols
            if idol["id"] == session.get("selected_idol_id")
        ),
        None,
    )
    closest_idol = None if matching_idols else find_closest_idol(result_type)
    type_description = MBTI_CONFIG["mbti_types"][result_type]
    result_descriptions = [
        (letter, MBTI_CONFIG["letters"][letter])
        for letter in result_type
    ]

    return render_template(
        "results.html",
        result_type=result_type,
        type_description=type_description,
        result_descriptions=result_descriptions,
        matching_idols=matching_idols,
        selected_idol=selected_idol,
        closest_idol=closest_idol,
    )


@app.route("/choose-idol", methods=["POST"])
@login_required
def choose_idol():
    if not session.get("quiz_finished"):
        return redirect(url_for("home"))

    result_type = get_result_type(session["username"])
    matching_idols = find_idol_matches(result_type)
    selected_id = request.form.get("idol_id")
    if not any(idol["id"] == selected_id for idol in matching_idols):
        abort(400, description="Choose one of the idols with your MBTI type.")

    session["selected_idol_id"] = selected_id
    return redirect(url_for("results"))


if __name__ == "__main__":
    app.run(debug=True)