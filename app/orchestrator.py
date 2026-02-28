"""Orchestrator — coordinates puzzle loading, board logic, LLM calls, and UI.

This is the only module that knows about all other modules.
It keeps them decoupled: the UI never calls LLM code directly.
"""

import threading
import time
from pathlib import Path

import chess

from chess_logic.board import PuzzleBoard, MoveResult
from llm import client as ollama
from llm import reasoning, coaching
from puzzles.loader import Puzzle, load_batch
from ui.app_window import AppWindow


class Orchestrator:
    """Main application controller."""

    def __init__(self, csv_path: Path, rating_range: tuple[int, int] = (800, 1600)) -> None:
        self.csv_path = csv_path
        self.rating_range = rating_range
        self.puzzles: list[Puzzle] = []
        self.puzzle_index: int = 0
        self._seen_ids: set[str] = set()
        self.current_puzzle: Puzzle | None = None
        self.puzzle_board: PuzzleBoard | None = None
        self.ollama_available = False
        self._prefetch_lock = threading.Lock()
        self._prefetching = False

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
        """Load the first batch of puzzles from CSV."""
        min_r, max_r = self.rating_range
        self.puzzles = load_batch(self.csv_path, min_r, max_r, exclude_ids=self._seen_ids)
        self._mark_seen(self.puzzles)
        self.puzzle_index = 0
        print(f"[orchestrator] Loaded {len(self.puzzles)} puzzles (rating {min_r}-{max_r})")
        self._load_next_puzzle()

    def _mark_seen(self, puzzles: list[Puzzle]) -> None:
        """Record puzzle IDs so they aren't loaded again."""
        for p in puzzles:
            self._seen_ids.add(p.puzzle_id)

    def _prefetch_batch(self) -> None:
        """Load the next batch of puzzles in a background thread."""
        with self._prefetch_lock:
            if self._prefetching:
                return
            self._prefetching = True

        def _fetch() -> None:
            min_r, max_r = self.rating_range
            new_batch = load_batch(self.csv_path, min_r, max_r, exclude_ids=self._seen_ids)
            self._mark_seen(new_batch)
            with self._prefetch_lock:
                # Discard already-used puzzles, keep only unplayed + new
                self.puzzles = self.puzzles[self.puzzle_index:] + new_batch
                self.puzzle_index = 0
                self._prefetching = False
            print(f"[orchestrator] Prefetched {len(new_batch)} more puzzles "
                  f"({len(self._seen_ids)} total seen)")

        thread = threading.Thread(target=_fetch, daemon=True)
        thread.start()

    def _load_next_puzzle(self) -> None:
        """Take the next puzzle from the batch and set up the board."""
        if not self.puzzles:
            self.window.set_status("No puzzles loaded!", color="red")
            return

        # If we've used all puzzles, load synchronously
        if self.puzzle_index >= len(self.puzzles):
            min_r, max_r = self.rating_range
            self.puzzles = load_batch(self.csv_path, min_r, max_r, exclude_ids=self._seen_ids)
            self._mark_seen(self.puzzles)
            self.puzzle_index = 0

        puzzle = self.puzzles[self.puzzle_index]
        self.puzzle_index += 1

        # Prefetch next batch when we're 2 puzzles from the end
        remaining = len(self.puzzles) - self.puzzle_index
        if remaining <= 2:
            self._prefetch_batch()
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

    @staticmethod
    def _uci_to_san(board: chess.Board, uci: str) -> str:
        """Convert a UCI move string to SAN notation."""
        move = chess.Move.from_uci(uci)
        return board.san(move)

    @staticmethod
    def _solution_to_san(fen: str, setup_move: str, solution_moves: list[str]) -> str:
        """Convert the full solution line from UCI to SAN."""
        board = chess.Board(fen)
        board.push(chess.Move.from_uci(setup_move))
        san_moves = []
        for uci in solution_moves:
            move = chess.Move.from_uci(uci)
            san_moves.append(board.san(move))
            board.push(move)
        return " ".join(san_moves)

    def _run_explanation(self, user_move: str, correct_move: str) -> None:
        """Run the LLM explanation pipeline (or placeholder)."""
        if not self.ollama_available:
            self._show_placeholder_explanation(user_move, correct_move)
            return

        puzzle = self.current_puzzle
        assert puzzle is not None
        board = self.puzzle_board.board if self.puzzle_board else chess.Board(puzzle.fen)
        fen = board.fen()

        # Convert UCI to SAN so the model knows which pieces are involved
        correct_san = self._uci_to_san(board, correct_move)
        user_san = self._uci_to_san(board, user_move)
        solution_san = self._solution_to_san(puzzle.fen, puzzle.setup_move, puzzle.solution_moves)

        correct_from = chess.square_name(chess.Move.from_uci(correct_move).from_square)
        correct_to = chess.square_name(chess.Move.from_uci(correct_move).to_square)
        user_from = chess.square_name(chess.Move.from_uci(user_move).from_square)
        user_to = chess.square_name(chess.Move.from_uci(user_move).to_square)

        self.window.set_explanation("Generating explanation...")

        def _run() -> None:
            start_time = time.time()
            try:
                raw_reasoning = reasoning.analyze(
                    fen=fen,
                    correct_move_san=correct_san,
                    correct_move_from=correct_from,
                    correct_move_to=correct_to,
                    user_move_san=user_san,
                    user_move_from=user_from,
                    user_move_to=user_to,
                    solution_line_san=solution_san,
                )
                explanation = coaching.rewrite(
                    raw_reasoning,
                    correct_move_san=correct_san,
                    user_move_san=user_san,
                )
            except Exception as e:
                explanation = (
                    f"[LLM error: {e}]\n\n"
                    f"The correct move was {correct_san}.\n"
                    f"You played {user_san}."
                )

            elapsed = time.time() - start_time

            def _update() -> None:
                self.window.set_explanation(explanation)
                self.window.set_generation_time(elapsed)

            self.window.root.after(0, _update)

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
