"""Build MoodyClouds from your own KCD2 installation.

  python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>" [--from-work]

Steps
  1. reads Clouds.cfx from your game's Engine/Shaders.pak
  2. applies src/shader/Clouds.patch.json (refuses if your game version differs and names the hunks that moved)
     --from-work instead takes work/Clouds.cfx (dev: build before regenerating the patch)
  3. compiles clouds.cfxb with the official ShaderCacheGen (16 clouds@ combinations, src/shader/ShaderList.txt)
  4. writes dist/package/Engine/MoodyClouds.pak and dist/MoodyClouds-<version>.zip
--game and --modtools default to the environment variables KCD2_GAME and KCD2_MODTOOLS.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_patch  # noqa: E402
import make_noise  # noqa: E402

VERSION = open(os.path.join(ROOT, 'VERSION')).read().strip()
DIST = os.path.join(ROOT, 'dist')
PKG = os.path.join(DIST, 'package')
PATCH = os.path.join(ROOT, 'src', 'shader', 'Clouds.patch.json')
WORK = os.path.join(ROOT, 'work', 'Clouds.cfx')
CFX = make_patch.CFX
CFXB = 'Shaders/Cache/D3D12/clouds.cfxb'
PAK_NAME = 'MoodyClouds.pak'
SHADER_LIST = [l for l in open(os.path.join(ROOT, 'src', 'shader', 'ShaderList.txt'), encoding='utf-8').read().splitlines() if l]


def zip_name(mod):
    """'<mod>-<VERSION>.zip' only when the newest CHANGELOG.md section is that version; with changes after the
    release ('## Unreleased' on top) '<mod>-<VERSION>-unreleased.zip', so a dev build never overwrites the
    zip of the released version."""
    heads = [l.strip() for l in open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8') if l.startswith('## ')]
    return '%s-%s%s.zip' % (mod, VERSION, '' if heads and heads[0] == '## ' + VERSION else '-unreleased')


def read_pak(path, name):
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.filename.lower() == name.lower():
                return z.read(info)
    raise FileNotFoundError('%s not found in %s' % (name, path))


def apply_patch(vanilla_raw, patch=None):
    patch = patch or json.load(open(PATCH, encoding='utf-8'))
    text = vanilla_raw.decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.replace('\r\n', '\n').split('\n')
    if hashlib.sha256(vanilla_raw).hexdigest() != patch['vanilla_sha256']:
        moved = [str(i) for i, op in enumerate(patch['ops'])
                 if make_patch.context_hash(lines, op['at'], op['remove']) != op['ctx']]
        sys.exit('Clouds.cfx of your game differs from the version MoodyClouds was made for (game patch?).\n'
                 'Hunks whose spot changed: %s (see CLAUDE.md, "After a game patch").' % (', '.join(moved) or 'none'))
    for op in sorted(patch['ops'], key=lambda o: o['at'], reverse=True):   # back to front keeps indices valid
        lines[op['at']:op['at'] + op['remove']] = op['insert']
    return nl.join(lines).encode('utf-8')


def vanilla_cfx(game):
    return read_pak(os.path.join(game, 'Engine', 'Shaders.pak'), CFX)


def modded_cfx(game, from_work=False):
    vanilla = vanilla_cfx(game)
    if not from_work:
        return apply_patch(vanilla)
    if hashlib.sha256(vanilla).hexdigest() != json.load(open(PATCH, encoding='utf-8'))['vanilla_sha256']:
        sys.exit('work/Clouds.cfx was made for another vanilla Clouds.cfx (game patch?)')
    raw = open(WORK, 'rb').read()
    return raw if b'\r\n' in raw else raw.replace(b'\n', b'\r\n')


SHADER_STAMP = '.moody_shaders_from_pak'   # shared with MoodyRain: same folder, same meaning


def prepare_shader_set(modtools):
    """The full shader set ShaderCacheGen compiles against, unpacked from the mod tools' own Shaders.pak. Unpacked
    again whenever that pak changes (mod tools update), so the includes never lag behind the pak."""
    engine = os.path.join(modtools, 'Engine')
    pak = os.path.join(engine, 'Shaders.pak')
    st = os.stat(pak)
    key = '%d %d' % (st.st_size, int(st.st_mtime))
    stamp = os.path.join(engine, 'Shaders', SHADER_STAMP)
    if os.path.isdir(os.path.join(engine, 'Shaders', 'HWScripts')) and os.path.exists(stamp) \
            and open(stamp).read().strip() == key:
        return
    print('  unpacking the full shader set into the mod tools (required by ShaderCacheGen)')
    with zipfile.ZipFile(pak) as z:
        z.extractall(engine)
    open(stamp, 'w').write(key)


def compile_cfxb(modtools, cfx_bytes, vanilla_bytes, extra=None):
    """Compile with the official mod tools (ShaderCacheGen) and return clouds.cfxb.
    vanilla_bytes = the game's vanilla Clouds.cfx. The mod tools must hold the same one (else their shader set
    belongs to another game version); it is written back after the compile.
    extra: {relative engine path: bytes} files placed next to the shader set during the compile (dev includes)."""
    prepare_shader_set(modtools)
    target = os.path.join(modtools, 'Engine', *CFX.split('/'))
    if open(target, 'rb').read() != vanilla_bytes:
        if read_pak(os.path.join(modtools, 'Engine', 'Shaders.pak'), CFX) != vanilla_bytes:
            sys.exit('The KCD2 Mod Tools have another Clouds.cfx than your game (game patch?): update the mod tools, '
                     'so ShaderCacheGen compiles against the shader set of your game version.')
        print('  the mod tools held a modded Clouds.cfx (interrupted build): restored')
    placed = []
    open(target, 'wb').write(cfx_bytes)
    try:
        for rel, data in (extra or {}).items():
            p = os.path.join(modtools, 'Engine', *rel.split('/'))
            open(p, 'wb').write(data)
            placed.append(p)
        return _run_shadercachegen(modtools)
    finally:
        open(target, 'wb').write(vanilla_bytes)   # keep the mod tools' shader set vanilla between builds
        for p in placed:
            os.remove(p)


def _run_shadercachegen(modtools):
    user = os.path.join(modtools, 'USER_ShaderCacheGen', 'shaders')
    cache = os.path.join(user, 'cache', 'd3d12')
    os.makedirs(cache, exist_ok=True)
    tmpl = os.path.join(modtools, 'Tools', 'modding', 'USER_ShaderCacheGen', 'Shaders', 'cache', 'D3D12')
    for f in os.listdir(tmpl):
        if f.endswith('.txt') and not os.path.exists(os.path.join(cache, f)):
            shutil.copyfile(os.path.join(tmpl, f), os.path.join(cache, f))
    open(os.path.join(user, 'ShaderList.txt'), 'w', newline='\r\n').write('\n'.join(SHADER_LIST) + '\n')
    out = os.path.join(cache, 'clouds.cfxb')
    if os.path.exists(out):
        os.remove(out)

    cfg = os.path.join(modtools, 'system.cfg')
    cfg_backup = cfg + '.moodyclouds_backup'
    ours = open(os.path.join(ROOT, 'tools', 'shadercachegen_system.cfg'), 'rb').read()
    if open(cfg, 'rb').read() == ours:
        # an earlier build was killed before it could restore: the backup still holds the user's file
        if not os.path.exists(cfg_backup):
            sys.exit('%s is the ShaderCacheGen config and there is no backup of yours: restore it first' % cfg)
    else:
        shutil.copyfile(cfg, cfg_backup)   # fresh every build, so later edits of the mod tools' system.cfg stay
    open(cfg, 'wb').write(ours)
    try:
        exe = os.path.join(modtools, 'Tools', 'ShaderCacheGen', 'ShaderCacheGen.exe')
        subprocess.run([exe, '/PrecacheShaderList', '-remoteShaderCompilerIp', '127.0.0.1'],
                       cwd=modtools, check=True, timeout=1800)
    finally:
        shutil.copyfile(cfg_backup, cfg)
    log = open(os.path.join(modtools, 'shadercachegen.log'), encoding='utf-8', errors='replace').read()
    # fxc reports "error X####", dxc reports "hlsl.hlsl:<line>:<col>: error: ..." (and still writes a cfxb)
    errors = [l for l in log.splitlines() if 'error X' in l or re.search(r'\.hlsl:\d+:\d+: error', l)]
    if errors or not os.path.exists(out):
        sys.exit('ShaderCacheGen failed - see %s\n%s' % (os.path.join(modtools, 'shadercachegen.log'),
                                                         '\n'.join(errors[:10])))
    return open(out, 'rb').read()


def write_textures(z, game):
    """Our noise3d.dds (own noise in RGB, the user's vanilla noise in A), see tools/make_noise.py."""
    z.write(make_noise.generate(game), make_noise.TEXTURE)


def game_running():
    try:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq KingdomCome.exe'], capture_output=True, text=True).stdout
        return 'KingdomCome.exe' in out
    except OSError:
        return False


def paths(a):
    if not a.game or not a.modtools:
        sys.exit('--game and --modtools required (or KCD2_GAME / KCD2_MODTOOLS)')
    return a.game, a.modtools


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'), help='KCD2 install folder')
    ap.add_argument('--modtools', default=os.environ.get('KCD2_MODTOOLS'), help='KCD2 Mod Tools folder')
    ap.add_argument('--from-work', action='store_true', help='build work/Clouds.cfx instead of the patch')
    a = ap.parse_args()
    game, modtools = paths(a)

    print('MoodyClouds %s' % VERSION)
    print('- shader %s' % ('work/Clouds.cfx' if a.from_work else 'patch'))
    cfx = modded_cfx(game, a.from_work)
    m = re.search(rb'#define MC_DEBUG_VIEW\s+(\S+)', cfx)
    if m and float(m.group(1).strip(b'()').rstrip(b'fF')) != 0:
        sys.exit('MC_DEBUG_VIEW is %s, not 0 - the release must not show the dev view' % m.group(1).decode())
    print('- compiling with ShaderCacheGen')
    cfxb = compile_cfxb(modtools, cfx, vanilla_cfx(game))

    shutil.rmtree(PKG, ignore_errors=True)
    os.makedirs(os.path.join(PKG, 'Engine'))
    pak = os.path.join(PKG, 'Engine', PAK_NAME)
    with zipfile.ZipFile(pak, 'w', zipfile.ZIP_STORED) as z:
        z.writestr(CFX, cfx)
        z.writestr(CFXB, cfxb)
        write_textures(z, game)
    # the zip is extracted into the game folder: prefixed names, so the docs do not read as the game's own files
    for f in os.listdir(os.path.join(ROOT, 'release')):
        shutil.copyfile(os.path.join(ROOT, 'release', f), os.path.join(PKG, 'MoodyClouds_' + f))
    shutil.copyfile(os.path.join(ROOT, 'CHANGELOG.md'), os.path.join(PKG, 'MoodyClouds_CHANGELOG.md'))

    out_zip = os.path.join(DIST, zip_name('MoodyClouds'))
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as z:
        for dirpath, _, files in os.walk(PKG):
            for f in files:
                p = os.path.join(dirpath, f)
                z.write(p, os.path.relpath(p, PKG))
    print('- wrote %s\n- wrote %s' % (pak, out_zip))


if __name__ == '__main__':
    main()
