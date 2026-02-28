"""Board state management and solution tracking."""

from dataclasses import dataclass, field
from enum import Enum, auto

import chess


class MoveResult(Enum):
    CORRECT = auto()       # Move matches solution
    INCORRECT = auto()     # Legal move but wrong
    ILLEGAL = auto()       # Not a legal move
    PUZZLE_SOLVED = auto() # Final solution move played


@dataclass
class MoveOutcome:
    """Result of attempting a move."""
    result: MoveResult
    correct_move: str | None = None  # UCI string of the correct move (on failure)
    opponent_reply: str | None = None  # UCI string of opponent's auto-reply (on success)


class PuzzleBoard:
    """Manages board state for a single puzzle attempt.

    Tracks the player's position in the solution sequence
    and validates moves against the known correct line.
    """

    def __init__(self, fen: str, solution_moves: list[str]) -> None:
        self.board = chess.Board(fen)
        self.solution_moves = solution_moves
        self.move_index = 0  # Next expected player move index in solution
        self.player_color = self.board.turn  # Player moves first after setup

    @property
    def is_solved(self) -> bool:
        return self.move_index >= len(self.solution_moves)

    @property
    def current_fen(self) -> str:
        return self.board.fen()

    def apply_setup_move(self, uci: str) -> None:
        """Apply the opponent's setup move that creates the puzzle."""
        move = chess.Move.from_uci(uci)
        self.board.push(move)
        self.player_color = self.board.turn

    def try_move(self, uci: str) -> MoveOutcome:
        """Validate a user move against the solution.

        Returns MoveOutcome indicating what happened.
        """
        try:
            move = chess.Move.from_uci(uci)
        except ValueError:
            return MoveOutcome(result=MoveResult.ILLEGAL)

        if move not in self.board.legal_moves:
            return MoveOutcome(result=MoveResult.ILLEGAL)

        expected_uci = self.solution_moves[self.move_index]
        if uci != expected_uci:
            return MoveOutcome(
                result=MoveResult.INCORRECT,
                correct_move=expected_uci,
            )

        # Correct move — apply it
        self.board.push(move)
        self.move_index += 1

        # Check if puzzle is now solved
        if self.move_index >= len(self.solution_moves):
            return MoveOutcome(result=MoveResult.PUZZLE_SOLVED)

        # Apply opponent's reply from solution
        opponent_uci = self.solution_moves[self.move_index]
        opponent_move = chess.Move.from_uci(opponent_uci)
        self.board.push(opponent_move)
        self.move_index += 1

        # Check again after opponent reply
        if self.move_index >= len(self.solution_moves):
            return MoveOutcome(
                result=MoveResult.PUZZLE_SOLVED,
                opponent_reply=opponent_uci,
            )

        return MoveOutcome(result=MoveResult.CORRECT, opponent_reply=opponent_uci)

    def legal_moves_for_square(self, square: int) -> list[chess.Move]:
        """Get all legal moves originating from a square."""
        return [m for m in self.board.legal_moves if m.from_square == square]
