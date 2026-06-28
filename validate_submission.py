#!/usr/bin/env python3
"""Validate the Redrob ranking submission CSV."""

import csv
import re
import sys
from pathlib import Path

REQUIRED_HEADER = ["candidate_id", "rank", "score", "reasoning"]
CANDIDATE_ID_PATTERN = re.compile(r"^CAND_[0-9]{7}$")
EXPECTED_DATA_ROWS = 100


def validate_submission(csv_path):
    errors = []
    path = Path(csv_path)

    if path.suffix.lower() != ".csv":
        errors.append("Filename must use a .csv extension.")

    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            try:
                header = next(reader)
            except StopIteration:
                return ["CSV is empty; row 1 must be the header row."]

            if header != REQUIRED_HEADER:
                errors.append(
                    "Header must be exactly: " + ",".join(REQUIRED_HEADER)
                )

            rows = [row for row in reader if any(cell.strip() for cell in row)]
    except UnicodeDecodeError:
        return ["CSV must be UTF-8 encoded."]
    except OSError as exc:
        return [f"Cannot read file: {exc}"]

    if len(rows) != EXPECTED_DATA_ROWS:
        errors.append(f"Expected exactly 100 data rows; found {len(rows)}.")

    seen_ids = set()
    seen_ranks = set()
    by_rank = []

    for idx, cells in enumerate(rows, start=2):
        if len(cells) != len(REQUIRED_HEADER):
            errors.append(f"Row {idx}: expected 4 columns, found {len(cells)}.")
            continue

        candidate_id, rank_text, score_text, reasoning = cells
        candidate_id = candidate_id.strip()
        rank_text = rank_text.strip()
        score_text = score_text.strip()

        if not CANDIDATE_ID_PATTERN.match(candidate_id):
            errors.append(f"Row {idx}: invalid candidate_id '{candidate_id}'.")
        elif candidate_id in seen_ids:
            errors.append(f"Row {idx}: duplicate candidate_id '{candidate_id}'.")
        seen_ids.add(candidate_id)

        try:
            rank = int(rank_text)
            if str(rank) != rank_text or not 1 <= rank <= 100:
                raise ValueError
        except ValueError:
            errors.append(f"Row {idx}: rank must be an integer from 1 to 100.")
            rank = None

        if rank is not None:
            if rank in seen_ranks:
                errors.append(f"Row {idx}: duplicate rank {rank}.")
            seen_ranks.add(rank)

        try:
            score = float(score_text)
        except ValueError:
            errors.append(f"Row {idx}: score must be a float.")
            score = None

        if not reasoning.strip():
            errors.append(f"Row {idx}: reasoning must not be empty.")

        if rank is not None and score is not None:
            by_rank.append((rank, score, candidate_id))

    missing_ranks = sorted(set(range(1, 101)) - seen_ranks)
    if missing_ranks:
        errors.append(f"Missing ranks: {missing_ranks}")

    by_rank.sort()
    for left, right in zip(by_rank, by_rank[1:]):
        rank_a, score_a, candidate_a = left
        rank_b, score_b, candidate_b = right
        if score_a < score_b:
            errors.append(
                f"Scores must be non-increasing: rank {rank_a} < rank {rank_b}."
            )
        if score_a == score_b and candidate_a > candidate_b:
            errors.append(
                f"Tie at ranks {rank_a}/{rank_b} must sort candidate_id ascending."
            )

    return errors


def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_submission.py <submission.csv>")
        raise SystemExit(1)

    errors = validate_submission(sys.argv[1])
    if errors:
        print(f"Validation failed ({len(errors)} issue(s)):")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print("Submission is valid.")


if __name__ == "__main__":
    main()
