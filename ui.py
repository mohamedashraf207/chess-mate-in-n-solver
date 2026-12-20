"""Tkinter viewer for the mate-in-N solver.

Run from the project root:   python main.py
Pick a mate-in-N puzzle, pick a solver, press Solve, then step through the
mating line with the buttons or the Left / Right arrow keys.
"""
import random
import sys
import time
import tkinter as tk
from tkinter import messagebox, ttk

import chess

from src.move_ordering import checks_first
from src.puzzle_loader import load_puzzles
from src.solvers import alphabeta, minimax
from src.solvers.iddfs import iddfs
from src.solvers.minimax import SearchLimitReached

NODE_LIMIT = 1_000_000  # a search that exceeds this counts as "no mate found"

SOLVERS = {
    "Alpha-beta + checks first": "alphabeta_checks",
    "Alpha-beta, default order": "alphabeta",
    "Iterative deepening + checks first": "iddfs_checks",
    "Minimax (mate in 1 and 2 only)": "minimax",
}


# ---------------------------------------------------------------- solving (no GUI code)

def solve_puzzle(fen, n, solver):
    """Run one solver on one puzzle.

    Returns a dict: move, found_n, nodes, seconds, status
    where status is "ok", "no mate", "limit" or "too slow".
    """
    start = time.perf_counter()
    move, found_n, nodes, status = None, None, 0, "ok"
    try:
        if solver == "minimax":
            if n > 2:
                return dict(move=None, found_n=None, nodes=0, seconds=0.0,
                            status="too slow")
            move, nodes = minimax.solve(fen, n)
            found_n = n if move is not None else None
        elif solver == "alphabeta":
            move, nodes = alphabeta.solve(fen, n, node_limit=NODE_LIMIT)
            found_n = n if move is not None else None
        elif solver == "alphabeta_checks":
            move, nodes = alphabeta.solve(fen, n, order=checks_first,
                                          node_limit=NODE_LIMIT)
            found_n = n if move is not None else None
        else:  # iterative deepening: not told n
            move, found_n, nodes = iddfs(fen, max_n=3, order=checks_first,
                                         node_limit=NODE_LIMIT)
    except SearchLimitReached:
        status, nodes = "limit", NODE_LIMIT
    if status == "ok" and move is None:
        status = "no mate"
    return dict(move=move, found_n=found_n, nodes=nodes,
                seconds=time.perf_counter() - start, status=status)


def mating_line(fen, first_move):
    """The full forced line: the attacker's first move, then the defender's most
    stubborn reply (the one that delays mate longest) and the attacker's mating
    answer, until checkmate. Returns a list of moves."""
    board = chess.Board(fen)
    line = [first_move]
    board.push(first_move)
    try:
        while not board.is_game_over() and len(line) < 12:
            reply, longest = None, -1
            for move in checks_first(board):
                board.push(move)
                _, k, _ = iddfs(board.fen(), max_n=3, order=checks_first,
                                node_limit=NODE_LIMIT)
                board.pop()
                if k is not None and k > longest:
                    reply, longest = move, k
            if reply is None:
                break
            board.push(reply)
            line.append(reply)
            answer, _, _ = iddfs(board.fen(), max_n=3, order=checks_first,
                                 node_limit=NODE_LIMIT)
            if answer is None:
                break
            board.push(answer)
            line.append(answer)
    except SearchLimitReached:
        pass
    return line


def square_origin(square, flip, size):
    """Top-left pixel of a square. flip=True draws the board from Black's side."""
    file, rank = chess.square_file(square), chess.square_rank(square)
    col, row = (7 - file, rank) if flip else (file, 7 - rank)
    return col * size, row * size


# ---------------------------------------------------------------- the window

# ---------------------------------------------------------------- the window

UI_FONT = "Segoe UI" if sys.platform == "win32" else "Helvetica"

BG = "#262421"        # window background
PANEL = "#302e2b"     # info card
CONTROL = "#3d3a37"   # buttons and drop-downs
CONTROL_HOVER = "#4a4642"
FG = "#ecebe9"        # main text
MUTED = "#a09d98"     # secondary text
ACCENT = "#81b64c"
GOOD = "#95d05a"
BAD = "#ff6b6b"


class App:
    LIGHT, DARK = "#eeeed2", "#769656"
    LAST_LIGHT, LAST_DARK = "#f6f669", "#baca2b"
    CHECK = "#e5534b"
    PANEL_WIDTH = 330
    GLYPHS = {chess.KING: "\u265a", chess.QUEEN: "\u265b", chess.ROOK: "\u265c",
              chess.BISHOP: "\u265d", chess.KNIGHT: "\u265e", chess.PAWN: "\u265f"}

    def __init__(self, root):
        self.root = root
        root.title("Chess mate-in-N solver")
        root.configure(bg=BG)
        root.resizable(False, False)

        # Size the board from the screen height so the window always fits.
        self.size = max(44, min(72, (root.winfo_screenheight() - 220) // 8))

        self.n_var = tk.StringVar(value="2")
        self.solver_var = tk.StringVar(value=list(SOLVERS)[0])
        self.puzzles, self.index = [], 0
        self.start_fen = chess.STARTING_FEN
        self.line, self.step, self.result = [], 0, None
        self.playing = False

        self._style()
        self._build()
        root.bind("<Left>", lambda e: self.go_back())
        root.bind("<Right>", lambda e: self.go_forward())
        self.reload()

    # ---- dark theme
    def _style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=FG, font=(UI_FONT, 10))
        style.configure("Muted.TLabel", foreground=MUTED, font=(UI_FONT, 9))
        style.configure("Title.TLabel", font=(UI_FONT, 15, "bold"))
        style.configure("TButton", background=CONTROL, foreground=FG, borderwidth=0,
                        focusthickness=0, padding=(10, 6), font=(UI_FONT, 10))
        style.map("TButton",
                  background=[("pressed", CONTROL_HOVER), ("active", CONTROL_HOVER)])
        style.configure("Accent.TButton", background=ACCENT, foreground="#1b2a0c",
                        font=(UI_FONT, 11, "bold"), padding=(10, 8))
        style.map("Accent.TButton",
                  background=[("pressed", "#6fa03f"), ("active", "#95c75f")])
        style.configure("TCombobox", fieldbackground=CONTROL, background=CONTROL,
                        foreground=FG, arrowcolor=FG, bordercolor=CONTROL,
                        lightcolor=CONTROL, darkcolor=CONTROL, padding=5,
                        selectbackground=CONTROL, selectforeground=FG)
        style.map("TCombobox",
                  fieldbackground=[("readonly", CONTROL)],
                  foreground=[("readonly", FG)],
                  selectbackground=[("readonly", CONTROL)],
                  selectforeground=[("readonly", FG)])
        # the drop-down list is a plain Tk listbox
        self.root.option_add("*TCombobox*Listbox.background", CONTROL)
        self.root.option_add("*TCombobox*Listbox.foreground", FG)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#1b2a0c")
        self.root.option_add("*TCombobox*Listbox.font", (UI_FONT, 10))

    # ---- layout: board on the left, everything else in a side panel
    def _build(self):
        size = self.size
        outer = ttk.Frame(self.root, padding=14)
        outer.pack()

        self.canvas = tk.Canvas(outer, width=8 * size, height=8 * size,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(side="left")

        side = ttk.Frame(outer, padding=(18, 0, 0, 0), width=self.PANEL_WIDTH)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        ttk.Label(side, text="Mate-in-N solver", style="Title.TLabel").pack(anchor="w")
        ttk.Label(side, text="Minimax, alpha-beta and iterative deepening",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 14))

        ttk.Label(side, text="Mate in", style="Muted.TLabel").pack(anchor="w")
        n_box = ttk.Combobox(side, textvariable=self.n_var, values=["1", "2", "3"],
                             state="readonly")
        n_box.pack(fill="x", pady=(2, 10))
        n_box.bind("<<ComboboxSelected>>", lambda e: self.reload())

        ttk.Label(side, text="Puzzle", style="Muted.TLabel").pack(anchor="w")
        row = ttk.Frame(side)
        row.pack(fill="x", pady=(2, 10))
        ttk.Button(row, text="<", width=3, command=self.prev_puzzle).pack(side="left")
        self.puzzle_label = ttk.Label(row, text="", anchor="center")
        self.puzzle_label.pack(side="left", expand=True, fill="x")
        ttk.Button(row, text=">", width=3, command=self.next_puzzle).pack(side="left")
        ttk.Button(row, text="Random", command=self.random_puzzle).pack(side="left", padx=(8, 0))

        ttk.Label(side, text="Solver", style="Muted.TLabel").pack(anchor="w")
        solver_box = ttk.Combobox(side, textvariable=self.solver_var,
                                  values=list(SOLVERS), state="readonly")
        solver_box.pack(fill="x", pady=(2, 12))

        ttk.Button(side, text="Solve", style="Accent.TButton",
                   command=self.solve).pack(fill="x")

        # info card with a fixed height so the layout does not jump around
        card = tk.Frame(side, bg=PANEL, height=210)
        card.pack(fill="x", pady=(14, 10))
        card.pack_propagate(False)
        self.info = tk.Label(card, text="", justify="left", anchor="nw", bg=PANEL,
                             fg=FG, font=(UI_FONT, 10), wraplength=self.PANEL_WIDTH - 30,
                             padx=12, pady=10)
        self.info.pack(fill="both", expand=True)

        nav = ttk.Frame(side)
        nav.pack(fill="x")
        for text, command in [("|<", self.go_start), ("<", self.go_back),
                              (">", self.go_forward)]:
            ttk.Button(nav, text=text, width=4, command=command).pack(side="left", padx=(0, 6))
        self.play_button = ttk.Button(nav, text="Play", command=self.toggle_play)
        self.play_button.pack(side="left", fill="x", expand=True)

        self.step_label = ttk.Label(side, text="", style="Muted.TLabel")
        self.step_label.pack(anchor="w", pady=(8, 0))
        ttk.Label(side, text="Tip: use the Left / Right arrow keys",
                  style="Muted.TLabel").pack(side="bottom", anchor="w")

    # ---- puzzles
    def reload(self):
        self.stop_play()
        try:
            self.puzzles = load_puzzles(n=int(self.n_var.get()))
        except FileNotFoundError:
            messagebox.showerror(
                "Puzzle file not found",
                "Could not find data/lichess_puzzles.csv.\n"
                "Run the program from the project folder.")
            self.puzzles = []
        self.index = 0
        self.show_puzzle()

    def show_puzzle(self):
        self.stop_play()
        self.line, self.step, self.result = [], 0, None
        if self.puzzles:
            self.start_fen = self.puzzles[self.index]["fen"]
            self.puzzle_label.config(text=f"{self.index + 1} / {len(self.puzzles)}")
        else:
            self.start_fen = chess.STARTING_FEN
            self.puzzle_label.config(text="no puzzles")
        self.refresh()

    def prev_puzzle(self):
        if self.puzzles:
            self.index = (self.index - 1) % len(self.puzzles)
            self.show_puzzle()

    def next_puzzle(self):
        if self.puzzles:
            self.index = (self.index + 1) % len(self.puzzles)
            self.show_puzzle()

    def random_puzzle(self):
        if self.puzzles:
            self.index = random.randrange(len(self.puzzles))
            self.show_puzzle()

    # ---- solving
    def solve(self):
        if not self.puzzles:
            return
        self.stop_play()
        puzzle = self.puzzles[self.index]
        n = int(self.n_var.get())
        solver = SOLVERS[self.solver_var.get()]
        self.info.config(text="Solving ...", fg=MUTED)
        self.root.config(cursor="watch")
        self.root.update()
        self.result = solve_puzzle(puzzle["fen"], n, solver)
        self.line = []
        if self.result["move"] is not None:
            self.line = mating_line(puzzle["fen"], self.result["move"])
        self.step = 0
        self.root.config(cursor="")
        self.refresh()

    # ---- stepping through the line
    def board_at(self, step):
        board = chess.Board(self.start_fen)
        for move in self.line[:step]:
            board.push(move)
        return board

    def go_start(self):
        self.stop_play()
        self.step = 0
        self.refresh()

    def go_back(self):
        self.stop_play()
        if self.step > 0:
            self.step -= 1
            self.refresh()

    def go_forward(self):
        self.stop_play()
        if self.step < len(self.line):
            self.step += 1
            self.refresh()

    def toggle_play(self):
        if self.playing:
            self.stop_play()
            return
        if not self.line:
            return
        if self.step >= len(self.line):
            self.step = 0
            self.refresh()
        self.playing = True
        self.play_button.config(text="Pause")
        self.root.after(900, self.tick)

    def tick(self):
        if not self.playing:
            return
        if self.step < len(self.line):
            self.step += 1
            self.refresh()
        if self.step >= len(self.line):
            self.stop_play()
        else:
            self.root.after(900, self.tick)

    def stop_play(self):
        self.playing = False
        self.play_button.config(text="Play")

    # ---- drawing
    def piece_font(self):
        family = {"win32": "Segoe UI Symbol", "darwin": "Apple Symbols"}.get(
            sys.platform, "DejaVu Sans")
        return (family, int(self.size * 0.6))

    def draw_board(self):
        size = self.size
        board = self.board_at(self.step)
        flip = chess.Board(self.start_fen).turn == chess.BLACK  # attacker at the bottom
        last = self.line[self.step - 1] if self.step > 0 else None
        check_square = board.king(board.turn) if board.is_check() else None
        c = self.canvas
        c.delete("all")
        small = max(7, size // 8)

        for square in chess.SQUARES:
            x, y = square_origin(square, flip, size)
            light = (chess.square_file(square) + chess.square_rank(square)) % 2 == 1
            fill = self.LIGHT if light else self.DARK
            if last is not None and square in (last.from_square, last.to_square):
                fill = self.LAST_LIGHT if light else self.LAST_DARK
            if square == check_square:
                fill = self.CHECK
            c.create_rectangle(x, y, x + size, y + size, fill=fill, outline="")
            label_color = self.DARK if light else self.LIGHT
            if y // size == 7:
                c.create_text(x + size - 6, y + size - 7,
                              text=chess.FILE_NAMES[chess.square_file(square)],
                              fill=label_color, font=(UI_FONT, small, "bold"))
            if x // size == 0:
                c.create_text(x + 7, y + 8, text=str(chess.square_rank(square) + 1),
                              fill=label_color, font=(UI_FONT, small, "bold"))

        font = self.piece_font()
        for square, piece in board.piece_map().items():
            x, y = square_origin(square, flip, size)
            cx, cy = x + size / 2, y + size / 2
            glyph = self.GLYPHS[piece.piece_type]
            if piece.color == chess.WHITE:
                fill, outline = "#fafafa", "#1a1a1a"
            else:
                fill, outline = "#15171c", "#d5dbe1"
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(cx + dx, cy + dy, text=glyph, font=font, fill=outline)
            c.create_text(cx, cy, text=glyph, font=font, fill=fill)

    def refresh(self):
        self.draw_board()
        lines, color = [], FG
        if self.puzzles:
            puzzle = self.puzzles[self.index]
            side = "White" if chess.Board(self.start_fen).turn == chess.WHITE else "Black"
            lines.append(f"Puzzle {puzzle['id']}  (rating {puzzle['rating']})")
            lines.append(f"{side} to move and mates in {puzzle['n']}.")
        else:
            lines.append("No puzzles loaded.")

        result = self.result
        if result is not None:
            lines.append("")
            if result["status"] == "ok":
                color = GOOD
                lines.append(f"Forced mate in {result['found_n']} found")
                lines.append(f"Solver: {self.solver_var.get()}")
                lines.append(f"Positions searched: {result['nodes']:,}")
                lines.append(f"Time: {result['seconds'] * 1000:.1f} ms")
                lichess = self.puzzles[self.index]["solution"][0]
                same = "yes" if result["move"].uci() == lichess else "no"
                lines.append(f"Same first move as Lichess: {same}")
                lines.append("")
                lines.append(chess.Board(self.start_fen).variation_san(self.line))
            elif result["status"] == "too slow":
                color = BAD
                lines.append("Plain Minimax is too slow for mate in 3. "
                             "Choose another solver.")
            elif result["status"] == "limit":
                color = BAD
                lines.append(f"Stopped after {NODE_LIMIT:,} positions "
                             f"without finding a mate.")
            else:
                color = BAD
                lines.append("No forced mate found.")
        self.info.config(text="\n".join(lines), fg=FG)
        if result is not None and result["status"] != "ok":
            self.info.config(fg=color)

        if self.line and self.step > 0:
            san = self.board_at(self.step - 1).san(self.line[self.step - 1])
            self.step_label.config(text=f"Move {self.step} of {len(self.line)}: {san}")
        elif self.line:
            self.step_label.config(text=f"Start position ({len(self.line)} moves in the line)")
        else:
            self.step_label.config(text="Press Solve to find the mate.")


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()