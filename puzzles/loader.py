"""Load and select puzzles from the Lichess puzzle CSV."""

import csv
import io
import os
import random
from dataclasses import dataclass
from pathlib import Path

BATCH_SIZE = 10


@dataclass
class Puzzle:
    """A single chess puzzle from the Lichess dataset."""
    puzzle_id: str
    fen: str
    moves: list[str]  # UCI moves: first is setup, rest are solution
    rating: int
    themes: list[str]

    @property
    def setup_move(self) -> str:
        """The opponent's move that creates the puzzle position."""
        return self.moves[0]

    @property
    def solution_moves(self) -> list[str]:
        """The correct continuation after the setup move."""
        return self.moves[1:]


def _read_header(csv_path: Path) -> list[str]:
    """Read just the CSV header row."""
    with open(csv_path, encoding="utf-8") as f:
        reader = csv.reader(f)
        return next(reader)


def _parse_row(header: list[str], line: str) -> dict[str, str] | None:
    """Parse a single CSV line into a dict using the header."""
    rows = list(csv.reader(io.StringIO(line)))
    if not rows or len(rows[0]) != len(header):
        return None
    return dict(zip(header, rows[0]))


def load_batch(
    csv_path: Path,
    rating_min: int = 800,
    rating_max: int = 1600,
    count: int = BATCH_SIZE,
    exclude_ids: set[str] | None = None,
) -> list[Puzzle]:
    """Load a small batch of puzzles by seeking to a random file position.

    Instead of scanning the entire 950MB file, jumps to a random offset
    and reads forward until enough matching puzzles are found.
    Falls back to reading from the start if the random seek doesn't
    yield enough results. Skips any puzzle IDs in exclude_ids.
    """
    file_size = os.path.getsize(csv_path)
    header = _read_header(csv_path)
    skip = exclude_ids or set()
    puzzles: list[Puzzle] = []

    # Try from a random position first
    max_offset = max(0, file_size - 100_000)  # Leave room at the end
    if max_offset > 0:
        start = random.randint(0, max_offset)
        puzzles = _scan_from_offset(
            csv_path, header, start, rating_min, rating_max, count, skip,
        )

    # If we didn't find enough, scan from the beginning
    if len(puzzles) < count:
        puzzles = _scan_from_offset(
            csv_path, header, 0, rating_min, rating_max, count, skip,
        )

    return puzzles


def _scan_from_offset(
    csv_path: Path,
    header: list[str],
    offset: int,
    rating_min: int,
    rating_max: int,
    count: int,
    exclude_ids: set[str],
) -> list[Puzzle]:
    """Read puzzles from a byte offset in the file."""
    puzzles: list[Puzzle] = []

    with open(csv_path, encoding="utf-8") as f:
        if offset > 0:
            f.seek(offset)
            f.readline()  # Discard partial line after seek

        for line in f:
            row = _parse_row(header, line)
            if row is None:
                continue

            try:
                rating = int(row["Rating"])
            except (KeyError, ValueError):
                continue

            if rating < rating_min or rating > rating_max:
                continue

            puzzle_id = row["PuzzleId"]
            if puzzle_id in exclude_ids:
                continue

            puzzles.append(Puzzle(
                puzzle_id=puzzle_id,
                fen=row["FEN"],
                moves=row["Moves"].split(),
                rating=rating,
                themes=row["Themes"].split(),
            ))

            if len(puzzles) >= count:
                break

    return puzzles
