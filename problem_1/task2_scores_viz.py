"""
Problem Statement 1 - Task 2: Data Processing and Visualization

Assumptions:
- No external API endpoint was provided for student test scores.
- By default, this script starts a lightweight local HTTP REST endpoint on an
  ephemeral localhost port serving a JSON score payload, then fetches it over
  HTTP with `requests`. You can also pass `--api-url <url>` to consume any
  external REST endpoint returning `{"students": [{"name": ..., "score": ...}]}`.
- Invalid records (missing names, non-numeric scores, or scores outside 0-100)
  are logged and excluded before computing statistics.
"""

from __future__ import annotations

import argparse
import json
import statistics
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import requests

OUTPUT_CHART = Path(__file__).parent / "outputs" / "student_scores.png"

MOCK_API_PAYLOAD = {
    "exam": "Applied Security & ML Foundations",
    "students": [
        {"name": "Aarav", "score": 88},
        {"name": "Diya", "score": 94},
        {"name": "Karthik", "score": 76},
        {"name": "Neha", "score": 82},
        {"name": "Rohan", "score": 69},
        {"name": "Simran", "score": 91},
        {"name": "Vikram", "score": 73},
        {"name": "Ananya", "score": 85},
        {"name": "Siddharth", "score": 79},
        {"name": "Pooja", "score": 96},
        # Intentional malformed records to verify input validation
        {"name": "BadScoreEntry", "score": 118},
        {"name": "MissingScoreEntry", "score": None},
    ],
}


class _MockScoresHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path != "/api/v1/scores":
            self.send_response(404)
            self.end_headers()
            return
        body = json.dumps(MOCK_API_PAYLOAD).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # keep terminal output clean


def fetch_scores_from_api(api_url: str | None = None, timeout: int = 10) -> list[dict[str, Any]]:
    server: HTTPServer | None = None
    if api_url is None:
        server = HTTPServer(("127.0.0.1", 0), _MockScoresHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        api_url = f"http://127.0.0.1:{port}/api/v1/scores"

    try:
        resp = requests.get(api_url, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        return data.get("students", []) if isinstance(data, dict) else data
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()


def validate_scores(raw_records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    valid: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for rec in raw_records:
        name = str(rec.get("name") or "").strip()
        score = rec.get("score")

        if not name:
            skipped.append({"record": rec, "reason": "missing_name"})
            continue
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            skipped.append({"record": rec, "reason": "non_numeric_score"})
            continue
        if not (0 <= score <= 100):
            skipped.append({"record": rec, "reason": "score_out_of_range"})
            continue

        valid.append({"name": name, "score": float(score)})

    return valid, skipped


def compute_stats(valid_records: list[dict[str, Any]]) -> dict[str, float]:
    if not valid_records:
        raise ValueError("No valid student score records available to process.")
    scores = [r["score"] for r in valid_records]
    return {
        "count": float(len(scores)),
        "average": round(statistics.mean(scores), 2),
        "median": round(statistics.median(scores), 2),
        "min": min(scores),
        "max": max(scores),
    }


def plot_scores(valid_records: list[dict[str, Any]], avg_score: float, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sorted_records = sorted(valid_records, key=lambda r: r["score"], reverse=True)
    names = [r["name"] for r in sorted_records]
    scores = [r["score"] for r in sorted_records]

    colors = ["#1B4F72" if s >= avg_score else "#7FB3D5" for s in scores]

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=180)
    bars = ax.bar(names, scores, color=colors, width=0.62, edgecolor="#153B56", linewidth=0.8)

    ax.axhline(
        avg_score,
        color="#C0392B",
        linestyle="--",
        linewidth=1.6,
        label=f"Class Average ({avg_score:.2f})",
    )

    for bar, score in zip(bars, scores):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.4,
            f"{score:.0f}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#1C2833",
        )

    ax.set_title("Student Test Scores vs. Class Average", fontsize=13, fontweight="bold", pad=14, color="#1C2833")
    ax.set_xlabel("Student", fontsize=10.5, labelpad=8)
    ax.set_ylabel("Score (out of 100)", fontsize=10.5, labelpad=8)
    ax.set_ylim(0, 108)
    ax.grid(axis="y", linestyle=":", alpha=0.55)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.xticks(rotation=25, ha="right")
    ax.legend(frameon=True, facecolor="white", edgecolor="#D5D8DC", loc="upper right")

    plt.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch student scores from API and plot a bar chart.")
    parser.add_argument("--api-url", default=None, help="Optional external REST API URL")
    args = parser.parse_args()

    raw = fetch_scores_from_api(api_url=args.api_url)
    valid, skipped = validate_scores(raw)
    stats = compute_stats(valid)
    chart_path = plot_scores(valid, stats["average"], OUTPUT_CHART)

    print(f"Records fetched: {len(raw)} | Valid: {len(valid)} | Skipped: {len(skipped)}")
    for item in skipped:
        print(f"  [SKIPPED] {item['reason']}: {item['record']}")
    print(
        f"Average: {stats['average']:.2f} | Median: {stats['median']:.2f} "
        f"| Min: {stats['min']:.0f} | Max: {stats['max']:.0f}"
    )
    print(f"Chart saved to: {chart_path}")


if __name__ == "__main__":
    main()
