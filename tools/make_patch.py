"""Create src/shader/Clouds.patch.json from the vanilla and a modded Clouds.cfx (dev tool).

The patch stores NO Warhorse source text. Removed vanilla lines are referenced only by their line index in the vanilla
file; the whole vanilla file is pinned by SHA-256, and every hunk carries a SHA-256 of its vanilla context (the removed
lines plus CONTEXT lines on each side), so after a game patch the build can name the hunks whose spot changed.
Only lines written for MoodyClouds are stored.

usage: python -I tools/make_patch.py [--game <KCD2 folder>] [--vanilla <Clouds.cfx>] [--modded work/Clouds.cfx]
       (the vanilla file is read from <game>/Engine/Shaders.pak when --vanilla is not given; --game defaults to the
       environment variable KCD2_GAME)
"""
import argparse
import difflib
import hashlib
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src', 'shader', 'Clouds.patch.json')
CFX = 'Shaders/HWScripts/CryFX/Clouds.cfx'
CONTEXT = 3


def split_lines(raw):
    return raw.decode('utf-8').replace('\r\n', '\n').split('\n')


def context_hash(lines, at, remove):
    a, b = max(0, at - CONTEXT), min(len(lines), at + remove + CONTEXT)
    return hashlib.sha256('\n'.join(lines[a:b]).encode('utf-8')).hexdigest()[:16]


def read_vanilla(game):
    with zipfile.ZipFile(os.path.join(game, 'Engine', 'Shaders.pak')) as z:
        for info in z.infolist():
            if info.filename.lower() == CFX.lower():
                return z.read(info)
    raise FileNotFoundError(CFX)


def make(vanilla_raw, modded_raw):
    van, mod = split_lines(vanilla_raw), split_lines(modded_raw)
    ops = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, van, mod, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        ops.append({'at': i1, 'remove': i2 - i1, 'ctx': context_hash(van, i1, i2 - i1), 'insert': mod[j1:j2]})
    return {
        'target': CFX,
        'vanilla_sha256': hashlib.sha256(vanilla_raw).hexdigest(),
        'vanilla_lines': len(van),
        'ops': ops,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    ap.add_argument('--vanilla')
    ap.add_argument('--modded', default=os.path.join(ROOT, 'work', 'Clouds.cfx'))
    a = ap.parse_args()
    if a.vanilla:
        vanilla = open(a.vanilla, 'rb').read()
    elif a.game:
        vanilla = read_vanilla(a.game)
    else:
        sys.exit('--vanilla or --game (or KCD2_GAME) required')
    patch = make(vanilla, open(a.modded, 'rb').read())
    json.dump(patch, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
    print('wrote %s: %d hunks, %d inserted lines, %d removed lines' % (
        os.path.relpath(OUT, ROOT), len(patch['ops']), sum(len(o['insert']) for o in patch['ops']),
        sum(o['remove'] for o in patch['ops'])))


if __name__ == '__main__':
    main()
