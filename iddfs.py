from src.solvers.dls import dls


def iddfs(fen, max_n=3, order=None, node_limit=None):
    """
    Iterative Deepening: try mate in 1, then 2, then 3...
    The first depth that succeeds is the SHORTEST mate.
    node_limit applies to each depth separately.
    Returns (move, n_found, total_nodes). move/n_found are None if nothing found.
    """
    total_nodes = 0
    for n in range(1, max_n + 1):
        move, nodes = dls(fen, 2 * n - 1, order, node_limit)
        total_nodes += nodes
        if move is not None:
            return move, n, total_nodes
    return None, None, total_nodes