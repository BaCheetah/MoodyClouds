# MoodyClouds — Measured Findings

Numbers refer to the KCD2 Steam version (game 1.5.x), vanilla `Clouds.cfx` SHA-256 `ae29adedb30f15cd…` (pinned in `src/shader/Clouds.patch.json`).

## 1. Which cloud path runs (S3) ✅ (2026-12-02, offline)
- The game's precompiled shader cache `Engine\ShaderCache.pak` ships real bytecode for `clouds@rendercloudmonolithiccs` (41 KB), `cloudshadowgencs`, `computecloudmapcs`, `densityreadbackcs`, `reprojectcloudsps`, `cloudsblendps`, but only **16-byte stubs** for `clouds@rendercloudcs` and `clouds@injectclouddensityandshadowcs`.
- The user cache (`Saved Games\kingdomcome2\shaders\cache\d3d12\cg?shaders\`) showed the same after BohemianSkies runs: monolithic, shadow gen, cloud map, readback, reproject and blend compiled with real sizes, `rendercloudcs` / `injectclouddensityandshadowcs` 0 bytes.
- → **Only `RenderCloud_Monolithic` renders the clouds** (with the reproject + blend passes after it). The froxel path (`RenderCloudCS`) and the 3D density injection never run. All look work goes into the monolithic kernel and the functions it calls.
- Consequence for the gameplay rule (PLAN 1.2, S4): `DensityReadbackCS` runs, but the 3D density volume it samples is written by the inject pass, which never runs. The engine rain that follows the cloud field (MoodyWeather findings §11) therefore most likely comes from CPU-side data (cloud map / TOD), not from the shader density. Still to confirm in game (S4): a storm under MoodyClouds rains like vanilla.

## 2. Build pipeline ✅ (2026-12-02)
- `ShaderCacheGen` builds the 16 `clouds@` combinations (`src/shader/ShaderList.txt`, from the mod tools' full shader list) in **~10 s** (MoodyRain's `PostEffectsGame` takes much longer): edit → build → restart is a short loop.
- Release pak: `Clouds.cfx` 116 KB + `clouds.cfxb` 91 KB. Dev pak adds `MoodyCloudsTuning.cfi` and `moodycloudstuning.cfib` (106 bytes).
- The game keeps compiled per-technique binaries of the clouds shader in the user cache; `build_dev.py` and `pakcfg.py` remove the `clouds@*` entries so a new build is never shadowed by an old one. (BohemianSkies ships 16-byte stub binaries for the same purpose; vanilla's own `ShaderCache.pak` uses 16-byte stubs for combinations it does not ship.)
- `pak.cfg` treats lines starting with `-` as comments: `pakcfg.py` switches between MoodyClouds and BohemianSkies by commenting a line out (`- (off) engine\…`).

## 3. Open
- S1 adaptive A/B, S2 (not needed any more: real cfxb builds in 10 s), S4 rain under storms, S5 the cbuffer table (dev view 1 is built, needs the screenshot tour), S6 own 3D textures by path, S7 time source.
