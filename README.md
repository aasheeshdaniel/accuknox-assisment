# AccuKnox AI Security Engineer Trainee — Assignment Submission

**Candidate:** Aasheesh Daniel Joseph  
**Email:** aasheeshdaniel.j@gmail.com  
**GitHub:** https://github.com/aasheeshdaniel  

This repository contains the complete code, unit tests, documentation, and compiled PDF report (`Aasheesh_Daniel_Joseph_Assignment.pdf`) for Problem Statements 1, 2, and 3.

---

## Repository Structure

```text
accuknox-ai-security-assignment/
├── Aasheesh_Daniel_Joseph_Assignment.pdf   # Full formatted submission (PS1 summary, PS2, PS3)
├── README.md
├── requirements.txt
├── problem_1/
│   ├── task1_books_api.py                  # Open Library REST API -> SQLite (parameterized + idempotent)
│   ├── task2_scores_viz.py                 # REST API fetch -> validation -> stats + bar chart
│   ├── task3_csv_import.py                 # CSV -> SQLite (email validation + CSV formula injection guard)
│   ├── complex_code_links.md               # Links for Tasks 1.4 & 1.5
│   ├── sample_data/
│   │   └── users.csv                       # Sample CSV including duplicate, bad email, and formula payload
│   ├── outputs/
│   │   ├── student_scores.png              # Generated bar chart from Task 1.2
│   │   └── rejected_users.csv              # Audit log of rejected CSV rows from Task 1.3
│   └── tests/
│       └── test_problem1.py                # Automated unit tests for Tasks 1.1, 1.2, 1.3
├── problem_2/
│   ├── answers.md                          # Self-rating, LLM chatbot architecture, Vector DB analysis
│   └── llm_chatbot_architecture.png        # High-level architecture diagram
└── problem_3/
    └── proud_project.md                    # Project link + 3 lines on why it is hard
```

---

## Setup & Execution

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### Run Problem Statement 1 Scripts

```bash
# Task 1.1: Fetch books from Open Library API, store in SQLite, display rows
python problem_1/task1_books_api.py

# Task 1.2: Fetch student scores over HTTP, validate, compute average, generate bar chart
python problem_1/task2_scores_viz.py

# Task 1.3: Import users.csv into SQLite with validation & CSV formula injection filtering
python problem_1/task3_csv_import.py

# Run all unit tests
python -m unittest discover -s problem_1/tests -v
```

---

## Documented Assumptions & Security Decisions

- **Task 1.1 (Books API):** Uses the public Open Library Search API (`openlibrary.org/search.json`) with a 10-second timeout, a descriptive `User-Agent`, and an automatic local fallback dataset if the endpoint is unreachable. Database inserts use parameterized SQL (`?`) and `UNIQUE(title, author, publication_year)` with `ON CONFLICT DO NOTHING` so repeated runs remain idempotent.
- **Task 1.2 (Student Scores API):** Because no external scores API URL was provided, the script spins up a local HTTP endpoint on an ephemeral port and queries it via `requests` (and supports `--api-url <URL>` for any external API). Out-of-range (`<0` or `>100`) and null scores are logged and excluded before calculating statistics.
- **Task 1.3 (CSV Import):** Assumes `name` and `email` columns (optional `role`). Emails are lowercased and enforced as `UNIQUE`. Fields starting with `=`, `+`, `-`, or `@` are rejected as potential CSV formula injection payloads and recorded in `problem_1/outputs/rejected_users.csv` alongside invalid or duplicate rows so imports never fail silently.
