import csv
import io
import random

import zstandard as zstd

SRC = "data/lichess_db_puzzle.csv.zst"
OUT = "data/lichess_puzzles.csv"
THEMES = ["mateIn1", "mateIn2", "mateIn3"]
PER_THEME = 100

random.seed(42)  # same sample every run
samples = {t: [] for t in THEMES}
seen = {t: 0 for t in THEMES}

with open(SRC, "rb") as f:
    reader = zstd.ZstdDecompressor().stream_reader(f)
    text = io.TextIOWrapper(reader, encoding="utf-8", newline="")
    for row in csv.DictReader(text):
        themes = row["Themes"].split()
        for t in THEMES:
            if t in themes:
                seen[t] += 1
                # reservoir sampling: random sample without holding every row in memory
                if len(samples[t]) < PER_THEME:
                    samples[t].append(row)
                else:
                    j = random.randrange(seen[t])
                    if j < PER_THEME:
                        samples[t][j] = row

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["PuzzleId", "FEN", "Moves", "Rating", "N"])
    for t in THEMES:
        for row in samples[t]:
            w.writerow([row["PuzzleId"], row["FEN"], row["Moves"],
                        row["Rating"], int(t[-1])])

for t in THEMES:
    print(t, "found:", seen[t], "kept:", len(samples[t]))