import chess

from src.solvers.minimax import SearchLimitReached, Stats


def _moves(board, order):
    """Legal moves, optionally sorted by a move-ordering function."""
    return order(board) if order else list(board.legal_moves)


def alphabeta(board, depth, maximizing, stats, order=None):
    """
    Same result as minimax, but stops early (cutoffs):
      - attacker (MAX): stop at the first move that forces mate
      - defender (MIN): stop at the first reply that escapes mate
    Raises SearchLimitReached if stats.limit positions are exceeded.
    """
    stats.nodes += 1
    if stats.limit is not None and stats.nodes > stats.limit:
        raise SearchLimitReached

    if board.is_checkmate():
        return 0 if maximizing else 1
    if board.is_game_over():
        return 0
    if depth == 0:
        return 0

    if maximizing:
        for move in _moves(board, order):
            board.push(move)
            value = alphabeta(board, depth - 1, False, stats, order)
            board.pop()
            if value == 1:
                return 1  # cutoff: found a winning move
        return 0
    else:
        for move in _moves(board, order):
            board.push(move)
            value = alphabeta(board, depth - 1, True, stats, order)
            board.pop()
            if value == 0:
                return 0  # cutoff: defender found an escape
        return 1


def search_root(fen, plies, order=None, node_limit=None):
    """Search `plies` plies deep. Returns (first winning move or None, nodes)."""
    board = chess.Board(fen)
    stats = Stats(node_limit)
    for move in _moves(board, order):
        board.push(move)
        value = alphabeta(board, plies - 1, False, stats, order)
        board.pop()
        if value == 1:
            return move, stats.nodes
    return None, stats.nodes


def solve(fen, n, order=None, node_limit=None):
    """Find a forced mate in n (2n-1 plies)."""
    return search_root(fen, 2 * n - 1, order, node_limit)