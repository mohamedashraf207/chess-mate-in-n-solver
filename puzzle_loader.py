import csv

import chess


def load_puzzles(path="data/lichess_puzzles.csv", n=None):
    """Load puzzles from the CSV. If n is given, keep only mate-in-n puzzles.

    Each puzzle is a dict:
      id        - Lichess puzzle id
      fen       - position AFTER the opponent's setup move (attacker to move)
      n         - mate in n
      solution  - list of UCI moves: attacker, defender, attacker, ...
      rating    - Lichess difficulty rating
    """
    puzzles = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            puzzle_n = int(row["N"])
            if n is not None and puzzle_n != n:
                continue

            moves = row["Moves"].split()
            board = chess.Board(row["FEN"])
            board.push_uci(moves[0])  # the opponent's last move (the gotcha)

            puzzles.append({
                "id": row["PuzzleId"],
                "fen": board.fen(),
                "n": puzzle_n,
                "solution": moves[1:],
                "rating": int(row["Rating"]),
            })
    return puzzles