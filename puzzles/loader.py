"""Load and select puzzles from the Lichess puzzle CSV."""

import csv
import random
from dataclasses import dataclass
from pathlib import Path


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


def load_puzzles(
    csv_path: Path,
    rating_min: int = 800,
    rating_max: int = 1600,
    max_puzzles: int = 500,
) -> list[Puzzle]:
    """Load puzzles from CSV, filtered by rating range.

    Streams the file to avoid loading ~950MB into memory.
    Uses reservoir sampling to get a random subset without reading every line.
    """
    puzzles: list[Puzzle] = []
    count = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rating = int(row["Rating"])
            if rating < rating_min or rating > rating_max:
                continue

            puzzle = Puzzle(
                puzzle_id=row["PuzzleId"],
                fen=row["FEN"],
                moves=row["Moves"].split(),
                rating=rating,
                themes=row["Themes"].split(),
            )

            # Reservoir sampling: keep a random sample of max_puzzles
            count += 1
            if len(puzzles) < max_puzzles:
                puzzles.append(puzzle)
            else:
                idx = random.randint(0, count - 1)
                if idx < max_puzzles:
                    puzzles[idx] = puzzle

    return puzzles


def pick_random(puzzles: list[Puzzle]) -> Puzzle:
    """Pick a random puzzle from a loaded set."""
    return random.choice(puzzles)
