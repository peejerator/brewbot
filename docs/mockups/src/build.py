# SPDX-License-Identifier: AGPL-3.0-or-later
"""Regenerates the mockup HTML files: python3 docs/mockups/src/build.py docs/mockups"""

import sys
from pathlib import Path
import dir_a
import dir_b
import dir_c
import dir_d
import dir_e
import dir_f
import dir_g
import dir_h
import dir_i
import dir_r2
import data as D

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for m in (dir_a, dir_b, dir_c, dir_d, dir_e, dir_f, dir_g, dir_h, dir_i):
    for fn, (_, name) in zip((m.status, m.batch), m.FILES):
        (out / name).write_text(fn(), encoding="utf-8")
        print(name, len((out / name).read_bytes()))
for name, fn in dir_r2.BUILD:
    (out / name).write_text(fn(), encoding="utf-8")
    print(name, len((out / name).read_bytes()))
print(D.C, round(D.RATE_ALL, 3), round(D.ETA), round(D.ELAPSED))
