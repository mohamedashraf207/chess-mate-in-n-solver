import random

import chess


def default_order(board):
    """No ordering: moves in the order python-chess generates them."""
    return list(board.legal_moves)


def random_order(board):
    """Random ordering (baseline for the experiment)."""
    moves = list(board.legal_moves)
    random.shuffle(moves)
    return moves


def checks_first(board):
    """Checks first, then captures, then promotions, then quiet moves."""
    def score(move):
        s = 0
        if board.gives_check(move):
            s += 100
        if board.is_capture(move):
            s += 10
        if move.promotion:
            s += 5
        return -s  # sorted() is ascending, so negate to put high scores first
    return sorted(board.legal_moves, key=score)


ORDERINGS = {
    "default": default_order,
    "random": random_order,
    "checks_first": checks_first,
}