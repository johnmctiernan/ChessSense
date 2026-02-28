"""ChessSense — AI Chess Puzzle Trainer.

Entry point. Loads puzzles from the Lichess CSV and starts the UI.
"""

from pathlib import Path

from app.orchestrator import Orchestrator

CSV_PATH = Path(__file__).parent / "lichess_db_puzzle.csv"


def main() -> None:
    app = Orchestrator(csv_path=CSV_PATH, rating_range=(1000, 1500))
    app.start()


if __name__ == "__main__":
    main()
