"""Tkinter chessboard widget with click-to-move interaction."""

import tkinter as tk
from typing import Callable

import chess

# Unicode chess pieces
PIECE_UNICODE = {
    "P": "\u2659", "N": "\u2658", "B": "\u2657", "R": "\u2656", "Q": "\u2655", "K": "\u2654",
    "p": "\u265F", "n": "\u265E", "b": "\u265D", "r": "\u265C", "q": "\u265B", "k": "\u265A",
}

LIGHT_SQUARE = "#F0D9B5"
DARK_SQUARE = "#B58863"
HIGHLIGHT_COLOR = "#7FC97F"
LAST_MOVE_LIGHT = "#CDD16A"
LAST_MOVE_DARK = "#AAA23A"


class BoardView(tk.Canvas):
    """Interactive chessboard rendered on a Tkinter Canvas.

    Calls on_move_callback(uci_string) when the user completes a move.
    """

    def __init__(
        self,
        parent: tk.Widget,
        square_size: int = 64,
        on_move: Callable[[str], None] | None = None,
        flipped: bool = False,
    ) -> None:
        self.square_size = square_size
        self.board_px = square_size * 8
        super().__init__(parent, width=self.board_px, height=self.board_px)

        self.on_move = on_move
        self.flipped = flipped
        self.board: chess.Board | None = None

        self.selected_square: int | None = None
        self.legal_targets: list[int] = []
        self.last_move: chess.Move | None = None

        self.bind("<Button-1>", self._on_click)

    def set_board(self, board: chess.Board, last_move: chess.Move | None = None) -> None:
        """Update the displayed position."""
        self.board = board
        self.last_move = last_move
        self.selected_square = None
        self.legal_targets = []
        self._draw()

    def set_flipped(self, flipped: bool) -> None:
        self.flipped = flipped
        self._draw()

    def _square_to_coords(self, square: int) -> tuple[int, int]:
        """Convert chess square index to canvas pixel coordinates (top-left)."""
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        if self.flipped:
            col = 7 - file
            row = rank
        else:
            col = file
            row = 7 - rank
        return col * self.square_size, row * self.square_size

    def _coords_to_square(self, x: int, y: int) -> int:
        """Convert canvas pixel coordinates to chess square index."""
        col = x // self.square_size
        row = y // self.square_size
        if self.flipped:
            file = 7 - col
            rank = row
        else:
            file = col
            rank = 7 - row
        return chess.square(file, rank)

    def _draw(self) -> None:
        """Redraw the entire board."""
        self.delete("all")
        if self.board is None:
            return

        sz = self.square_size

        # Squares with last-move highlight
        last_from = self.last_move.from_square if self.last_move else None
        last_to = self.last_move.to_square if self.last_move else None

        for square in chess.SQUARES:
            x, y = self._square_to_coords(square)
            is_light = (chess.square_file(square) + chess.square_rank(square)) % 2 == 1

            if square == self.selected_square:
                color = HIGHLIGHT_COLOR
            elif square in self.legal_targets:
                color = HIGHLIGHT_COLOR
            elif square in (last_from, last_to):
                color = LAST_MOVE_LIGHT if is_light else LAST_MOVE_DARK
            else:
                color = LIGHT_SQUARE if is_light else DARK_SQUARE

            self.create_rectangle(x, y, x + sz, y + sz, fill=color, outline="")

            piece = self.board.piece_at(square)
            if piece:
                symbol = PIECE_UNICODE.get(piece.symbol(), "?")
                self.create_text(
                    x + sz // 2, y + sz // 2,
                    text=symbol,
                    font=("Arial", int(sz * 0.6)),
                    anchor="center",
                )

        # Draw legal move dots for selected piece
        for sq in self.legal_targets:
            x, y = self._square_to_coords(sq)
            cx, cy = x + sz // 2, y + sz // 2
            r = sz // 6
            piece_on_target = self.board.piece_at(sq)
            if piece_on_target:
                # Draw ring for capture
                self.create_oval(
                    cx - sz // 2 + 3, cy - sz // 2 + 3,
                    cx + sz // 2 - 3, cy + sz // 2 - 3,
                    outline="#444444", width=3,
                )
            else:
                # Draw dot for quiet move
                self.create_oval(
                    cx - r, cy - r, cx + r, cy + r,
                    fill="#444444", outline="",
                )

    def _on_click(self, event: tk.Event) -> None:
        """Handle click: select piece or make move."""
        if self.board is None:
            return

        square = self._coords_to_square(event.x, event.y)

        if self.selected_square is not None:
            if square in self.legal_targets:
                # Complete the move
                move = chess.Move(self.selected_square, square)

                # Check for pawn promotion
                piece = self.board.piece_at(self.selected_square)
                if piece and piece.piece_type == chess.PAWN:
                    target_rank = chess.square_rank(square)
                    if target_rank in (0, 7):
                        move = chess.Move(self.selected_square, square, promotion=chess.QUEEN)

                if self.on_move:
                    self.on_move(move.uci())
                self.selected_square = None
                self.legal_targets = []
                return

            # Clicked elsewhere — deselect
            self.selected_square = None
            self.legal_targets = []

        # Try to select a piece
        piece = self.board.piece_at(square)
        if piece and piece.color == self.board.turn:
            self.selected_square = square
            self.legal_targets = [
                m.to_square for m in self.board.legal_moves
                if m.from_square == square
            ]

        self._draw()
