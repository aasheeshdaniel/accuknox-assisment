import csv
from contextlib import closing
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import task1_books_api as t1
import task2_scores_viz as t2
import task3_csv_import as t3


class TestProblemStatement1(unittest.TestCase):
    def test_task1_idempotent_and_sql_injection_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test_books.db"
            sample = [
                {"title": "Clean Book", "author": "Author A", "publication_year": 2022},
                {"title": "Malicious'); DROP TABLE books; --", "author": "Attacker", "publication_year": 2025},
            ]

            with closing(sqlite3.connect(db_path)) as conn:
                t1.init_db(conn)
                first_insert = t1.store_books(conn, sample)
                second_insert = t1.store_books(conn, sample)
                rows = t1.get_all_books(conn)

            self.assertEqual(first_insert, 2)
            self.assertEqual(second_insert, 0)
            self.assertEqual(len(rows), 2)

    def test_task2_validation_and_chart_generation(self) -> None:
        records = [
            {"name": "A", "score": 80},
            {"name": "B", "score": 100},
            {"name": "BadHigh", "score": 120},
            {"name": "BadNull", "score": None},
            {"name": "", "score": 70},
        ]
        valid, skipped = t2.validate_scores(records)
        self.assertEqual(len(valid), 2)
        self.assertEqual(len(skipped), 3)

        stats = t2.compute_stats(valid)
        self.assertEqual(stats["average"], 90.0)

        with tempfile.TemporaryDirectory() as tmp:
            chart_file = Path(tmp) / "scores.png"
            t2.plot_scores(valid, stats["average"], chart_file)
            self.assertTrue(chart_file.exists())
            self.assertGreater(chart_file.stat().st_size, 1000)

    def test_task3_csv_validation_and_formula_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_file = tmp_path / "users.csv"
            db_file = tmp_path / "users.db"
            rej_file = tmp_path / "rejected.csv"

            csv_file.write_text(
                "name,email,role\n"
                "Alice,Alice@Example.com,admin\n"
                "Alice Dup,alice@example.com,user\n"
                "Bob,bad-email,user\n"
                "=HYPERLINK(\"http://evil\"),evil@example.com,user\n",
                encoding="utf-8",
            )

            summary = t3.import_csv_to_sqlite(csv_file, db_file, rej_file)
            self.assertEqual(summary["inserted"], 1)
            self.assertEqual(summary["rejected"], 3)
            self.assertEqual(summary["total_in_db"], 1)

            with rej_file.open("r", encoding="utf-8") as f:
                reasons = {row["reason"] for row in csv.DictReader(f)}
            self.assertEqual(
                reasons,
                {"duplicate_email", "invalid_email", "potential_csv_formula_injection"},
            )


if __name__ == "__main__":
    unittest.main()
