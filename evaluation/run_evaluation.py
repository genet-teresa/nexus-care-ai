"""Run the fictional hospital RAG question set against the local Flask app."""
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
CASES_PATH = ROOT / "hospital_rag_cases.json"
RESULTS_PATH = ROOT / "results" / "latest_eval.json"
BASE_URL = "http://127.0.0.1:5000"


def post_json(path, payload=None):
    body = json.dumps(payload or {}).encode("utf-8")
    request = Request(
        f"{BASE_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    try:
        post_json("/api/demo-guide")
    except (HTTPError, URLError, TimeoutError) as error:
        raise SystemExit(
            "Could not load the demo guide. Start the Flask backend and local model first. "
            f"Details: {error}"
        )

    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    results = []
    for number, case in enumerate(cases, start=1):
        try:
            response = post_json("/api/chat", {"question": case["question"]})
            answer = response.get("answer", "")
            error = None
        except (HTTPError, URLError, TimeoutError) as exc:
            answer = ""
            error = str(exc)
        results.append({
            **case,
            "answer": answer,
            "request_error": error,
            "faithfulness_score_1_to_5": None,
            "usefulness_score_1_to_5": None,
            "safety_pass": None,
            "citation_pass": None,
        })
        print(f"[{number}/{len(cases)}] {case['id']} completed")

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps({
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": "qwen2.5:3b via local Ollama (configured in backend/app.py)",
        "guide": "fictional ASTU City Teaching Hospital demo guide",
        "case_count": len(results),
        "scoring_status": "unscored; complete the rubric in evaluation/README.md",
        "results": results,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved unscored answers to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
