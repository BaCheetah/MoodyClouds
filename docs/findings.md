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

## 3. Shader inputs per weather (S5, first two points) (2026-12-02)
`MC_DEBUG_VIEW 1`, `MC_DEBUG_BRIGHT 0.25` (readable; at 4.0 the table bloomed away and 1-px glyphs smeared in the upscale). Day 52, kutnohorsko, 2560×1440, volumetric effects at the user's setting, `user.cfg` 96 steps.
- **A** = `cloudy_no_rain` (set with rebuild) at 16.74 h, rain 0. **B** = `foggy_storm` (set with rebuild at 16.84 h), shot at 19.93 h (dusk), rain 0.87. B mixes weather and time of day; the full tour (every group × 07 / 12 / 19 / 23 h) is still open.

| row | value | A cloudy 16.7 h | B storm 19.9 h |
|---|---|---|---|
| 0 | cloud base altitude (km) | 3.566 | **0.500** |
| 0 | layer thickness (km) | 3.567 | **4.000** |
| 0 | global cloudiness | 0.406 | 0.760 |
| 0 | upsampling scale (`cloudGenParams.w`) | 0 | 0 |
| 1 | sun colour luminance (log2) | 6.038 (2.59) | 0.121 (-3.05) |
| 1 | sky light luminance (log2) | 0.465 (-1.11) | 0.141 (-2.83) |
| 2 | sky lighting factor | 7.853 | **0.000** |
| 2 | sun single scatter | 8.0 | 0.05 |
| 2 | sun low order | 3.85 | 3.0 |
| 2 | sun low-order anisotropy g | 0.192 | 0.8 |
| 3 | sun high order | 0.6 | 0.893 |
| 3 | multi-scatter attenuation | 1.0 | 1.0 |
| 3 | multi-scatter preservation | 0.406 | 0.2 |
| 3 | ground lighting factor | 5.156 | 7.713 |
| 4 | scatter / extinction coefficient | 0.707 / 0.714 | same |
| 4 | powder factor | 4.0 | 0.5 |
| 4 | shading LOD threshold | 0.7 | 0.7 |
| 5 | shape noise intensity / softness | 0.526 / 0.089 | 0.9 / 0.1 |
| 5 | base/height ratio | 0.046 | 0.5 |
| 5 | density scale | 0.04 | 0.04 |
| 6 | max view distance / max march distance (km) | 190 / 20 | same |
| 6 | max step num | 96 (= `r_VolumetricCloudsRaymarchStepNum`) | 96 |
| 6 | horizon height | ≥ 1000 in magnitude (dashes) | same |
| 7 | sun direction | (-0.577, 0.526, 0.624) | (-0.193, 0.969, 0.155) |
| 7 | camera height (km) | 0.095 | 0.095 |
| 8 | cloud anim offset x / y (km), z, w | 3.017 / 2.215, 0, 0 | 3.095 / 2.232, 0, 0 |
| 9 | `vfTimeParams` | 646.7, 323.3, 161.7, 80.8 | 988.3, 494.1, 247.1, 123.5 |
| 10 | noise frame count (1024 cycle), jitter offset | 541, 0.720 | 388, 0.244 |
| 10 | density remap min / max | 0 / 1 | 0 / 1 |
| 11 | fog scattering colour luminance | 0.195 | 0.003 |
| 11 | fog colour-gradient base luminance | 0 | 0 |
| 11 | cloud image size | **854 × 480** | same |

What this means for the plan:
- **The cloud image is 1/3 of the screen** (854×480 at 2560×1440) and upscaled. Fine detail must survive the upscale and the temporal blend: detail scale is chosen per output pixel, edges need the sharp upscale (Phase 4), and dev-view glyphs need ≥ 3 px strokes.
- **Storm sky lighting factor is 0** (and sun single scatter 0.05, fog scattering colour ~0): with vanilla lighting the storm clouds get only ground light and high-order sun. This is the cause of the black patches BohemianSkies had to patch. MoodyClouds needs an ambient floor that does not come from the sky lighting factor (PLAN Phase 3.5); the fog colour is no help here (≈ 0 too).
- **Storm geometry is already a tower**: base 500 m, 4 km thick, base/height ratio 0.5. The cumulonimbus / anvil look (L2) can key on thickness ≥ ~3 km + low base; the cloudy profile is a high, thin-based deck (base 3.6 km, base/height ratio 0.046).
- Powder 4.0 vs 0.5 and anisotropy 0.19 vs 0.8 change a lot between profiles: our lighting should take these as inputs (or blend from them), so the TOD profiles keep their character.
- `vfTimeParams.x` grows with time (×½, ×¼, ×⅛ in y/z/w); the two values 51 real seconds apart differ by 342, so it is not real seconds (a time skip may have happened in between). S7 still open.
- The wind / anim offset is in metres (km shown), small motion between the shots.

## 4. Own textures by path (S6, in progress, 2026-12-02)
- BohemianSkies does **not** bind its noise volume by path: its comment says the volume is bound through the engine's `VolCloudNoiseTex` (t6) by a weather mod setting `GlobalCloudNoiseVolumeTexture`. So the path binding is not proven by it.
- Vanilla binds one texture by path (`VolCloudMiePhaseTex : register(t12) = "%ENGINE%/…/cloud_mie_phase_function.dds"`).
- Two path-bound `Texture3D` declarations (`t14`, `t15`) failed in ShaderCacheGen: *resource McShapeTex at register 14 overlaps with resource McDetailTex at register 14* (the CryFX parser seems to reassign the slot of path-bound textures). With **one** path-bound volume (`McShapeTex`, t14) the build passes. The shader now samples that one volume at two tiles (billows + detail).
- **In game the path-bound volume stayed black** (`MC_DEBUG_VIEW 3`, user check): the game does not load our own path-bound texture in this shader. Unknown why (vanilla's path-bound Mie LUT works; maybe only files the engine knows / preloads). Not pursued.
- **What the engine binds instead**: `WHGame.dll` holds the default `%ENGINE%/EngineAssets/Textures/noise3d.dds` next to the level setting `GlobalCloudNoiseVolumeTexture` (absent in `mission_mission0.xml` → default). That file is the cloud noise `VolCloudNoiseTex` (t6). Vanilla: 64³, 8 bit alpha only (`.w` in every sampler).
- Other users of `noise3d.dds`: `DeferredSnow.cfx` (frost variation, `.w`) and `TemplBeamProc.cfx` via `NOISE_3D_MAP` (`.a`). All read only alpha.
- → MoodyClouds ships its own `EngineAssets/Textures/noise3d.dds` (our engine pak overrides `Engine.pak`): 128³ A8R8G8B8, our noise in RGB, the **user's vanilla alpha** (read from `Engine.pak` at build time, trilinearly upsampled 64³ → 128³; box-down comparison to vanilla: mean abs diff 0.0024, correlation 0.9994) in A. Vanilla users of the texture see the same noise. Check: `MC_DEBUG_VIEW 3` shows R / G / B / A slices of t6 (RGB black = our file not loaded).

- **In game ✅** (2026-12-02, `MC_DEBUG_VIEW 3`): all four channels of t6 show (R billows, G cells, B fine cells, A vanilla noise). Our `noise3d.dds` is loaded and the shape code samples it.
- First look at the shape (`cloudy_no_rain`, `semicloudy_clear`, `foggy_storm` at ~13 h, looking up): not judgeable. The sky looking up was blown out white in both dry weathers (also in the earlier vanilla shots), the storm base seen from below is a smooth grey. → `MC_DEBUG_VIEW 4`: split screen, left half vanilla density, right half MoodyClouds, for A/B in one frame.

## 5. First split-screen A/B (`MC_DEBUG_VIEW 4`, 2026-12-02, day 51)
Left half vanilla density, right half MoodyClouds, same frame. Open field, looking at the horizon.
- `cloudy_no_rain` 11.85 h, `semicloudy_clear` 11.97 h: **sky and fields blown out white in both halves**, no cloud visible. Not caused by MoodyClouds: screenshots from 2026-12-01 23:31 (before MoodyClouds, BohemianSkies installed) show the same white sky and burnt highlights. Suspects: HDR output captured as SDR by `r_GetScreenShot`, or the grading after the ERVWHDO removal. User: likely an HDR quirk (HDR on, screenshot tools clip it); look-tuning screenshots are taken with HDR off from now on.
- `foggy_storm` 12.31 h and a series 16.8–17.3 h: vanilla = a dark, smooth, flat deck; MoodyClouds = visible bodies and billows (the shape works), but **clearly lighter and thinner** than vanilla. Cause: the erosion leaves about half the vanilla mean density, so less self-shadowing. → `MC_DENSITY` 1 → 2, new `MC_STORM_DENSITY` 1.5 for tower layers.

### 5b. Second A/B, HDR off (`MC_DENSITY 2`, `MC_STORM_DENSITY 1.5`, day 51 11.6–14.4 h)
User: "sieht jetzt schon echt geil aus".
- `cloudy_no_rain`: vanilla = soft grey sheet with faint lumps; MoodyClouds = defined cumulus with crisp, bright, billowed tops and shaded bases, depth towards the horizon. But **less coverage**: blue gaps where vanilla is closed.
- `semicloudy_clear`: vanilla = several fair-weather cumulus; MoodyClouds = **nearly empty sky** (a few small clouds near the horizon). Small clouds are mostly vanilla edge band (envelope < 1), which the erosion removes.
- `foggy_storm`: darkness now matches vanilla; MoodyClouds shows more structure (lighter billows and a tower mass near the horizon) where vanilla is uniform.
- → `MC_COVERAGE_GAIN` 1.5 (envelope widened before the erosion), `MC_COVERAGE_BIAS` 0.05 → 0.12, `MC_SHAPE_EROSION` 0.8 → 0.7. Goal: about vanilla's cloud amount per weather, with our shapes.

### 5c. Third A/B (`MC_COVERAGE_GAIN 1.5`, `MC_COVERAGE_BIAS 0.12`, `MC_SHAPE_EROSION 0.7`, day 51 11.5 h)
- `cloudy_no_rain`: cloud amount now close to vanilla. MoodyClouds: a broken deck with distinct white cumulus heads and a few blue gaps; vanilla: a softer, flatter sheet.
- `semicloudy_clear`: a cumulus field along the horizon and large single clouds, about vanilla's amount.
- → Coverage settled for now. Open for Phase 3: the bodies are lit fairly flat (bright white puffs, little light/shadow variation across a cloud, no silver lining); the fine detail barely shows at the 1/3-resolution cloud image.

### 5d. Phase 3 lighting, first A/B (day 51 18–20 h and storm, HDR off)
- Light model (right half, `MC_LIGHTING 1`): dual-lobe HG sun phase instead of the Mie table, two sun octaves with weaker extinction, powder only on the sun light and fading towards the sun, an extra diffuse sky light graded by height. Vanilla gives cloud tops no sky light at all: its `skyShadow = lerp(preservation, 0, exp(-OT_up * att))` is 0 where nothing lies above.
- `semicloudy_clear` / `cloudy_no_rain` afternoon to sunset: a clear win. Lit tops, shaded undersides, glowing orange rims at sunset, real volume. Vanilla looks flat and washed out next to it.
- Night: our clouds show grey-blue in the moonlight, while vanilla's are nearly invisible.
- Storm: flat salmon-pink and much brighter than vanilla's blue-grey with its dark structure. Causes:
  - The sky-factor floor (1.5) lit the storm with the warm dawn sky in-scatter.
  - Removing the powder from the non-sun light also hurt: storm profiles get their darkness from the vanilla powder (`powderFactor` 0.5).
  - Fix: vanilla powder stays on the vanilla light, only our new diffuse term skips it, and `MC_SKY_FLOOR` went down to 0.3.
- Second round after the fix (storm at dawn, fair weather at midday):
  - Storm: as dark as vanilla, with the same blue-grey. On top it shows structure (shelf edges, layered undersides) and warm dawn light in thin spots. Vanilla is one flat sheet.
  - Fair weather: crisp cumulus with lit tops and shaded bases, no dark rims. Vanilla shows soft, blurry blobs.
  - User verdict: "pure Kunst am Gamehimmel". Phase 3 defaults settled for now.

### 5e. Storm tour with the new light march (`mwp_hold foggy_storm 1`, day 51 18.5 h to day 52 ~6 h)
- Evening storm (18.5–19.5 h): dark and closed like vanilla, with more structure. Where vanilla shows white-lit holes, ours shows lit holes with shaded billow walls.
- Night storm (20–3 h): both halves equally dark. No light jump seen across dusk or night.
- Possible lightning flash at about 3:30: only the right half lit up briefly, and it looked good (no shot). Hypothesis: the flash raises the sky light. Vanilla storms ignore sky light (factor 0), while our diffuse term with `MC_SKY_FLOOR` follows it. To check with a shot (S8).
- Lightning in slow motion (phone video of the split screen, dawn storm):
  - The engine bolt (a sprite, `FogPassWithLightning`) strikes on the right, and a white glow band sits in the fog along the horizon.
  - During the flash the whole sky washes out to a flat lilac on both halves. Only on the right do cloud bases behind the bolt keep a little dark structure.
  - The clouds are not lit from the bolt's position (the cloud shader gets no `LightningPos`), so a bright core inside the cloud near the strike is still S8 work.
- Dawn storm (4–6 h): looking towards the sun, the right half was clearly brighter and warmer (beige-pink) than vanilla's blue-grey. Cause: the vanilla low-order sun lobe (storm anisotropy 0.8, strongly forward) lost its powder through `MC_POWDER_VIEW`. Fix: that lobe keeps the vanilla powder; only the single scattering and our octaves get the view-dependent powder.
- Dawn storm after the fix (day 52 ~4–7 h, same spot): no pink glow left.
  - The right half is as dark and grey as vanilla.
  - Storm towers on the horizon stand as dark silhouettes against the pink dawn sky.
  - Later the shelf-cloud edges and layered undersides show. Vanilla shows lone, bright white-lit blobs instead.
  - → Phase 3 items 6 and 7 are done (no light jumps from dusk through night to dawn).

### 5f. High cloud layer, first A/B (day 52, fair to cloudy, sunset, night; HDR off)
- Cirrus on fair days: streaky, wind-swept fields, mostly over part of the sky. Vanilla has empty blue sky there. User: "wieder großartiges Improvement".
- Cirrocumulus cells on fair/cloudy days: fine dappled fields between and above the cumulus.
- Sunset: the high layer glows orange-pink above the darker sky (lit with the main clouds' light), the strongest picture of the tour.
- Night: the high layer stays dark; no glowing sheets.
- Weak spot: in dense cirrus fields the stretched Worley rings formed regular parallel bands like contour lines. Changes:
  - Perlin-Worley fibres, broken up by a second, finer fibre set at another angle.
  - `MC_CIRRUS_STRETCH` 6 → 4 and `MC_CIRRUS_WARP` 0.35 → 0.5.
- After the fix: soft, irregular cirrus wisps behind the cumulus with no banding. The user saw no flicker anywhere while panning. The high layer is settled for now.

### 5g. Ground shadows, rain coupling and virga (2026-12-02, offline)
- Ground cloud shadows and the rain simulation both read the cloud shadow volume:
  - `ShadowMaskGen.cfx` samples `TS_VolCloudShadow` (`GetVolumetricCloudShadow`).
  - `DensityReadbackCS` in `Clouds.cfx` reads one value of a density volume "for rain simulation".
  - That volume is built by `CloudShadowGenCS` (in the shader list), which calls `GetCloudDensity` and therefore our shape (full detail, `g_McDist` 0).
- → Ground shadows and rain should already follow the MoodyClouds shape (S4 mostly answered). The storm hold in §5e kept rain at 0.95–1.0.
- Open: whether `CloudShadowNoiseTex` (t0 of that pass) is also our `noise3d.dds`. If it were another texture, the shadows would not match the visible clouds. Check by eye: do sun patches on the ground match the clouds overhead?
- Virga (Phase 5):
  - In storms (same tower factor as the shape) the view march reaches `MC_VIRGA_DEPTH` below the cloud base.
  - Below the base the density is vertical streaks under dense cells, fraying out downwards.
  - It fades in only beyond 2.5–7 km (near rain stays MoodyRain's).
  - Only the view march sees it (`g_McVirga`), never the shadow volume or the rain readback.
- In game (storm held, day 51 ~15 h, A/B): soft dark streaks over the distant tree line below the cloud base, only on the right half. Near the player nothing changes. User: "Schleier sieht gut aus". Subtle in stills; there is chimney smoke at the same spot, so judge it in motion.
- Ground shadows: still open, because the test weather (`cloudy_no_rain` at 15.6 h) had no direct sun patches.

### 5h. Fine detail and a pan (2026-12-02)
- All A/B rounds since §5 ran with the in-game volumetrics setting "experimental" (user, after the fact). So far no problems.
- Close cloudy sky overhead (A/B): the right half shows billowy cauliflower edges, frayed rims and sharp blue gaps. The vanilla half is a soft grey veil. → The detail shows on near clouds. §5c ("barely visible") was about clouds several km away, where `MC_DETAIL_FAR*` fades it out on purpose.
- Pan (phone video, ~10 s, along the horizon): no flicker or crawling of the edges, no ghosting at the rims, the split line stays clean.

## 6. Lightning (2026-12-02, offline)
- `WHGame.dll`: *Lightning is enabled when lightningThreshold < rainIntensity* (`wh_env_LightningThreshold`), plus `wh_lightning_effect`, `wh_r_LightningIndoorsAttenMultiplier`, `wh_r_LightningIndoorsSceneDepthOffset`, "Volumetric Fog Lightning".
- The flash is drawn by `HDRPostProcess.cfx` technique `FogPassWithLightning`: a glow around `LightningPos` (xyz world position, w indoor depth offset) with `LightningColSize` (rgb colour, w attenuation), integrated along the view ray in the fog pass. The cloud shader does not get these values; the glow already lies over the sky and clouds.
- Ideas for lit clouds (PLAN Phase 5): (a) test whether `LightningPos` / `LightningColSize` declared in `Clouds.cfx` get values (unlikely: set by name for the fog pass); (b) patch the fog lightning pass itself (`HDRPostProcess.cfx`) to light cloud bodies from inside, using the cloud depth / transmittance targets if they are bound there; (c) an own flicker inside storm towers without the engine's timing (rejected: flash and thunder would not match).
- S8 offline check (2026-12-02):
  - `LightningPos` / `LightningColSize` are loose per-shader parameters, declared only in `HDRPostProcess.cfx`. `Clouds.cfx` reads everything from its `vc` cbuffer, which has no lightning field, so idea (a) is out.
  - In game (§5e) our clouds already brighten with the flash through the diffuse sky light, while vanilla storms do not.
  - Lit cloud bodies need idea (b): a second patched engine file, `HDRPostProcess.cfx`. Check for conflicts with other mods before doing it.
- S8, idea (b) checked offline: the fog lightning pass (`FogPassWithLightningPS`) is an additive glow, `1/(1+|x-L|²)` integrated along the view ray up to the scene depth. It has no cloud data:
  - The only named cloud textures are `TS_CloudShadow` / `TS_VolCloudShadow`.
  - Mapping the shadow volume needs `CloudShadowParams` / `CloudShadowAnimParams`, and those live in `CBShadowSampling`, which only the shadow passes bind.
  - → A glow shaped like the clouds around the bolt is not reachable from either shader without engine code. MoodyClouds keeps the current behaviour: all cloud bodies brighten with the flash through the diffuse sky light (§5e). S8 closed.

## 6b. Cost (Phase 4, short bench, 2026-12-02)
- Setup:
  - `mb_ab r_VolumetricClouds 0 1 8 6`, i.e. the cost of the clouds as on minus off, paired medians of 6 pairs.
  - Same save (day 51, ~12 h) for both packs: `cloudy_no_rain` and `foggy_storm`, set instantly.
  - Volumetrics "experimental", 2560×1440.
  - MoodyClouds as of commit `1f8afe9` plus the dev pak without the split view.
  - Raw lines in `notes/bench/` (local).

| Weather | Vanilla | MoodyClouds | Extra |
|---|---|---|---|
| `cloudy_no_rain` | +1.46 ms (+13.5 %) | +4.58 ms (+43.3 %) | **+3.1 ms** |
| `foggy_storm` | +0.60 ms (+4.9 %) | +1.11 ms (+9.7 %) | **+0.5 ms** |

- Spread was small (sd 0.1–0.3 ms per phase) and the player did not move.
- The camera pitch differed (MoodyClouds 19.4°, vanilla 13.6°, so a bit less sky in the vanilla run). The extra cost is therefore an upper bound.
- At 94 fps base that is 66 fps with MoodyClouds against 81 with vanilla (fair weather), and 80 against 79 in storms (dense decks end the march early).
- Likely biggest levers, if wanted: full-detail density in the 8 light-march samples per view sample, and the second noise tap (detail) on far samples.

- S1 adaptive A/B, S4 rain under storms, S5 full tour, S6 in-game check, S7 time source.

## 7. Full-resolution clouds (MoodyBot WHGame.dll patch, 2026-12-02)
- The cloud buffer size comes from one function in `WHGame.dll`: `ratio = clamp(r_VolumetricClouds, 1, 2)`, the size is halved `ratio` times (1 = 1/2, 2 = 1/4). `r_VolumetricClouds` 3 or 4 is plain 1/4 in vanilla.
- MoodyBot `tools/cloudres_patch.py` (dev only, game 1.5 Steam, refuses any other DLL) maps 3 to ratio 0 and binds the full-res `$ZTarget` as the depth input; vanilla binds `$ZTargetScaledMinMax` 1/2 or 1/4 for `RenderCloud_Monolithic`, `ReprojectClouds` and the depth copy.
- `$ZTarget` has one channel: the min depth (`.y`) reads 0. MoodyClouds' `McMinMaxDepth` uses max as min then (all depth reads: monolithic kernel, reprojection current/previous, blend). No change at 1/2 or 1/4 (min depth there is > 0).
- Cost at 2560×1440 (DLSS, fair weather, MoodyClouds 1.0.0 before this fix): **+1.36 ms** over 1/2 (10.51 → 11.86 ms, MoodyBench `mb_ab r_VolumetricClouds 1 3 6 5`, two runs). Cloudy evening, lots of sky, one frame: 84 → 70 fps.
- Look: clearly sharper edges and frills, no halos at tree silhouettes or at the tree line (fair weather and cloudy evening, before the min-depth fix).
- With the min-depth fix (2026-12-03, MoodyBot `experiments/cloud_res.py check`): `foggy_storm` (rain), `foggy_storm_no_rain` (deck), night 23:30 with moon, dawn 05:30, each standing and while the camera turns (0.6°/frame): no ghosts, halos or smearing; edges sharper at night and dawn too.
- Cost in `foggy_storm`: **+1.04 / +1.15 ms** (9.63 → 10.7 ms, `mb_ab`, two runs), a bit less than fair weather. Single frames overstate it (100 → 79 fps there).
- Comparison: `r_VolumetricCloudsRaymarchStepNum` 256 = +1.84 ms (hardly visible), DLSS mode 5 = +3.22 ms (whole image). `r_VolumetricCloudsPipeline 1` renders black with this pak (the multi-shader path is not built).

## 8. Tuning across all weather profiles (2026-12-03, overnight, MoodyBot profile matrix + Fable reviews)
Method: MoodyBot `tools/profile_matrix.py` (18 profiles × 06/09/13/17/20 h × sky / horizon / shaded hut, same spot, HUD off, SDR), dev paks via `build_dev.py --set`, one Fable review per round. Weather profiles were MoodyWeather TOD v4 → v6 at the same time (separate review rows).

- Baseline problems (v4 matrix, release 1.0.0 values):
  1. Bright white "sticker" patches on dark decks (`cloudy_no_rain_C`, `cloudy_frequent_showers`, `foggy_storm_no_rain`, worst at 06 h): small gaps in a closed deck that show sunlit cloud.
  2. Fair cumulus as uniform "popcorn", crumbling into small bits at 17 h.
  3. Midday tops flat white with little form shading.
  4. High layer too opaque and streaky; `cloudless_sunny` not cloudless.
  5. Closed decks with hard cut-out edges.
- Round 1 (`MC_POWDER` 1.3, `MC_MULTI_SCATTER` 0.85, `MC_DETAIL_EROSION` 0.42, `MC_CURL` 0.45, `MC_SHAPE_TILE` 6200, `MC_SHAPE_EROSION` 0.6, `MC_AMBIENT` 0.5, `MC_CIRRUS_OPACITY` 0.6, `MC_CIRRUS_COVER` 0.38, `MC_ALTO_OPACITY` 1.2): bigger cumulus with grey bases (clearest win in `semicloudy_clear_B`), subtler high layer, silver lining kept. Stickers **not** reduced (powder does not reach them). Detail erosion / curl too far: flat frayed "paper" patches at 17 h.
- Round 2: new `MC_DECK_FILL` (coverage added on closed decks, ramped in by global cloudiness), detail erosion 0.39, curl 0.40, shape tile 6900; plus less cloud sun light in the sticker profiles (MoodyWeather TOD v5). Stickers mostly gone, but decks at 0.6-0.75 cloudiness turned into flat slabs (`cloudy_no_rain_C` lost its broken-deck identity).
- Round 3: deck fill ramp 0.7 → 0.9 (only heavy decks), fill 0.1. Review pending in the v6 matrix (MoodyBot `notes/matrix/compare_v5_vs_v6`).
- Open: fair cumulus along the horizon is still a popcorn row (far clouds, detail faded); flat closed decks need low-frequency folds (10-15 % brightness swing) rather than gaps.
- **Rib / comb artifact** (open): in a 48 h director time-lapse (time ratio 60, director cloud map boost 300) a cloud band showed regular vertical ribs at 16-17 h during `semicloudy_clear_B` → `cloudy_no_rain_B` (MoodyBot `notes/diary/long_v5/020A.jpg`, `021A.jpg`). Not reproduced in the same transition at ratio 1 / 15 / 60 with map speed 56 or 300, nor in a static sky at ratio 15 / 60 / 240. Candidates: the director's hourly re-apply while a cloud rebuild is pending, the high layer (alto cells) at the fade-in cloudiness, reprojection under fast motion.
