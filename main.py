"""Entrypoint: render the 26 November 2026 front page to entry.png.

Writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (or /output
when the variable is unset). Deterministic: two runs produce identical
bytes. Standard library only.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from draw import render_png


def _write_png(blob, directory):
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "entry.png")
    with open(path, "wb") as handle:
        handle.write(blob)
    return path


def main():
    blob = render_png()
    wanted = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        path = _write_png(blob, wanted)
    except OSError:
        fallback = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "out"
        )
        path = _write_png(blob, fallback)
    print("wrote %s (%d bytes)" % (path, len(blob)))


if __name__ == "__main__":
    main()
