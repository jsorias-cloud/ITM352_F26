import json
import os
import random
from pathlib import Path

from flask import (
    Flask,
    abort,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)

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

DIMENSIONS = {
    "EI": ("E", "I"),
    "SN": ("S", "N"),
    "TF": ("T", "F"),
    "JP": ("J", "P"),
}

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


def find_idol_match(result_type, idols):
    exact_match = next(
        (
            (name, idol_type)
            for name, idol_type in idols.items()
            if idol_type == result_type
        ),
        None,
    )
    if exact_match is not None:
        return exact_match, True

    closest_match = min(
        idols.items(),
        key=lambda idol: sum(
            user_letter != idol_letter
            for user_letter, idol_letter in zip(result_type, idol[1])
        ),
    )
    return closest_match, False


@app.route("/")
def home():
    return render_template("index.html", username=session.get("username"))


@app.route("/start")
@login_required
def start_quiz():
    save_user_mbti(session["username"], empty_user_mbti())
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

    user_mbti = load_user_mbti(session["username"])
    winning_letters = get_winning_letters(user_mbti)
    result_type = "".join(winning_letters.values())
    match, exact_match = find_idol_match(result_type, MBTI_CONFIG["idols"])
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
        match=match,
        exact_match=exact_match,
    )


@app.route("/game")
@login_required
def game():
    if not session.get("quiz_finished"):
        return redirect(url_for("home"))
    return render_template("game.html", player_image_url=url_for("game_player_photo"))


@app.route("/game/player-photo")
@login_required
def game_player_photo():
    if not session.get("quiz_finished"):
        return redirect(url_for("home"))
    return send_from_directory(DATA_DIR, "my_photo.png")


if __name__ == "__main__":
    app.run(debug=True)