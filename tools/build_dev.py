"""Dev build with tunable look values (never released).

All MoodyClouds look values live in one #define block of the shader ("MoodyClouds: tuning begin/end"). The dev build
moves that block into Shaders/HWScripts/CryFX/MoodyCloudsTuning.cfi, keeps the tuned values in a LOOSE copy next to the
game and compiles them in (ShaderCacheGen; edit, rebuild, restart the game).

  python -I tools/build_dev.py [--game <game>] [--modtools <KCD2Mod>] [--from-work] [--reset] [--set NAME=VALUE ...]
      builds dist/dev/Engine/MoodyClouds.pak (cfx + cfi + cfxb + cfib), installs it into <game>/Engine, keeps the
      loose MoodyCloudsTuning.cfi (merged with the current block; --reset overwrites it), applies --set values to it,
      and removes the game's user-cache binaries of the clouds shader so the game cannot run a stale build.
      Close the game first. Register the pak once with tools/pakcfg.py moodyclouds.

  python -I tools/build_dev.py --adopt "<game>/Engine/Shaders/HWScripts/CryFX/MoodyCloudsTuning.cfi"
      copies the tuned #define values back into the tuning block of work/Clouds.cfx (then run make_patch.py).
"""
import argparse
import glob
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

ROOT = build.ROOT
CFI = 'Shaders/HWScripts/CryFX/MoodyCloudsTuning.cfi'
CFIB = 'Shaders/Cache/D3D12/moodycloudstuning.cfib'
BEGIN = '// MoodyClouds: tuning begin'
END = '// MoodyClouds: tuning end'
DEFINE = re.compile(r'^(#define\s+(MC_\w+)\s+)(\S+)(.*)$')
DEV_ONLY = {'MC_DEBUG_VIEW'}   # never adopted (would show the dev view to players)


def split_tuning(cfx_bytes):
    text = cfx_bytes.decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.replace('\r\n', '\n').split('\n')
    a = next(i for i, l in enumerate(lines) if l.startswith(BEGIN))
    b = next(i for i, l in enumerate(lines) if l.startswith(END))
    cfi = ['// MoodyClouds dev tuning. Edit, build (tools/build_dev.py), restart the game.',
           '// Copy the finished values back with: python -I tools/build_dev.py --adopt <this file>'] + lines[a + 1:b] + ['']
    cfx = lines[:a] + ['// MoodyClouds dev build: tuning values from the include', '#include "MoodyCloudsTuning.cfi"'] + lines[b + 1:]
    return nl.join(cfx).encode('utf-8'), nl.join(cfi).encode('utf-8')


def read_values(text):
    values = {}
    for l in text.replace('\r\n', '\n').split('\n'):
        m = DEFINE.match(l.strip())
        if m:
            values[m.group(2)] = m.group(3)
    return values


def set_values(text, values):
    """Replace the values of existing MC_* defines -> (text, unknown names)."""
    out, seen = [], set()
    for l in text.replace('\r\n', '\n').split('\n'):
        m = DEFINE.match(l.strip())
        if m and m.group(2) in values:
            seen.add(m.group(2))
            l = m.group(1) + values[m.group(2)] + m.group(4)
        out.append(l)
    return '\n'.join(out), sorted(set(values) - seen)


def preprocessor_names(cfx_text):
    """MC_* names used in #if / #elif lines: the preprocessor only takes integers there (1, not 1.0f)."""
    names = set()
    for l in cfx_text.replace('\r\n', '\n').split('\n'):
        if re.match(r'\s*#\s*(if|elif)\b', l):
            names.update(re.findall(r'\bMC_\w+', l))
    return names


def check_integers(cfi_text, names):
    """-> list of 'NAME=value' for preprocessor values that are not plain integers."""
    return ['%s=%s' % (k, v) for k, v in read_values(cfi_text).items()
            if k in names and not re.fullmatch(r'\(?-?\d+\)?', v)]


def merge_tuning(release_cfi, loose_cfi):
    """Release layout with the loose file's values where the name still exists -> (text, added, dropped)."""
    loose = read_values(loose_cfi)
    names = set(read_values(release_cfi))
    text, _ = set_values(release_cfi, {k: v for k, v in loose.items() if k in names})
    return text, sorted(names - set(loose)), sorted(set(loose) - names)


def adopt(cfi_path):
    values = {k: v for k, v in read_values(open(cfi_path, encoding='utf-8').read()).items() if k not in DEV_ONLY}
    raw = open(build.WORK, 'rb').read().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    text, unknown = set_values(raw, values)
    open(build.WORK, 'wb').write(text.replace('\n', nl).encode('utf-8'))
    print('adopted %d values into work/Clouds.cfx%s; now run tools/make_patch.py' % (
        len(values) - len(unknown), (' (unknown: %s)' % unknown) if unknown else ''))


def clear_user_cache():
    """The game keeps compiled clouds@ binaries in the user cache; drop them so a new build is always used."""
    base = os.path.join(os.environ.get('USERPROFILE', ''), 'Saved Games', 'kingdomcome2', 'shaders', 'cache', 'd3d12')
    removed = 0
    for p in glob.glob(os.path.join(base, 'cg?shaders', 'clouds@*')):
        os.remove(p)
        removed += 1
    return removed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    ap.add_argument('--modtools', default=os.environ.get('KCD2_MODTOOLS'))
    ap.add_argument('--from-work', action='store_true', help='build work/Clouds.cfx instead of the patch')
    ap.add_argument('--reset', action='store_true', help='overwrite an existing loose MoodyCloudsTuning.cfi')
    ap.add_argument('--set', action='append', default=[], metavar='NAME=VALUE', help='set a tuning value')
    ap.add_argument('--no-install', action='store_true', help='only build dist/dev')
    ap.add_argument('--adopt', help='tuned MoodyCloudsTuning.cfi to copy back into work/Clouds.cfx')
    a = ap.parse_args()
    if a.adopt:
        return adopt(a.adopt)
    game, modtools = build.paths(a)
    if not a.no_install and build.game_running():
        sys.exit('KingdomCome.exe is running - close the game first (it locks the pak)')

    engine = os.path.join(game, 'Engine')
    cfx, cfi = split_tuning(build.modded_cfx(game, a.from_work))
    cfi_text = cfi.decode('utf-8')
    loose = os.path.join(engine, *CFI.split('/'))
    if not a.reset and os.path.exists(loose):
        cfi_text, added, dropped = merge_tuning(cfi_text, open(loose, encoding='utf-8').read())
        print('- using the loose tuning file (--reset overwrites it)')
        if added or dropped:
            print('  merged with the current shader: added %s, dropped %s' % (added or '-', dropped or '-'))
    if a.set:
        cfi_text, unknown = set_values(cfi_text, dict(s.split('=', 1) for s in a.set))
        if unknown:
            sys.exit('unknown tuning values: %s' % unknown)
    bad = check_integers(cfi_text, preprocessor_names(cfx.decode('utf-8')))
    if bad:
        sys.exit('these values switch code with #if and must be integers (e.g. 1, not 1.0f): %s' % ', '.join(bad))
    cfi =cfi_text.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8')

    # includes are compiled into their own binary (moodycloudstuning.cfib) that the cfxb references: without it in
    # the pak the whole shader fails in game (MoodyRain: black scene)
    cfib_out = os.path.join(modtools, 'USER_ShaderCacheGen', 'shaders', 'cache', 'd3d12', CFIB.split('/')[-1])
    if os.path.exists(cfib_out):
        os.remove(cfib_out)
    print('- compiling with ShaderCacheGen')
    cfxb = build.compile_cfxb(modtools, cfx, build.vanilla_cfx(game), {CFI: cfi})
    if not os.path.exists(cfib_out):
        sys.exit('ShaderCacheGen did not write %s - the dev pak would break the clouds' % cfib_out)
    cfib = open(cfib_out, 'rb').read()

    out = os.path.join(build.DIST, 'dev', 'Engine')
    os.makedirs(out, exist_ok=True)
    pak = os.path.join(out, build.PAK_NAME)
    with zipfile.ZipFile(pak, 'w', zipfile.ZIP_STORED) as z:
        z.writestr(build.CFX, cfx)
        z.writestr(CFI, cfi)
        z.writestr(build.CFXB, cfxb)
        z.writestr(CFIB, cfib)
        build.write_textures(z, game)
    print('- wrote %s' % pak)
    if a.no_install:
        return
    os.makedirs(os.path.dirname(loose), exist_ok=True)
    open(loose, 'wb').write(cfi)
    shutil.copyfile(pak, os.path.join(engine, build.PAK_NAME))
    print('- installed %s and the loose tuning file' % os.path.join(engine, build.PAK_NAME))
    print('- removed %d clouds@ binaries from the user shader cache' % clear_user_cache())
    print('- restart the game (pak.cfg must list engine\\MoodyClouds.pak: tools/pakcfg.py status)')


if __name__ == '__main__':
    main()
