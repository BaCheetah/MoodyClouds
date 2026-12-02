"""Switch which cloud shader pak the game loads (dev tool).

  python -I tools/pakcfg.py status | vanilla | moodyclouds | bohemian [--game <KCD2 folder>]

MoodyClouds and BohemianSkies both override Shaders/HWScripts/CryFX/Clouds.cfx, so at most one of them may be listed in
Data/pak.cfg. Switching comments the other line out with a '-' (pak.cfg treats lines starting with '-' as comments)
instead of deleting it, and inserts a missing line right after engine\\shadersbin.pak's block. Refuses while the game
runs. Also clears the game's user-cache binaries of the clouds shader (they belong to whichever pak ran last).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import build_dev  # noqa: E402

LINES = {'moodyclouds': r'engine\MoodyClouds.pak', 'bohemian': r'engine\shaders_bohemianskies.pak'}
OFF = '- (off) '


def norm(l):
    return l.strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['status', 'vanilla', 'moodyclouds', 'bohemian'])
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    a = ap.parse_args()
    if not a.game:
        sys.exit('--game or KCD2_GAME required')
    cfg = os.path.join(a.game, 'Data', 'pak.cfg')
    raw = open(cfg, 'rb').read().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    lines = raw.replace('\r\n', '\n').split('\n')

    def state(key):
        for l in lines:
            if norm(l) == LINES[key].lower():
                return 'on'
            if norm(l) == (OFF + LINES[key]).lower():
                return 'off'
        return 'absent'

    if a.mode == 'status':
        for k in LINES:
            print('%-12s %s' % (k, state(k)))
        return
    if build.game_running():
        sys.exit('KingdomCome.exe is running - close the game first')
    for key, line in LINES.items():
        want = key == a.mode
        on_l, off_l = line.lower(), (OFF + line).lower()
        idx = next((i for i, l in enumerate(lines) if norm(l) in (on_l, off_l)), None)
        if idx is None:
            if not want:
                continue
            anchor = next((i for i, l in enumerate(lines) if re.match(r'\s*engine\\shadersbin\.pak', l, re.I)), None)
            if anchor is None:
                sys.exit('%s has no engine\\shadersbin.pak line - add %s by hand' % (cfg, line))
            idx = anchor + 1
            while idx < len(lines) and lines[idx].strip().lower().startswith(('engine\\', OFF.lower())):
                idx += 1
            lines.insert(idx, line)
        else:
            lines[idx] = line if want else OFF + line
    open(cfg, 'wb').write(nl.join(lines).encode('utf-8'))
    for k in LINES:
        print('%-12s %s' % (k, state(k)))
    print('- removed %d clouds@ binaries from the user shader cache' % build_dev.clear_user_cache())


if __name__ == '__main__':
    main()
