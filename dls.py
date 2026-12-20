from src.solvers.alphabeta import search_root


def dls(fen, plies, order=None, node_limit=None):
    """
    Depth-Limited Search: look for a forced mate using at most `plies` plies.
    Returns (move or None, nodes). A mate in n needs plies = 2n - 1.
    """
    return search_root(fen, plies, order, node_limit)