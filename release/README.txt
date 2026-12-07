MoodyClouds - volumetric clouds that read as real weather, for Kingdom Come: Deliverance II
Nexus:  https://www.nexusmods.com/kingdomcomedeliverance2/mods/4106
Source: https://github.com/BaCheetah/MoodyClouds

Best together with its sister mods MoodyWeather (weather changes) and MoodyRain (rain drops):
MoodyWeather: https://www.nexusmods.com/kingdomcomedeliverance2/mods/4108
MoodyRain:    https://www.nexusmods.com/kingdomcomedeliverance2/mods/4064

INSTALL
  1. Extract this zip into your KCD2 game folder (the folder that contains Bin, Data and Engine),
     e.g. ...\steamapps\common\KingdomComeDeliverance2
     -> everything lands in the Engine folder: MoodyClouds.pak, plus MoodyClouds_README.txt and
        MoodyClouds_CHANGELOG.md next to it. Nothing is added to the game folder itself.
  2. Open Data\pak.cfg with Notepad. Directly below the line
         engine\shadersbin.pak
     add this new line and save:
         engine\MoodyClouds.pak
  3. If you use Bohemian Skies: remove its line from Data\pak.cfg. Both replace the cloud shader,
     only one of them can run.
  4. Start the game.

UNINSTALL
  Remove the line "engine\MoodyClouds.pak" from Data\pak.cfg and delete Engine\MoodyClouds.pak
  (and Engine\MoodyClouds_README.txt / Engine\MoodyClouds_CHANGELOG.md).

AFTER A GAME UPDATE
  Steam may restore Data\pak.cfg - just add the line again.
  If a game patch changes the cloud shader, wait for a MoodyClouds update (uninstalling always restores vanilla).

PERFORMANCE
  MoodyClouds costs a little more GPU time than vanilla clouds: up to about +0.5 ms per frame on a cloudy
  day and about +0.1 ms in storms in the measured scenes; skies with many broken clouds and open gaps
  cost more (up to about +3 ms in an earlier test). Per rendered frame, without frame generation;
  RTX 5070 Ti, 2560x1440, Volumetric Effects on Experimental. Lower Volumetric Effects settings
  render the clouds at a lower resolution: cheaper, with less fine detail on near clouds.
  These numbers were measured with 1.0.0. 1.1.0 does more work on grey skies (cells, clean edges,
  structured undersides), so expect it to cost somewhat more there; new numbers will follow.

NOTES
  - Not a Mods\ folder mod: it overrides engine files, so Vortex / the in-game mod list cannot load it.
    Install manually as described above.
  - The line must come after engine\shadersbin.pak, otherwise the vanilla shader wins.
  - Do not combine with other mods that replace Clouds.cfx or EngineAssets\Textures\noise3d.dds
    (e.g. Bohemian Skies).
  - Developed and tested with "KCD2 - Native DLSS Frame Generation" by chronicallybored
    (recommended for FPS headroom):
    https://www.nexusmods.com/kingdomcomedeliverance2/mods/3942
