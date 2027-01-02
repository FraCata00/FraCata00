"""Draws the snake for a narrow screen, with the year on two rows instead of one.

    python3 snake_phone.py dist/snake.svg dist/snake-dark.svg

Each row is a window on the same drawing: the snake that leaves one enters the other.
"""

import re
import sys
from pathlib import Path

CELL, TOP, HEIGHT = 16, -18, 132  # The row above the grid, where the snake starts, and the seven days.

for path in map(Path, sys.argv[1:]):
    match = re.fullmatch(r'<svg viewBox="-16 -32 (\d+) \d+"[^>]*>(.*?</style>)(.*)</svg>\s*', path.read_text(), re.S)
    if not match:
        sys.exit(f"{path}: not the drawing that Platane/snk made before")
    weeks = int(match[1]) // CELL - 2
    half = (weeks + 1) // 2
    width = (half + 1) * CELL
    rows = "".join(
        f'<svg x="{x}" y="{y}" width="{width}" height="{HEIGHT}" viewBox="{left} {TOP} {width} {HEIGHT}">{match[3]}</svg>'
        for x, y, left in [(0, 0, -CELL), (CELL, HEIGHT, half * CELL)])
    path.with_stem(path.stem.replace("snake", "snake-phone")).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width + CELL} {HEIGHT * 2}">{match[2]}{rows}</svg>\n')
