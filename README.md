# ChessSense

A local-first AI chess puzzle trainer that helps you **understand why moves work**, not just memorize them.

ChessSense loads puzzles from the [Lichess puzzle dataset](https://database.lichess.org/#puzzles), lets you attempt solutions on an interactive board, and when you get it wrong, runs a two-stage LLM pipeline to generate a personalized coaching explanation — all running locally via [Ollama](https://ollama.com).

## How it works

1. A random puzzle is loaded from the Lichess CSV (filtered by rating)
2. The board displays the position after the opponent's setup move
3. You play moves by clicking — legal moves are highlighted
4. Moves are validated against the known solution sequence
5. If you deviate from the solution, an explanation pipeline runs:
   - **Reasoning model** (DeepSeek-R1) analyzes the position and explains the tactic
   - **Coach model** (Qwen3) rewrites the analysis into clear, friendly language
6. The explanation appears in the side panel

If Ollama isn't running, the app still works — it shows the correct move, full solution line, and puzzle themes as a fallback.

## Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running (optional, for AI explanations)
- Lichess puzzle CSV (`lichess_db_puzzle.csv`) in the project root
  - Download from: https://database.lichess.org/#puzzles

## Setup

```bash
# Clone the repo
git clone <your-repo-url>
cd ChessSense

# Install dependencies
pip install python-chess

# Download the Lichess puzzle database (≈950MB)
# Place lichess_db_puzzle.csv in the project root

# (Optional) Pull Ollama models for AI explanations
ollama pull deepseek-r1:8b
ollama pull qwen3:8b
```

## Running

```bash
python main.py
```

The default rating range is 1000–1500. To change it, edit the `rating_range` tuple in [main.py](main.py).

## Project structure

```
ChessSense/
├── main.py                  # Entry point
├── app/
│   └── orchestrator.py      # Coordinates puzzle flow, bridges UI ↔ LLM
├── puzzles/
│   └── loader.py            # CSV streaming, rating filtering, reservoir sampling
├── chess_logic/
│   └── board.py             # Board state, move validation, solution tracking
├── llm/
│   ├── client.py            # Ollama HTTP client
│   ├── reasoning.py         # Reasoning model prompt (DeepSeek-R1)
│   └── coaching.py          # Coaching rewrite prompt (Qwen3)
└── ui/
    ├── board_view.py        # Tkinter chessboard with click-to-move
    └── app_window.py        # Main window layout and explanation panel
```

Key design constraint: the UI never calls LLM code directly. All coordination goes through the orchestrator, so any component can be swapped independently.

## Hardware requirements

Tested with:
- 12GB VRAM
- 32GB RAM

The 8B parameter models fit comfortably in this setup. If you have less VRAM, you can swap to smaller models by editing the `MODEL` constant in [llm/reasoning.py](llm/reasoning.py) and [llm/coaching.py](llm/coaching.py).

## Future development ideas

- **Stockfish integration** — add an `/engine` module for move evaluation, refutation lines, and position scoring (architecture already supports this)
- **Spaced repetition** — track which puzzles were failed and resurface them at increasing intervals
- **Theme-based training** — filter puzzles by tactical theme (pins, forks, discovered attacks, etc.) for focused practice
- **Progress tracking** — persist solve rates, rating progression, and weak areas to a local JSON/SQLite file
- **Opening tag filtering** — use the `OpeningTags` column to train puzzles from specific openings
- **Better board UI** — piece images instead of Unicode, drag-and-drop, move animation
- **Explanation caching** — save LLM explanations to avoid regenerating for the same puzzle
- **Model experimentation** — swap in different Ollama models and compare explanation quality
