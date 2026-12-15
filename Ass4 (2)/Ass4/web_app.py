import json
import os
import random
import re
import threading
import time
import webbrowser
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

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
DEFAULT_IDOL_IMAGE_DIR = DATA_DIR / "static" / "idol_photos"

DIMENSIONS = {
    "EI": ("E", "I"),
    "SN": ("S", "N"),
    "TF": ("T", "F"),
    "JP": ("J", "P"),
}

KPROFILES_SOURCES = {
    "CORTIS": "https://kprofiles.com/cortis-members-profile/",
    "ILLIT": "https://kprofiles.com/illit-members-profile/",
    "BTS": "https://kprofiles.com/bts-bangtan-boys-members-profile/",
}
SCRAPE_CACHE_SECONDS = 3600
SCRAPE_CACHE = {}


class IdolScrapeError(Exception):
    pass


class ProfileTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden_depth += 1
        elif tag in {"br", "p", "div", "li", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden_depth:
            self.hidden_depth -= 1
        elif tag in {"p", "div", "li", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden_depth:
            self.parts.append(data)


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


def get_default_idol_image_filename(idol_id):
    group, separator, member_name = idol_id.partition(":")
    if not separator or group not in KPROFILES_SOURCES:
        return None
    member_slug = re.sub(r"[^a-z0-9]+", "", member_name.casefold())
    if not member_slug:
        return None
    return f"{member_slug}.{group.upper()}.png"


def get_default_idol_image_path(idol_id):
    filename = get_default_idol_image_filename(idol_id)
    if filename is None:
        return None
    image_directory = DEFAULT_IDOL_IMAGE_DIR / "png"
    image_path = image_directory / filename
    if image_path.is_file():
        return image_path
    if image_directory.is_dir():
        return next(
            (
                candidate
                for candidate in image_directory.iterdir()
                if candidate.is_file()
                and candidate.name.casefold() == filename.casefold()
            ),
            image_path,
        )
    return image_path


def get_winning_letters(user_mbti):
    return {
        dimension: max(
            letters,
            key=lambda letter: user_mbti[dimension][letter],
        )
        for dimension, letters in DIMENSIONS.items()
    }


def scrape_group_idols(group, source_url):
    now = time.monotonic()
    cached_profiles = SCRAPE_CACHE.get(group)
    if cached_profiles and cached_profiles[0] > now:
        return cached_profiles[1]

    idols = _scrape_group_idols(group, source_url)
    SCRAPE_CACHE[group] = (now + SCRAPE_CACHE_SECONDS, idols)
    return idols


def _scrape_group_idols(group, source_url):
    request = Request(
        source_url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ITM352MBTIQuiz/1.0)"},
    )
    try:
        with urlopen(request, timeout=10) as response:
            page = response.read().decode("utf-8", errors="replace")
    except (URLError, TimeoutError) as error:
        raise IdolScrapeError(f"Could not load {group} MBTI profiles from KProfiles.") from error

    parser = ProfileTextParser()
    parser.feed(page)
    text = re.sub(r"[^\S\n]+", " ", "".join(parser.parts))
    stage_starts = list(re.finditer(r"Stage Name\s*:", text, re.IGNORECASE))
    idols = []

    for index, stage_start in enumerate(stage_starts):
        end = stage_starts[index + 1].start() if index + 1 < len(stage_starts) else len(text)
        member_text = text[stage_start.start():end]
        name_match = re.search(
            r"Stage Name\s*:\s*(.*?)\s*(?=(?:"
            r"Birth Name|English Name|Korean Name|Position(?:\(s\))?|"
            r"Birthday|Zodiac Sign|MBTI Type)\s*:)",
            member_text,
            re.IGNORECASE | re.DOTALL,
        )
        mbti_match = re.search(
            r"MBTI\s+Type\s*:\s*((?:[EI][NS][TF][JP]\s*"
            r"(?:[/,]\s*[EI][NS][TF][JP]\s*)*))",
            member_text,
            re.IGNORECASE,
        )
        if not name_match or not mbti_match:
            continue

        name = re.sub(r"\s*\[[^\]]*\]", "", name_match.group(1))
        name = re.sub(r"\s*\([^)]*\)", "", name).strip()
        types = re.findall(r"[EI][NS][TF][JP]", mbti_match.group(1), re.IGNORECASE)
        if name and types:
            idols.append(
                {
                    "id": f"{group}:{name}",
                    "group": group,
                    "name": name,
                    "types": [idol_type.upper() for idol_type in types],
                    "source_url": source_url,
                }
            )

    if not idols:
        raise IdolScrapeError(f"No member MBTI profiles were found on the {group} page.")
    return idols


def score_idols(result_type, idols):
    scored_idols = []
    for idol in idols:
        distance = min(
            sum(
                user_letter != idol_letter
                for user_letter, idol_letter in zip(result_type, idol_type)
            )
            for idol_type in idol["types"]
        )
        scored_idols.append({**idol, "distance": distance})

    best_distance = min(idol["distance"] for idol in scored_idols)
    return scored_idols, best_distance


def scrape_all_idols():
    idols = []
    scrape_errors = []
    for group, source_url in KPROFILES_SOURCES.items():
        try:
            idols.extend(scrape_group_idols(group, source_url))
        except IdolScrapeError as error:
            scrape_errors.append(str(error))
    return idols, scrape_errors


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


@app.route("/play")
@login_required
def choose_game_idol():
    user_mbti = load_all_user_mbti().get(session["username"])
    result_type = None
    matched_idol = None

    idols, scrape_errors = scrape_all_idols()
    if idols and user_mbti is not None:
        result_type = "".join(get_winning_letters(user_mbti).values())
        idol_options, best_distance = score_idols(result_type, idols)
        matched_idol = next(
            idol for idol in idol_options if idol["distance"] == best_distance
        )
    else:
        idol_options = idols

    if not idols:
        return (
            render_template(
                "play.html",
                result_type=result_type,
                matched_idol=None,
                idol_options=[],
                scrape_errors=scrape_errors,
                sources=KPROFILES_SOURCES,
            ),
            503,
        )

    return render_template(
        "play.html",
        result_type=result_type,
        matched_idol=matched_idol,
        idol_options=idol_options,
        scrape_errors=scrape_errors,
        sources=KPROFILES_SOURCES,
    )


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
    type_description = MBTI_CONFIG["mbti_types"][result_type]
    result_descriptions = [
        (letter, MBTI_CONFIG["letters"][letter])
        for letter in result_type
    ]

    idols, scrape_errors = scrape_all_idols()

    if not idols:
        return (
            render_template(
                "results.html",
                result_type=result_type,
                type_description=type_description,
                result_descriptions=result_descriptions,
                idol_options=[],
                selected_match=None,
                best_distance=None,
                selected_image_url=None,
                selected_default_image_filename=None,
                scrape_errors=scrape_errors,
                sources=KPROFILES_SOURCES,
            ),
            503,
        )

    idol_options, best_distance = score_idols(result_type, idols)
    selected_id = request.args.get("idol")
    if selected_id:
        selected_match = next(
            (idol for idol in idol_options if idol["id"] == selected_id),
            None,
        )
        if selected_match is None:
            abort(400, description="Choose one of the idol matches shown.")
    else:
        selected_match = next(
            idol for idol in idol_options if idol["distance"] == best_distance
        )

    selected_default_image_filename = get_default_idol_image_filename(
        selected_match["id"],
    )
    selected_image_path = get_default_idol_image_path(selected_match["id"])
    selected_image_url = None
    if selected_image_path is not None and selected_image_path.is_file():
        selected_image_url = url_for(
            "game_player_photo",
            idol=selected_match["id"],
        )

    return render_template(
        "results.html",
        result_type=result_type,
        type_description=type_description,
        result_descriptions=result_descriptions,
        idol_options=idol_options,
        selected_match=selected_match,
        best_distance=best_distance,
        selected_image_url=selected_image_url,
        selected_default_image_filename=selected_default_image_filename,
        scrape_errors=scrape_errors,
        sources=KPROFILES_SOURCES,
    )


@app.route("/game")
@login_required
def game():
    idol_id = request.args.get("idol")
    if not idol_id:
        return redirect(url_for("choose_game_idol"))

    player_image_url = None
    player_image_error = None
    group = idol_id.partition(":")[0]
    if group not in KPROFILES_SOURCES:
        abort(400, description="Choose a member from the idol list.")
    image_path = get_default_idol_image_path(idol_id)
    if image_path is None or not image_path.is_file():
        default_filename = get_default_idol_image_filename(idol_id)
        if default_filename is None:
            player_image_error = "No named character image is available for this idol."
        else:
            player_image_error = (
                f"No image is assigned yet. Add {default_filename} to "
                r"Ass4pt2\Ass4\static\idol_photos."
            )
    else:
        player_image_url = url_for("game_player_photo", idol=idol_id)

    return render_template(
        "game.html",
        player_image_url=player_image_url,
        player_image_error=player_image_error,
    )


@app.route("/game/player-photo")
@login_required
def game_player_photo():
    idol_id = request.args.get("idol")
    if not idol_id:
        return redirect(url_for("choose_game_idol"))

    image_path = get_default_idol_image_path(idol_id)
    if image_path is None or not image_path.is_file():
        abort(404, description="No image is available for this idol.")

    response = send_from_directory(image_path.parent, image_path.name)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        threading.Timer(
            1,
            lambda: webbrowser.open_new("http://127.0.0.1:5000"),
        ).start()
    app.run(debug=True)
