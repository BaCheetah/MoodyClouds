"""Dev build with tunable look values (never released).

All MoodyClouds look values live in one #define block of the shader ("MoodyClouds: tuning begin/end"). The dev build
moves that block into Shaders/HWScripts/CryFX/MoodyCloudsTuning.cfi, keeps the tuned values in a LOOSE copy next to the
game and compiles them in (ShaderCacheGen; edit, rebuild, restart the game).

  python -I tools/build_dev.py [--game <game>] [--modtools <KCD2Mod>] [--from-work] [--reset] [--set NAME=VALUE ...]
                               [--no-install]
      builds dist/dev/Engine/MoodyClouds.pak (cfx + cfi + cfxb + cfib), installs it into <game>/Engine, keeps the
      loose MoodyCloudsTuning.cfi (merged with the current block; --reset overwrites it), applies --set values to it,
      and removes the game's user-cache binaries of the clouds shader so the game cannot run a stale build.
      Close the game first. Register the pak once with tools/pakcfg.py moodyclouds.

  python -I tools/build_dev.py --adopt "<game>/Engine/Shaders/HWScripts/CryFX/MoodyCloudsTuning.cfi"
      copies the tuned #define values (MC_DEBUG_VIEW excluded) into src/shader/Clouds.patch.json and into the tuning
      block of work/Clouds.cfx, so patch and work copy stay in step.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

MOD = build.MOD
ROOT = build.ROOT
CFI, CFIB, DEFINE, DEV_ONLY = MOD.cfi, MOD.cfib, MOD.define, MOD.dev_only
split_tuning, merge_tuning, read_values, adopt = MOD.split_tuning, MOD.merge_tuning, MOD.read_values, MOD.adopt
clear_user_cache = MOD.clear_user_cache

if __name__ == '__main__':
    MOD.main_dev(__doc__)
