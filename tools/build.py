"""Build MoodyClouds from your own KCD2 installation.

  python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>" [--from-work]

Steps
  1. reads Clouds.cfx from your game's Engine/Shaders.pak
  2. applies src/shader/Clouds.patch.json (refuses if your game version differs and names the hunks that moved)
     --from-work instead takes work/Clouds.cfx (dev: build before regenerating the patch)
  3. compiles clouds.cfxb with the official ShaderCacheGen (16 clouds@ combinations, src/shader/ShaderList.txt)
  4. builds the cloud noise texture (tools/make_noise.py) and writes dist/package/Engine/MoodyClouds.pak and
     dist/MoodyClouds-<version>.zip

--game and --modtools default to the environment variables KCD2_GAME and KCD2_MODTOOLS.
The pipeline itself is tools/_moodykit/shader.py (generated from the MoodySuite toolkit).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _moodykit import shader  # noqa: E402
import make_noise  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write_textures(z, game):
    """Our noise3d.dds (own noise in RGB, the user's vanilla noise in A), see tools/make_noise.py."""
    z.write(make_noise.generate(game), make_noise.TEXTURE)


MOD = shader.ShaderMod(ROOT, 'MoodyClouds', 'MC',
                       cfx='Shaders/HWScripts/CryFX/Clouds.cfx',
                       cfxb='Shaders/Cache/D3D12/clouds.cfxb',
                       patch='src/shader/Clouds.patch.json',
                       user_cache='clouds@*',
                       package_extra=write_textures)

# names the other tools (build_dev.py, pakcfg.py) use
CFX, CFXB, PKG, DIST, WORK, PAK_NAME = MOD.cfx, MOD.cfxb, MOD.pkg, MOD.dist, MOD.work, MOD.pak_name
read_pak, game_running = shader.read_pak, shader.game_running
apply_patch, vanilla_cfx, modded_cfx, compile_cfxb = MOD.apply_patch, MOD.vanilla_cfx, MOD.modded_cfx, MOD.compile_cfxb

if __name__ == '__main__':
    MOD.main_build(__doc__)
