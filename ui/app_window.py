"""Main application window — board + info panel + controls."""

import tkinter as tk
from typing import Callable

from ui.board_view import BoardView


class AppWindow:
    """Top-level window containing the board and explanation panel.

    The UI knows nothing about LLMs or puzzle logic — it just
    displays state and forwards user actions via callbacks.
    """

    def __init__(
        self,
        on_move: Callable[[str], None],
        on_next_puzzle: Callable[[], None],
    ) -> None:
        self.root = tk.Tk()
        self.root.title("ChessSense — Puzzle Trainer")
        self.root.resizable(False, False)

        # Main horizontal layout
        main_frame = tk.Frame(self.root)
        main_frame.pack(padx=10, pady=10)

        # Left: chessboard
        self.board_view = BoardView(main_frame, square_size=64, on_move=on_move)
        self.board_view.pack(side=tk.LEFT)

        # Right: info panel
        right_panel = tk.Frame(main_frame, width=320)
        right_panel.pack(side=tk.LEFT, padx=(15, 0), fill=tk.BOTH)
        right_panel.pack_propagate(False)

        # Puzzle info
        self.info_label = tk.Label(
            right_panel, text="Loading puzzle...",
            font=("Arial", 11), anchor="w", justify="left",
        )
        self.info_label.pack(fill=tk.X, pady=(0, 8))

        # Status label (whose turn, result)
        self.status_label = tk.Label(
            right_panel, text="",
            font=("Arial", 12, "bold"), anchor="w",
        )
        self.status_label.pack(fill=tk.X, pady=(0, 8))

        # Explanation text area
        explanation_label = tk.Label(
            right_panel, text="Explanation:", font=("Arial", 10, "bold"), anchor="w",
        )
        explanation_label.pack(fill=tk.X)

        self.explanation_text = tk.Text(
            right_panel, wrap=tk.WORD, font=("Arial", 10),
            height=16, state=tk.DISABLED, bg="#FAFAFA",
        )
        self.explanation_text.pack(fill=tk.BOTH, expand=True, pady=(4, 8))

        # Next puzzle button
        self.next_button = tk.Button(
            right_panel, text="Next Puzzle", command=on_next_puzzle,
            font=("Arial", 11),
        )
        self.next_button.pack(fill=tk.X)

    def set_puzzle_info(self, puzzle_id: str, rating: int, themes: list[str]) -> None:
        theme_str = ", ".join(themes[:4])
        self.info_label.config(
            text=f"Puzzle {puzzle_id}  |  Rating: {rating}\nThemes: {theme_str}"
        )

    def set_status(self, text: str, color: str = "black") -> None:
        self.status_label.config(text=text, fg=color)

    def set_explanation(self, text: str) -> None:
        self.explanation_text.config(state=tk.NORMAL)
        self.explanation_text.delete("1.0", tk.END)
        self.explanation_text.insert("1.0", text)
        self.explanation_text.config(state=tk.DISABLED)

    def clear_explanation(self) -> None:
        self.set_explanation("")

    def run(self) -> None:
        self.root.mainloop()
