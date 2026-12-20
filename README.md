# Chess mate-in-N solver

A solver for chess "mate in N" puzzles. Given a position and a number N, it finds the first move of a forced checkmate in at most N moves, or reports that none exists. It is built with Minimax, alpha-beta pruning, depth-limited search and iterative deepening, and it includes a benchmark, result graphs, tests and a dark-mode Tkinter GUI.

This is a university AI project (Menoufia National University).

## What it does

A mate in N takes 2N-1 plies (half-moves). The attacker needs one winning move at each of their turns, and the defender must lose against every reply. Each position has one of two values:

- 1: the defender is checkmated (the attacker wins)
- 0: anything else (stalemate, other draws, or no mate within the depth limit)

Because there are only two values, no chess evaluation heuristic is needed and the answer is exact.

## Algorithms

| Algorithm | File | Role |
| --- | --- | --- |
| Minimax | `src/solvers/minimax.py` | Baseline: searches every move for both sides |
| Alpha-beta pruning | `src/solvers/alphabeta.py` | Same answer, stops early: the attacker at its first winning move, the defender at its first escape |
| Depth-limited search | `src/solvers/dls.py` | Caps the search at a given number of plies (2N-1 for a mate in N) |
| Iterative deepening | `src/solvers/iddfs.py` | Tries mate in 1, 2, 3 in turn, so the first success is the shortest mate |
| Move ordering | `src/move_ordering.py` | Default, random, and checks-first (checks, then captures, then promotions) |

The `python-chess` library provides the chess rules (legal moves, push/pop, checkmate and stalemate detection). The search algorithms are written from scratch.

## Results

Average over 100 Lichess puzzles per level. Every solver solved all 100 puzzles at every level it ran, and none reached the 1,000,000-node limit.

| Solver | Mate in | Average nodes | Average seconds |
| --- | --- | --- | --- |
| Minimax | 1 | 35 | 0.0007 |
| Minimax | 2 | 35,891 | 0.5694 |
| Alpha-beta | 1 | 14 | 0.0004 |
| Alpha-beta | 2 | 368 | 0.0064 |
| Alpha-beta | 3 | 16,866 | 0.2880 |
| Alpha-beta, random order | 3 | 21,783 | 0.3895 |
| Alpha-beta, checks first | 2 | 24 | 0.0012 |
| Alpha-beta, checks first | 3 | 240 | 0.0119 |
| Iterative deepening, checks first | 3 | 672 | 0.0296 |

- Alpha-beta searches about 98 times fewer nodes than Minimax on mate in 2.
- Checks-first ordering searches about 15 times fewer nodes on mate in 2 and about 70 times fewer on mate in 3 than the default order.
- Iterative deepening costs about 2.4 to 2.8 times more nodes than a search that is told N, but it finds N itself and returns the shortest mate.

The full per-puzzle results are in `results/benchmark_results.csv`, and the charts are in `results/graphs/`.

## Installation

Requires Python 3.10 or newer (Tkinter is included with the standard Windows and macOS installers).

```
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS and Linux
pip install -r requirements.txt
```

## Usage

Run all commands from the project root.

| Goal | Command |
| --- | --- |
| Open the GUI | `python main.py` |
| Run the tests | `python -m pytest -q tests` |
| Run the benchmark | `python -m src.benchmark` |
| Draw the graphs | `python -m src.graphs` |

### The GUI

Choose the mate length (1, 2 or 3), browse puzzles, pick a solver and press Solve. The side panel shows the mate found, the number of positions searched, the time, and whether the first move matches the Lichess solution. Step through the mating line with the buttons or the Left and Right arrow keys, or press Play. At each defender turn the line shows the reply that delays the mate longest.

Plain Minimax is disabled for mate in 3, because it is too slow.

## Project structure

```
chess-mate-in-n-solver/
├── data/
│   └── lichess_puzzles.csv        300 sampled puzzles (100 each of mate in 1, 2, 3)
├── src/
│   ├── puzzle_loader.py           reads the CSV and fixes the Lichess start position
│   ├── move_ordering.py           default, random and checks-first ordering
│   ├── benchmark.py               runs every solver and writes the results CSV
│   ├── graphs.py                  draws the result charts
│   ├── ui.py                      Tkinter GUI
│   └── solvers/
│       ├── minimax.py
│       ├── alphabeta.py
│       ├── dls.py
│       └── iddfs.py
├── tests/
│   └── test_solvers.py            nine pytest checks
├── results/
│   ├── benchmark_results.csv
│   └── graphs/
├── main.py                        starts the GUI
└── requirements.txt
```

## Tests

`tests/test_solvers.py` contains nine checks, including a stalemate trap (a move that stalemates the defender must not count as a win), a check that every defender reply to a mate-in-2 first move allows a mate in 1, a check that iterative deepening returns the shortest mate, and a check that alpha-beta searches fewer nodes than Minimax.

## Data

The puzzles come from the [Lichess puzzle database](https://database.lichess.org/#puzzles), released under CC0. The included CSV holds 100 random puzzles each for the mateIn1, mateIn2 and mateIn3 themes, sampled with seed 42.

In the Lichess data the FEN is the position before the opponent's last move, and the first move in the solution is that move. The loader plays it before passing the position to the solver.

## Limitations

- Only mate in 1, 2 and 3 were benchmarked, on 100 puzzles each.
- The search is plain Python, so deeper mates get slow, and the GUI window freezes briefly while it searches.
- The solver returns the first winning move in its move order. Lichess may list a different, equally correct first move.
- Checks-first ordering is a heuristic. It is much faster on average and can lose on a single position.
- There is no transposition table.

## Possible future work

- A genetic algorithm that evolves the move-ordering weights.
- A transposition table.
- Running the search in a background thread.
- Mate in 4 and a larger puzzle sample.