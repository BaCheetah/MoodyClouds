MoodyClouds
===========
Vanilla has clouds. This has weather hanging over your head.


INSTALL
-------
  1. Extract the zip into your game folder, the one that contains Bin, Data and Engine.
     Everything lands in Engine.
  2. Open Data\pak.cfg in Notepad. Directly below the line engine\shadersbin.pak add this
     line and save. Using Bohemian Skies? Remove its line here.

         engine\MoodyClouds.pak

  3. Start the game.
  Clouds look like before? Then the line in pak.cfg is missing or sits above
  engine\shadersbin.pak.

GOOD TO KNOW
------------
  - This is the expensive one. On a cloudy day it adds about 3.5 ms per frame over vanilla
    (RTX 5070 Ti, 2560x1440, DLSS upscaling, Volumetric Effects on Experimental). If your
    graphics card is the limit, 60 fps become about 50. A weaker card pays more.
  - Too slow or too soft? Volumetric Effects decides how sharp the game draws its clouds: at
    half resolution on Experimental, at a quarter on every lower setting. Lower is cheaper,
    but softer.
  - Manual install, about two minutes. It replaces an engine file, so Vortex and the in-game
    mod list cannot load it. You copy one file and add one line.
  - One cloud shader at a time. Does not work together with Bohemian Skies or any other mod
    that replaces Clouds.cfx or noise3d.dds.
  - Works with every regular Mods folder mod.

UNINSTALL
---------
  Remove the line engine\MoodyClouds.pak from Data\pak.cfg and delete Engine\MoodyClouds.pak
  and the two Engine\MoodyClouds_ text files. Vanilla clouds are back on the next start.

UPDATE
------
  - Updating: extract the new zip over the old one, the pak.cfg line stays.
  - Still the old look after an update? Clear the shader cache: close the game and delete
    the folder Saved Games\kingdomcome2\shaders\cache in your Windows user folder; the game
    builds it again (the first minutes can stutter). On AMD also reset the driver's cache:
    AMD Software, Settings, Graphics, Advanced, Reset Shader Cache.
  - After a game update: Steam may restore pak.cfg, just add the line again. If a patch
    changes the cloud shader, wait for an update of MoodyClouds.

LINKS
-----
  MoodyClouds   https://www.nexusmods.com/kingdomcomedeliverance2/mods/4106
  Source        https://github.com/BaCheetah/MoodyClouds
  MoodyRain     https://www.nexusmods.com/kingdomcomedeliverance2/mods/4064
  MoodyWeather  https://www.nexusmods.com/kingdomcomedeliverance2/mods/4108
  MoodyLUT      https://www.nexusmods.com/kingdomcomedeliverance2/mods/4188
