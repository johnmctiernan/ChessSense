"""Main application window — board + info panel + controls."""

import re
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
            padx=8, pady=6,
        )
        self.explanation_text.pack(fill=tk.BOTH, expand=True, pady=(4, 8))

        # Markdown-style text tags
        self.explanation_text.tag_configure("h1", font=("Arial", 13, "bold"), spacing3=4)
        self.explanation_text.tag_configure("h2", font=("Arial", 11, "bold"), spacing3=3)
        self.explanation_text.tag_configure("bold", font=("Arial", 10, "bold"))
        self.explanation_text.tag_configure("bullet", lmargin1=16, lmargin2=28)

        # Generation time label
        self.time_label = tk.Label(
            right_panel, text="",
            font=("Arial", 9), anchor="e", fg="#888888",
        )
        self.time_label.pack(fill=tk.X, pady=(0, 4))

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
        """Render text with basic markdown support (headers, bold, bullets)."""
        widget = self.explanation_text
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)

        for line in text.split("\n"):
            # Headers
            if line.startswith("## "):
                widget.insert(tk.END, line[3:] + "\n", "h2")
            elif line.startswith("# "):
                widget.insert(tk.END, line[2:] + "\n", "h1")
            # Bullet points
            elif line.strip().startswith(("- ", "* ", "• ")):
                content = re.sub(r"^\s*[-*•]\s*", "", line)
                self._insert_with_bold(widget, f"  \u2022 {content}\n", "bullet")
            # Numbered lists
            elif re.match(r"^\s*\d+[.)]\s", line):
                content = re.sub(r"^\s*\d+[.)]\s*", "", line)
                num = re.match(r"^\s*(\d+[.)])", line).group(1)
                self._insert_with_bold(widget, f"  {num} {content}\n", "bullet")
            else:
                self._insert_with_bold(widget, line + "\n")

        widget.config(state=tk.DISABLED)

    def _insert_with_bold(self, widget: tk.Text, text: str, base_tag: str = "") -> None:
        """Insert text, rendering **bold** segments with the bold tag."""
        parts = re.split(r"(\*\*.*?\*\*)", text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                tags = ("bold", base_tag) if base_tag else ("bold",)
                widget.insert(tk.END, part[2:-2], tags)
            else:
                widget.insert(tk.END, part, (base_tag,) if base_tag else ())

    def set_generation_time(self, seconds: float) -> None:
        self.time_label.config(text=f"Generated in {seconds:.1f}s")

    def clear_explanation(self) -> None:
        self.set_explanation("")
        self.time_label.config(text="")

    def run(self) -> None:
        self.root.mainloop()
