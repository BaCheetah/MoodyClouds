"""Switch which cloud shader pak the game loads (dev tool).

  python -I tools/pakcfg.py status | vanilla | moodyclouds | bohemian [--game <KCD2 folder>]

MoodyClouds and BohemianSkies both override Shaders/HWScripts/CryFX/Clouds.cfx, so at most one of them may be listed in
Data/pak.cfg. Switching comments the other line out with a '-' (pak.cfg treats lines starting with '-' as comments)
instead of deleting it, and inserts a missing line right after engine\\shadersbin.pak's block. Refuses while the game
runs. Also clears the game's user-cache binaries of the clouds shader (they belong to whichever pak ran last).
Suite-wide: moody pak list | enable clouds | enable bohemian | disable clouds.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _moodykit import pakcfg  # noqa: E402
import build  # noqa: E402

SLOT = {'moodyclouds': 'MoodyClouds.pak', 'bohemian': 'shaders_bohemianskies.pak'}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['status', 'vanilla'] + sorted(SLOT))
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    a = ap.parse_args()
    if not a.game:
        sys.exit('--game or KCD2_GAME required')
    if a.mode != 'status':
        pakcfg.select(a.game, list(SLOT.values()), SLOT.get(a.mode))
    for k, pak in SLOT.items():
        print('%-12s %s' % (k, pakcfg.state(a.game, pak)))
    if a.mode != 'status':
        print('- removed %d clouds@ binaries from the user shader cache' % build.MOD.clear_user_cache())


if __name__ == '__main__':
    main()
