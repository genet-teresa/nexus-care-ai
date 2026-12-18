
import json
import os

PROGRESS_FILE = os.path.join(
    os.path.dirname(__file__),
    "student_progress.json"
)


def save_progress(topic, score):
    if not topic or not topic.strip():
        return "Please provide a topic."

    if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= 100:
        return "Score must be between 0 and 100."

    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
            progress = json.load(file)
    else:
        progress = []

    progress.append({
        "topic": topic,
        "score": score
    })

    with open(PROGRESS_FILE, "w", encoding="utf-8") as file:
        json.dump(progress, file, indent=4)

    return "Progress saved successfully."


def get_progress():
    if not os.path.exists(PROGRESS_FILE):
        return []

    with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)
