import chess


class SearchLimitReached(Exception):
    """Raised when a search visits more positions than its node limit."""


class Stats:
    """Counts how many positions the search visits (needed for the report)."""
    def __init__(self, limit=None):
        self.nodes = 0
        self.limit = limit  # None = no limit


def minimax(board, depth, maximizing, stats):
    """
    Returns 1 if the attacker can force checkmate within `depth` plies, else 0.
    maximizing=True  -> attacker to move (MAX)
    maximizing=False -> defender to move (MIN)
    """
    stats.nodes += 1

    # 1. Terminal checks
    if board.is_checkmate():
        # The side to move has been mated.
        # Defender mated -> attacker wins (1). Attacker mated -> attacker loses (0).
        return 0 if maximizing else 1
    if board.is_game_over():
        return 0  # stalemate, insufficient material, etc.: no win
    if depth == 0:
        return 0  # out of plies, no mate found

    # 2. Recursive step
    if maximizing:
        best = 0
        for move in list(board.legal_moves):
            board.push(move)
            best = max(best, minimax(board, depth - 1, False, stats))
            board.pop()
        return best
    else:
        best = 1
        for move in list(board.legal_moves):
            board.push(move)
            best = min(best, minimax(board, depth - 1, True, stats))
            board.pop()
        return best


def solve(fen, n):
    """Find the first attacker move that forces mate in n. Returns (move, nodes)."""
    board = chess.Board(fen)
    stats = Stats()
    depth = 2 * n - 1  # mate in n = 2n-1 plies
    best_move = None

    for move in list(board.legal_moves):
        board.push(move)
        value = minimax(board, depth - 1, False, stats)
        board.pop()
        if value == 1 and best_move is None:
            best_move = move  # keep exploring: plain Minimax never stops early

    return best_move, stats.nodes