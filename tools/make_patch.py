"""Create src/shader/Clouds.patch.json from the vanilla and a modded Clouds.cfx (dev tool).

The patch stores NO Warhorse source text. Removed vanilla lines are referenced only by their line index in the vanilla
file; the whole vanilla file is pinned by SHA-256, and every hunk carries a SHA-256 of its vanilla context (the removed
lines plus 3 lines on each side), so after a game patch the build can name the hunks whose spot changed.
Only lines written for MoodyClouds are stored.

usage: python -I tools/make_patch.py [--game <KCD2 folder>] [--vanilla <Clouds.cfx>] [--modded work/Clouds.cfx]
       (the vanilla file is read from <game>/Engine/Shaders.pak when --vanilla is not given; --game defaults to the
       environment variable KCD2_GAME)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

if __name__ == '__main__':
    build.MOD.main_make_patch(__doc__)
