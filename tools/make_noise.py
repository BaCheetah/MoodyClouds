"""Generate the MoodyClouds noise volume (our own, deterministic) as uncompressed volume DDS files.

  python -I tools/make_noise.py [--out dist/noise] [--force]

  moodyclouds_shape.dds   128^3 RGBA8, tiles in all three axes
      R = Perlin-Worley (soft billows with cell structure), G/B/A = inverted Worley fBm at 4 / 8 / 16 cells
  (the shader samples the same volume at a small tile for the fine detail: two path textures collided on one register)

Format: legacy DDS header, A8R8G8B8, full mip chain, DDSCAPS2_VOLUME (the layout the engine loads for volume textures
declared by path in a .cfx). Needs numpy. The files are build output (not committed); the build calls generate().
"""
import argparse
import os
import struct

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist', 'noise')
VERSION = 1   # bump when the noise changes (cached files are rebuilt)
FILES = ('moodyclouds_shape.dds',)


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


def shape_volume():
    n = 128
    w4, w8, w16 = (fbm(worley, n, c, 10 + c) for c in (4, 8, 16))
    p = stretch(fbm(perlin, n, 4, 7, octaves=4) * 0.5 + 0.5)
    pw = stretch(w4 + p * (1.0 - w4))   # Perlin-Worley: billows inside the cell structure
    return np.stack([pw, stretch(w4), stretch(w8), stretch(w16)], axis=-1)


def generate(out=OUT, force=False):
    """Write the volume into out (cached by VERSION) -> {file name: path}."""
    os.makedirs(out, exist_ok=True)
    stamp = os.path.join(out, 'version.txt')
    paths = {f: os.path.join(out, f) for f in FILES}
    fresh = os.path.exists(stamp) and open(stamp).read().strip() == str(VERSION) and all(map(os.path.exists, paths.values()))
    if force or not fresh:
        print('  generating noise volumes (v%d)' % VERSION)
        write_dds(paths[FILES[0]], shape_volume())
        open(stamp, 'w').write(str(VERSION))
    return paths


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    for name, p in generate(a.out, a.force).items():
        print('%s %d bytes' % (p, os.path.getsize(p)))
