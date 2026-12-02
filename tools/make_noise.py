"""Build the cloud noise volume of MoodyClouds as a replacement for the engine's EngineAssets/Textures/noise3d.dds.

  python -I tools/make_noise.py [--game <KCD2 folder>] [--force]

The engine binds noise3d.dds as the volumetric cloud noise (default of GlobalCloudNoiseVolumeTexture, WHGame.dll) and
a few other shaders read it (snow frost, light beams). All of them read only the alpha channel. Our file keeps the
vanilla noise in A (read from the user's Engine.pak at build time, upsampled 64^3 -> 128^3, never committed) and adds
our own tileable noise in RGB:
  R = Perlin-Worley (soft billows inside a cell structure)
  G = inverted Worley fBm at 4 / 8 / 16 cells (low frequency, erodes the billows)
  B = inverted Worley fBm at 8 / 16 / 32 cells (fine detail at a small tile)
Format: legacy DDS, A8R8G8B8, 128^3, full mip chain, DDSCAPS2_VOLUME. Needs numpy. Output: dist/noise/noise3d.dds.
Path-bound textures of our own in Clouds.cfx were not loaded by the game (findings section 4).
"""
import argparse
import os
import struct

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist', 'noise')
VERSION = 2   # bump when the noise changes (cached files are rebuilt)
TEXTURE = 'EngineAssets/Textures/noise3d.dds'


def grid(n):
    """Voxel centres in [0, 1)^3 as three (n, n, n) arrays indexed [z, y, x]."""
    c = (np.arange(n, dtype=np.float32) + 0.5) / n
    z, y, x = np.meshgrid(c, c, c, indexing='ij')
    return x, y, z


def worley(n, cells, seed):
    """Tileable inverted Worley noise (1 at feature points, 0 far away), one point per cell."""
    rng = np.random.default_rng(seed)
    pts = rng.random((cells, cells, cells, 3), dtype=np.float32)
    x, y, z = grid(n)
    px, py, pz = x * cells, y * cells, z * cells
    ix, iy, iz = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32), np.floor(pz).astype(np.int32)
    best = np.full(x.shape, 9.0, dtype=np.float32)
    for oz in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                cx, cy, cz = ix + ox, iy + oy, iz + oz
                f = pts[cz % cells, cy % cells, cx % cells]
                dx = cx + f[..., 0] - px
                dy = cy + f[..., 1] - py
                dz = cz + f[..., 2] - pz
                np.minimum(best, dx * dx + dy * dy + dz * dz, out=best)
    return 1.0 - np.clip(np.sqrt(best), 0.0, 1.0)


def perlin(n, period, seed):
    """Tileable 3D gradient noise in about [-1, 1]."""
    rng = np.random.default_rng(seed)
    g = rng.normal(size=(period, period, period, 3)).astype(np.float32)
    g /= np.linalg.norm(g, axis=-1, keepdims=True)
    x, y, z = grid(n)
    px, py, pz = x * period, y * period, z * period
    ix, iy, iz = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32), np.floor(pz).astype(np.int32)
    fx, fy, fz = px - ix, py - iy, pz - iz

    def fade(t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    ux, uy, uz = fade(fx), fade(fy), fade(fz)
    acc = np.zeros(x.shape, dtype=np.float32)
    for oz in (0, 1):
        for oy in (0, 1):
            for ox in (0, 1):
                gv = g[(iz + oz) % period, (iy + oy) % period, (ix + ox) % period]
                d = gv[..., 0] * (fx - ox) + gv[..., 1] * (fy - oy) + gv[..., 2] * (fz - oz)
                w = (ux if ox else 1 - ux) * (uy if oy else 1 - uy) * (uz if oz else 1 - uz)
                acc += w * d
    return acc * 1.5


def fbm(fn, n, base, seed, octaves=3, gain=0.5):
    acc, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        acc = acc + amp * fn(n, base * (2 ** o), seed + 101 * o)
        total += amp
        amp *= gain
    return acc / total


def stretch(a):
    lo, hi = np.percentile(a, 0.5), np.percentile(a, 99.5)
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def mips(vol):
    """vol: (n, n, n, 4) float -> list of mip levels (box filter, tiling-safe for power-of-two sizes)."""
    levels = [vol]
    while levels[-1].shape[0] > 1:
        v = levels[-1]
        n = v.shape[0] // 2
        levels.append(v.reshape(n, 2, n, 2, n, 2, 4).mean(axis=(1, 3, 5)))
    return levels


def write_dds(path, vol):
    n = vol.shape[0]
    levels = mips(vol)
    header = struct.pack('<4s7I', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x800000, n, n, 0, n, len(levels))
    header += b'\0' * 44
    header += struct.pack('<8I', 32, 0x41, 0, 32, 0x00ff0000, 0x0000ff00, 0x000000ff, 0xff000000)
    header += struct.pack('<5I', 0x1000 | 0x8 | 0x400000, 0x200000, 0, 0, 0)
    assert len(header) == 128
    with open(path, 'wb') as f:
        f.write(header)
        for lv in levels:
            b = np.clip(lv * 255.0 + 0.5, 0, 255).astype(np.uint8)
            f.write(b[..., [2, 1, 0, 3]].tobytes())   # A8R8G8B8 = bytes B, G, R, A


def read_a8_volume(raw):
    """Level 0 of a legacy 8-bit volume DDS -> (n, n, n) float in [0, 1]."""
    _, size, flags, h, w, pitch, depth, mipc = struct.unpack('<4s7I', raw[:32])
    bits = struct.unpack('<I', raw[88:92])[0]
    assert raw[:4] == b'DDS ' and depth == h == w and bits == 8, 'unexpected noise3d.dds format'
    n = w
    return np.frombuffer(raw[128:128 + n ** 3], np.uint8).reshape(n, n, n).astype(np.float32) / 255.0


def upsample2(v):
    """Trilinear 2x upsampling with wrap (same look at the same normalised coordinates)."""
    for axis in range(3):
        prev, nxt = np.roll(v, 1, axis), np.roll(v, -1, axis)
        out = np.stack([0.75 * v + 0.25 * prev, 0.75 * v + 0.25 * nxt], axis=axis + 1)
        shape = list(v.shape)
        shape[axis] *= 2
        v = out.reshape(shape)
    return v


def own_channels():
    n = 128
    p = stretch(fbm(perlin, n, 4, 7, octaves=4) * 0.5 + 0.5)
    w4, w8, w16, w32 = (worley(n, c, 10 + c) for c in (4, 8, 16, 32))
    pw = stretch(w4 + p * (1.0 - w4))
    low = stretch(w4 * 0.625 + w8 * 0.25 + w16 * 0.125)
    fine = stretch(w8 * 0.625 + w16 * 0.25 + w32 * 0.125)
    return pw, low, fine


def read_vanilla(game):
    import zipfile
    with zipfile.ZipFile(os.path.join(game, 'Engine', 'Engine.pak')) as z:
        return z.read(TEXTURE)


def generate(game, out=OUT, force=False):
    """Write dist/noise/noise3d.dds (cached by VERSION and the vanilla file) -> path."""
    import hashlib
    os.makedirs(out, exist_ok=True)
    vanilla = read_vanilla(game)
    key = '%d %s' % (VERSION, hashlib.sha256(vanilla).hexdigest())
    stamp, path = os.path.join(out, 'version.txt'), os.path.join(out, 'noise3d.dds')
    if force or not (os.path.exists(path) and os.path.exists(stamp) and open(stamp).read().strip() == key):
        print('  generating the noise volume (v%d)' % VERSION)
        a = read_a8_volume(vanilla)
        while a.shape[0] < 128:
            a = upsample2(a)
        pw, low, fine = own_channels()
        write_dds(path, np.stack([pw, low, fine, a], axis=-1))
        open(stamp, 'w').write(key)
    return path


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    p = generate(a.game, a.out, a.force)
    print('%s %d bytes' % (p, os.path.getsize(p)))
