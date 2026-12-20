import os

import chess
import pytest

from src.move_ordering import checks_first
from src.puzzle_loader import load_puzzles
from src.solvers import alphabeta, minimax
from src.solvers.iddfs import iddfs

# Scholar's mate: Qxf7# is mate in 1
MATE1 = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"
# Famous mate in 2: 1.Ra6! bxa6 2.b7#
MATE2 = "kbK5/pp6/1P6/8/8/8/8/R7 w - - 0 1"
# Qg6 would be stalemate, but Qg7# is a real mate in 1
STALEMATE_TRAP = "7k/8/5K2/8/8/8/8/6Q1 w - - 0 1"
START = chess.STARTING_FEN


def test_mate_in_1_move_gives_checkmate():
    move, _ = minimax.solve(MATE1, 1)
    board = chess.Board(MATE1)
    board.push(move)
    assert board.is_checkmate()


def test_stalemate_is_not_counted_as_mate():
    for solver in (minimax.solve, alphabeta.solve):
        move, _ = solver(STALEMATE_TRAP, 1)
        board = chess.Board(STALEMATE_TRAP)
        board.push(move)
        assert board.is_checkmate()  # a stalemating move would fail here


def test_no_mate_returns_none():
    move, _ = alphabeta.solve(START, 1)
    assert move is None


def test_mate_in_2_move_really_forces_mate():
    move, _ = alphabeta.solve(MATE2, 2)
    board = chess.Board(MATE2)
    board.push(move)
    assert not board.is_game_over()
    # Check with plain minimax (independent of alpha-beta):
    # EVERY defender reply must allow a mate in 1.
    for reply in list(board.legal_moves):
        board.push(reply)
        mate_move, _ = minimax.solve(board.fen(), 1)
        assert mate_move is not None
        board.pop()


def test_mate_in_2_is_not_a_mate_in_1():
    move, _ = alphabeta.solve(MATE2, 1)
    assert move is None


def test_iddfs_finds_shortest_mate():
    assert iddfs(MATE1)[1] == 1
    assert iddfs(MATE2)[1] == 2


def test_move_ordering_does_not_change_result():
    for fen, n in [(MATE1, 1), (MATE2, 2)]:
        plain, _ = alphabeta.solve(fen, n)
        ordered, _ = alphabeta.solve(fen, n, order=checks_first)
        assert (plain is None) == (ordered is None)


def test_alphabeta_uses_fewer_nodes_than_minimax():
    _, nodes_minimax = minimax.solve(MATE2, 2)
    _, nodes_alphabeta = alphabeta.solve(MATE2, 2)
    assert nodes_alphabeta < nodes_minimax


@pytest.mark.skipif(not os.path.exists("data/lichess_puzzles.csv"),
                    reason="puzzle CSV not found")
def test_all_solvers_agree_on_real_puzzles():
    for n in (1, 2):
        for p in load_puzzles(n=n)[:15]:
            m1, _ = minimax.solve(p["fen"], n)
            m2, _ = alphabeta.solve(p["fen"], n)
            m3, _ = alphabeta.solve(p["fen"], n, order=checks_first)
            assert m1 is not None and m2 is not None and m3 is not None