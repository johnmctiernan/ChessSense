"""Orchestrator — coordinates puzzle loading, board logic, LLM calls, and UI.

This is the only module that knows about all other modules.
It keeps them decoupled: the UI never calls LLM code directly.
"""

import threading
from pathlib import Path

import chess

from chess_logic.board import PuzzleBoard, MoveResult
from llm import client as ollama
from llm import reasoning, coaching
from puzzles.loader import Puzzle, load_puzzles, pick_random
from ui.app_window import AppWindow


class Orchestrator:
    """Main application controller."""

    def __init__(self, csv_path: Path, rating_range: tuple[int, int] = (800, 1600)) -> None:
        self.csv_path = csv_path
        self.rating_range = rating_range
        self.puzzles: list[Puzzle] = []
        self.current_puzzle: Puzzle | None = None
        self.puzzle_board: PuzzleBoard | None = None
        self.ollama_available = False

        self.window = AppWindow(
            on_move=self._on_user_move,
            on_next_puzzle=self._load_next_puzzle,
        )

    def start(self) -> None:
        """Initialize and run the application."""
        self.ollama_available = ollama.is_available()
        if self.ollama_available:
            print("[orchestrator] Ollama is running — LLM explanations enabled")
        else:
            print("[orchestrator] Ollama not detected — using placeholder explanations")

        self.window.set_status("Loading puzzles...")
        # Load puzzles in background to keep UI responsive
        self.window.root.after(100, self._load_puzzles_and_start)
        self.window.run()

    def _load_puzzles_and_start(self) -> None:
        """Load the puzzle set from CSV, then start the first puzzle."""
        min_r, max_r = self.rating_range
        self.puzzles = load_puzzles(self.csv_path, min_r, max_r, max_puzzles=500)
        print(f"[orchestrator] Loaded {len(self.puzzles)} puzzles (rating {min_r}-{max_r})")
        self._load_next_puzzle()

    def _load_next_puzzle(self) -> None:
        """Pick a random puzzle and set up the board."""
        if not self.puzzles:
            self.window.set_status("No puzzles loaded!", color="red")
            return

        puzzle = pick_random(self.puzzles)
        self.current_puzzle = puzzle

        # Create board from FEN, apply setup move
        self.puzzle_board = PuzzleBoard(puzzle.fen, puzzle.solution_moves)
        self.puzzle_board.apply_setup_move(puzzle.setup_move)

        # Flip board so player's color is at the bottom
        flipped = self.puzzle_board.player_color == chess.BLACK
        self.window.board_view.set_flipped(flipped)

        # Get the setup move as a chess.Move to highlight it
        setup_move = chess.Move.from_uci(puzzle.setup_move)
        self.window.board_view.set_board(self.puzzle_board.board, last_move=setup_move)

        color_name = "White" if self.puzzle_board.player_color == chess.WHITE else "Black"
        self.window.set_puzzle_info(puzzle.puzzle_id, puzzle.rating, puzzle.themes)
        self.window.set_status(f"Your turn ({color_name})")
        self.window.clear_explanation()

    def _on_user_move(self, uci: str) -> None:
        """Handle a move from the UI."""
        if self.puzzle_board is None or self.current_puzzle is None:
            return

        outcome = self.puzzle_board.try_move(uci)

        if outcome.result == MoveResult.ILLEGAL:
            return  # Shouldn't happen since UI filters legal moves

        if outcome.result == MoveResult.INCORRECT:
            self.window.board_view.set_board(self.puzzle_board.board)
            self.window.set_status("Incorrect — see explanation below", color="red")
            self._run_explanation(uci, outcome.correct_move or "")
            return

        if outcome.result == MoveResult.PUZZLE_SOLVED:
            last_move = chess.Move.from_uci(uci)
            self.window.board_view.set_board(self.puzzle_board.board, last_move=last_move)
            self.window.set_status("Puzzle solved!", color="green")
            return

        # CORRECT but more moves remain — show opponent's reply
        if outcome.opponent_reply:
            reply_move = chess.Move.from_uci(outcome.opponent_reply)
            self.window.board_view.set_board(self.puzzle_board.board, last_move=reply_move)

        color_name = "White" if self.puzzle_board.player_color == chess.WHITE else "Black"
        self.window.set_status(f"Correct! Continue ({color_name})...")

    def _run_explanation(self, user_move: str, correct_move: str) -> None:
        """Run the LLM explanation pipeline (or placeholder)."""
        if not self.ollama_available:
            self._show_placeholder_explanation(user_move, correct_move)
            return

        puzzle = self.current_puzzle
        assert puzzle is not None
        fen = self.puzzle_board.current_fen if self.puzzle_board else puzzle.fen
        solution_line = " ".join(puzzle.solution_moves)

        self.window.set_explanation("Generating explanation...")

        def _run() -> None:
            try:
                raw_reasoning = reasoning.analyze(
                    fen=fen,
                    correct_move=correct_move,
                    user_move=user_move,
                    solution_line=solution_line,
                )
                explanation = coaching.rewrite(raw_reasoning)
            except Exception as e:
                explanation = (
                    f"[LLM error: {e}]\n\n"
                    f"The correct move was {correct_move}.\n"
                    f"You played {user_move}."
                )

            # Update UI from main thread
            self.window.root.after(0, lambda: self.window.set_explanation(explanation))

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def _show_placeholder_explanation(self, user_move: str, correct_move: str) -> None:
        """Show a basic explanation when Ollama is not available."""
        puzzle = self.current_puzzle
        assert puzzle is not None

        themes = ", ".join(puzzle.themes)
        solution = " → ".join(puzzle.solution_moves)

        text = (
            f"You played: {user_move}\n"
            f"Correct move: {correct_move}\n\n"
            f"Full solution: {solution}\n\n"
            f"Themes: {themes}\n\n"
            f"(Start Ollama for AI-generated explanations)"
        )
        self.window.set_explanation(text)
