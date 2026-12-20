import csv
import os
import random
import time

from src.move_ordering import checks_first, random_order
from src.puzzle_loader import load_puzzles
from src.solvers import alphabeta, minimax
from src.solvers.iddfs import iddfs
from src.solvers.minimax import SearchLimitReached

NODE_LIMIT = 1_000_000  # a search that exceeds this counts as "not solved"
OUT = "results/benchmark_results.csv"
FIELDS = ["puzzle_id", "n", "rating", "solver", "solved", "matches_lichess",
          "found_n", "nodes", "seconds", "status"]


def _plain_minimax(p):
    move, nodes = minimax.solve(p["fen"], p["n"])
    return move, (p["n"] if move is not None else None), nodes


def _alphabeta(order):
    def run(p):
        move, nodes = alphabeta.solve(p["fen"], p["n"], order=order,
                                      node_limit=NODE_LIMIT)
        return move, (p["n"] if move is not None else None), nodes
    return run


def _iddfs(order):
    def run(p):
        return iddfs(p["fen"], max_n=3, order=order, node_limit=NODE_LIMIT)
    return run


# name -> (function, highest n it is run on)
# Plain minimax is far too slow for mate in 3, so it only runs on n = 1, 2.
SOLVERS = {
    "minimax": (_plain_minimax, 2),
    "alphabeta": (_alphabeta(None), 3),
    "alphabeta_random": (_alphabeta(random_order), 3),
    "alphabeta_checks": (_alphabeta(checks_first), 3),
    "iddfs_checks": (_iddfs(checks_first), 3),
}


def run_benchmark(puzzles, out_path=OUT):
    random.seed(42)  # repeatable random ordering
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    rows = []
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for name, (run, max_n) in SOLVERS.items():
            for n in (1, 2, 3):
                subset = [p for p in puzzles if p["n"] == n]
                if n > max_n or not subset:
                    continue
                print(f"{name} | mate in {n} | {len(subset)} puzzles ...", flush=True)
                for p in subset:
                    start = time.perf_counter()
                    try:
                        move, found_n, nodes = run(p)
                        status = "ok"
                    except SearchLimitReached:
                        move, found_n, nodes, status = None, None, NODE_LIMIT, "limit"
                    seconds = time.perf_counter() - start
                    row = {
                        "puzzle_id": p["id"], "n": n, "rating": p["rating"],
                        "solver": name,
                        "solved": int(move is not None),
                        "matches_lichess": int(move is not None
                                               and move.uci() == p["solution"][0]),
                        "found_n": found_n if found_n is not None else "",
                        "nodes": nodes, "seconds": round(seconds, 4),
                        "status": status,
                    }
                    writer.writerow(row)
                    rows.append(row)
                f.flush()
    return rows


def print_summary(rows):
    print("\nsolver             | n | solved | hit limit | avg nodes | avg seconds")
    for name in SOLVERS:
        for n in (1, 2, 3):
            rs = [r for r in rows if r["solver"] == name and r["n"] == n]
            if not rs:
                continue
            solved = sum(r["solved"] for r in rs)
            limit = sum(r["status"] == "limit" for r in rs)
            nodes = sum(r["nodes"] for r in rs) // len(rs)
            secs = sum(r["seconds"] for r in rs) / len(rs)
            print(f"{name:18} | {n} | {solved:3}/{len(rs):<3}| {limit:9} | "
                  f"{nodes:9} | {secs:.4f}")


if __name__ == "__main__":
    rows = run_benchmark(load_puzzles())
    print_summary(rows)
    print("\nSaved to", OUT)