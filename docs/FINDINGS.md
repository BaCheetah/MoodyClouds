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

## 7. Full-resolution clouds (private dev experiment, 2026-12-02)
- The game renders the volumetric clouds at 1/2 (`r_VolumetricClouds` 1) or 1/4 (2, and also 3 and 4) of the screen; it offers nothing
  sharper. A private experiment showed MoodyClouds at full resolution; only its results are listed here, it is not part of any release.
- MoodyClouds' `McMinMaxDepth` copes with a depth input without a min channel (min reads 0: max is used as min). No change at 1/2
  or 1/4 (min depth there is > 0).
- Cost at 2560×1440 (DLSS, fair weather, MoodyClouds 1.0.0 before this fix): **+1.36 ms** over 1/2 (10.51 → 11.86 ms, MoodyBench `mb_ab`, two runs). Cloudy evening, lots of sky, one frame: 84 → 70 fps.
- Look: clearly sharper edges and frills, no halos at tree silhouettes or at the tree line (fair weather and cloudy evening, before the min-depth fix).
- With the min-depth fix (2026-12-03): `foggy_storm` (rain), `foggy_storm_no_rain` (deck), night 23:30 with moon, dawn 05:30, each standing and while the camera turns (0.6°/frame): no ghosts, halos or smearing; edges sharper at night and dawn too.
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
- **Rib / comb artifact** (open): in a 48 h director time-lapse (time ratio 60, director cloud map boost 300) a cloud band showed regular vertical ribs at 16-17 h during `semicloudy_clear_B` → `cloudy_no_rain_B` (MoodyBot `notes/diary/long_v5/020A.jpg`, `021A.jpg`). Not reproduced in the same transition at ratio 1 / 15 / 60 with map speed 56 or 300, nor in a static sky at ratio 15 / 60 / 240. Candidates: the director's hourly re-apply while a cloud rebuild is pending, the high layer (alto cells) at the fade-in cloudiness, reprojection under fast motion. → Solved: the engine's local cloud map, §9.

## 9. Cloud "walls" with vertical ribs come from the local cloud map (2026-12-04, confirmed in game)
Seen in MoodyBot showcase still `reports/night4/shots/highlights/05_t_castle_sunset_2.jpg` (`semicloudy_clear`, 20.2 h, time ratio 150, director on), in all three preview stills of that shot, and as the "rib / comb" band of §8 (`long_v5/020A.jpg`). The user has also seen it weaker in normal play, and once saw such a wall not move with the wind.
- Look: a cloud band near the horizon that looks like a cut-open wall. Its face is covered in vertical ribs, its top edge is stepped ("Minecraft"), and it grows stronger to one side while the rest of the same cloud field looks normal. While the camera pans, each panel of the wall is lit on its own, and the lit panel steps one to the right, frame after frame, like a chase light (user, live).
- Measured on the 2560×1440 still (rows 575–635, x 1500–2500, high-passed): the ribs are vertical to within the band, row-to-row correlation 0.95–1.00 over 60 rows. Their period is irregular, 30–60 px. It is not a fixed screen grid (no single period), so neither the cloud buffer resolution nor a checkerboard pattern explains it.

### In game (MoodyBot, Trosky save, free camera at `t_castle_glade`, `semicloudy_clear` set + `RebuildClouds`, 20.2 h, world time paused by the camera, `r_VolumetricClouds 1`, steps 96, shadow resolution 64)
- Time ratio 15: no wall over 2 minutes (shots every 20 s), also with `r_VolumetricCloudsTemporalReprojection 0`.
- Time ratio 150: a ribbed band forms near the horizon within ~5 s. The clouds also travel much faster then, although world time stays paused. The same happened in the replayed showcase shot (`showcase.py run --preview t_castle_sunset`), where the user saw it live.
- `r_VolumetricCloudsTemporalReprojection 0` at ratio 150: the ribs get **sharper**, hanging down as crisp curtains. So they are in each ray-marched frame; the reprojection only smears them. They are not ghosting.
- `r_VolumetricCloudsShadowResolution` 64 / 128 / 32 at ratio 150: the rib width stays the same, so the coarse shadow volume is not the cause.
- **`wh_r_VolumetricCloudsMapOverride 1` at ratio 150 removes the band within 2 s**: in its place an ordinary cumulus field. Back to 0, the band is there again within 4 s. → The wall comes from the local cloud map `VolCloudParamTex`.
- All cvars were set back afterwards (64, 1, 0, ratio 15); saveguard: no save changed.

### How the local cloud map makes a wall (shader code + `WHGame.dll`)
- `McCloudDensity` (and vanilla) read the **local cloud parameters** (`VolCloudParamTex`, t17: local cloudiness, edge, turbulence, base ratio) at `posWS.xy * controlTexMulAdd.xy + controlTexMulAdd.zw`. That is world space, **without** the cloud wind offset (`baseOffset`), unlike the coverage and noise, which use `pc = posWS + baseOffset`.
- The map is written by `ComputeCloudMapCS` (`Clouds.cfx`): a toroidal ring buffer. Each frame, every texel whose wrapped distance from the map centre is > 0.9 (normalised, so outside a circle near the rim) gets the values in `paramsToWrite`. As the map scrolls, texels cross that circle and keep what was written last. The write test is per texel, so every edge between two written values is a staircase of texel steps.
- In `WHGame.dll` the map speed is `wh_e_CloudMapSpeed` (vanilla 56), help text "Wind speed used in cloud map simulation, in m/s". The cloud wind is a separate setting, "Volumetric clouds: Wind speed". So the map content moves at its own speed and not with the clouds. This explains the wall that ignored the wind (MoodyWeather findings §19: the map speed does not change how fast the clouds travel).
- `wh_r_VolumetricCloudsMapOverride` (default 0), help text "Behavior of the local cloud map": 0 = standard, a new cloud config is blended in gradually; 1 = the whole map is overwritten with the current cloud config; 2 = overwritten for a single frame only.
- In standard mode the map is **not uniform even while the weather and the hour are fixed**: in the test above, world time was paused and the profile held, and the band still formed. So the values written at the rim change from frame to frame (the engine's "cloud map simulation"). The exact rule is unknown. Likely picture: each written strip of the map has its own local values. At a high time ratio the map scrolls many times further per frame, so the strips get wide. Where the strips run along the view direction, each strip edge is a vertical cut through the cloud field, which shows as a rib. The strips scroll sideways with the map, which shows as the chase light.
- On such a cut face the density shows the 2D coverage (`VolCloudMaskTex`, xy only), stretched over the height by the vertical profile. The 3D billows (`MC_SHAPE_TILE` 5200 m) vary little over the layer height, and at > 25 km the detail noise is off (`MC_DETAIL_FAR1`). This is why the face looks like a flat, ribbed curtain.
- MoodyClouds probably makes such a cut harder than vanilla: `MC_COVERAGE_GAIN` 1.5 saturates the envelope, and the vanilla turbulence that frays the envelope runs at `MC_VANILLA_TURB` 0.5 with 2 instead of 3 octaves. Not measured (needs a restart with the pak off).
- Open: a debug view of `VolCloudParamTex` with the camera position, and `controlTexMulAdd` (map size, texel size, scroll direction) next to the wind offset, to see the strips and their direction directly.

### Fixes (2026-12-04)
- Which value is which: dev view row 12 (new: the map at the camera) read (0.117, 0.300, 0.600, 0.150) with `wh_r_VolumetricCloudsMapOverride 1`. That is exactly global cloudiness (row 0) and `cloudShapeParams` y / x / z (row 5: softness 0.300, noise intensity 0.600, base/height ratio 0.150). So the map holds (cloudiness, edge = softness, turbulence = noise intensity, base ratio) of the current weather. In standard mode only the cloudiness differed at the camera (0.126 against 0.117); edge, turbulence and base were the same.
- **Shader (MoodyClouds)**: `McCloudDensity` builds the local values from the current weather (`param.cloudiness`, `cloudShapeParams.y/x/z`). `MC_MAP_LOCAL` (default 0) mixes the map back in, and at 0 the map is not even sampled. This matches override 1 for our density, at no cost, for every player (with or without the director). The vanilla density (split view, left half) still reads the map. `MakeHole` / `CoverHole` (EnvironmentModule) take an entity (cloud blockers), so quest holes do not depend on the map.
  - In game with this build (map override 0, ratio 150, world time paused, same spot): no wall in 3 runs of 15 s each, while the old build had shown one within 5 s in 3 of 3 runs. The clouds also stopped "racing" at ratio 150: what looked like fast wind before was the map reshaping the field. With world time paused, the clouds themselves barely move.
  - Split view (MoodyClouds against vanilla density, which still reads the map), ratio 150: no wall on either half. Vanilla's clouds in this weather are thin, soft blobs without hard edges, so the walls seem to need MoodyClouds' harder coverage to show (one test, not measured).
- **Showcase (MoodyBot)**: shots with ratio ≥ 30 run with `wh_r_VolumetricCloudsMapOverride 1` (set after the director / rain setup, restored in cleanup); checked in a `t_castle_sunset` preview run.
- **Director (MoodyWeather)**: `MAP_UNIFORM` holds override 1 while the director runs its own weather and gives it back on back-off, quest scenes and `mw_off`. While the map is held, the map speed boost (`CLOUD_MAP`) is skipped. Not yet seen running in game: in all of today's runs world time was paused after the load, so the director stayed hands off. (Seen since: MoodyWeather findings §24, release smoke test, `cloud map uniform (was 0)` at the first tick.)
- Debug table: 14 rows now (row 12 = local map at the camera, row 13 = map size and offset); the glyph size follows the row count.

### Side observation (same session): halo around silhouettes
- With `r_VolumetricClouds 1` (half-res cloud image), the user saw the castle silhouette against the sky wrapped in a soft, doubled halo, and the landscape looked blurred. Not investigated. §7 measured no halos at full res (`r_VolumetricClouds 3`).

## 10. Layer curvature as a depth cue (`MC_CURVE`, 2026-12-04, first A/B)
Idea (user): far clouds read as "deep"; can the camera-to-cloud distance make the sky look deeper? Tried first: a stronger curvature of the cloud layer. `MC_CURVE` divides the layer radius in the monolithic kernel (also the high layer); 1 = vanilla. Ground shadows and the other kernels keep the engine radius.

- Engine values (debug row 14, new; rows 0 / 6): planet radius 6360 km (`cloudTilingParams.w`); max view distance 190 km, max march length 20 km. Cloud base 3.98 km at 14 h `semicloudy_clear`, so the base meets the horizon (camera 141 m) at 221 km in vanilla, at 111 km with `MC_CURVE 4`.
- Setup: Trosky save, free camera at `t_castle_glade` (2688, 1792, 141 m), yaw −35° / 145°, pitch 4° and 30°; `cloudy_no_rain` 16 h (it rained anyway: the save's rain) and `semicloudy_clear` 19.3 h, each set + `RebuildClouds` after a fresh start. The cloud field is identical between restarts at the same time, so the pairs line up cloud for cloud. Shots through OBS (HDR on, see below).
- `MC_CURVE 4` (radius 1590 km): the far band sits a few pixels lower, hard to see. Visible clouds mostly lie within ~50 km, where 4× curvature drops the layer by only ~0.6 km.
- `MC_CURVE 40` (radius 160 km, base meets the horizon at ~35 km): clearly visible. Clouds near the horizon get smaller and sink onto the horizon line as a bank; the flat ochre band at the end of the terrain is mostly covered by clouds; overcast decks reach down to the horizon. Overhead clouds barely change (a cloud 10 km away drops ~0.3 km). Reads as more depth in the sunset and evening shots. Not checked yet: low sun, storms, night, the whole map's edges, motion. Between overhead and the far bank, ground shadows are off by up to ~80 m at 5 km (shadows stay on the flat layer), which is too small to see.
- User, in game with HDR on (dev pak `MC_CURVE 40`): "looks really good".

### Series 1 / 15 / 25 / 40 / 60 / 100 (same session, one restart per value, 12 shots each)
- Shots: the five above plus a 20 h ring (`semicloudy_clear_B`, four yaws 90° apart, sunset with the castle in one), a storm (`foggy_storm_no_rain` 15 h, horizon and 25° up) and night (`semicloudy_clear` 23 h). Reviewed by me and blind by a Fable subagent (letters in random order, no values). The blind review ordered all six by bend correctly from the images alone.
- Blind ranking: 40 > 25 > 60 > 15 > 1 > 100. Mine agrees: 40 best, 25 safe but a weaker gain.
- 1 (vanilla): at night the far clouds stack into many tiers of tiny clouds that end in a hard line on the horizon (the "deep" look the user noticed). The ochre world-edge band shows with a hard top edge.
- 15 / 25: the tiers thin out, but the ochre band and the storm streaks (below) stay visible.
- 40: one clean row of far clouds resting on the horizon, the ochre band mostly covered. Best or equal best in every scene but one (s2: 25 = 40).
- 60: far clouds are cut by the horizon line at night (half sunk, flat bases), the far band is mostly gone at 20 h, and at sunset a cloud near the sun sinks into the treeline.
- 100: no horizon clouds at all in fair weather; the sky reads emptier and flatter, not deeper. Cirrus is dragged down too.
- Storm, horizon: with 1 / 15 / 25, bright vertical streaks hang below the storm deck at the horizon like a comb (probably our virga seen from far away; cause not checked). They are weak at 40, faint at 60 and gone at 100.
- Looking up (25–30°): practically identical in all six. No variant showed banding or clouds drawn in front of hills; the failure mode is far clouds clipped or vanishing at the horizon line.
- Open: in one 20 h direction the blind review saw a softer distant treeline in the bent variants than in vanilla; may be a capture effect, not checked.
- Decision: `MC_CURVE 40` is the new default in `work/` (dev pak installed with it).

### HDR output and screenshots (same session)
- With HDR output on (`r_HDROutput 1`, `r_HDRPipeline 1`), `r_GetScreenShot` showed the whole sky as pure white at 14 h and still at 19.3 h. No cloud could be seen.
- The MoodyLab OBS source shot (`tools/obs_ws.py shot -w 1280`) shows the sky and clouds but looks flat (lifted blacks, low contrast). Cause (found later the same day): OBS runs in Rec.2100 PQ (P010, SDR white 300 nits, HDR nominal peak 427 nits), and `SaveSourceScreenshot` writes the PQ code values into the 8-bit PNG unchanged. Decoded as PQ (`hdr_view.py --pq`, now `obs_ws.py shot --pq`) the shots have normal contrast. Highlights top out at code 175 = ~550 nits in these shots. The series in §10 were judged on the flat images; the order of the variants does not depend on that.
- `wh_r_VolumetricCloudsMapOverride` read 2 ("once") right after one load this session and 0 later in the same run; who sets 2 was not checked.

## 11. Storm "comb" on the horizon: virga lowered the whole layer (2026-12-04, confirmed in game, fixed)
Seen in the §10 series: under `foggy_storm_no_rain` (15 h), bright vertical streaks hang between the storm deck and the horizon like a comb, strongest with `MC_CURVE` 1–25. Setup: Trosky save, `t_castle_glade` camera, four yaws at pitch 3°, OBS shots decoded as PQ, one restart per build, everything at `MC_CURVE 1` unless noted.

- `MC_VIRGA 0` (clean run after a fresh load): no streaks; the band under the deck shows the bright horizon and the ochre world edge. With `MC_VIRGA 1`: streaks, and the whole image is darker (median 32 vs 42 nits, p99 229 vs 451 nits in the same view).
- A first `MC_VIRGA 0` run was not comparable (a leftover script drove the game at the same time): different brightness everywhere. Rerun after a clean load.
- Not the cause, each tried in game: a light factor on the virga samples (0.25: unchanged, a few hundred pixels differ), fading the virga density out between 15 and 30 km (unchanged), keeping the vanilla layer when the lowered layer is entered beyond 30 km (unchanged).
- Debug table under this storm: cloud base 0.50 km, thickness 4.0 km, cloudiness 0.75, camera 141 m. The base meets the horizon at 67.6 km.
- Cause: virga lowered the bottom of the whole layer by `MC_VIRGA_DEPTH` (1.2 km) for the view march. With a 0.5 km base the camera sits inside the lowered layer, so every ray started at the camera, spent its 96 steps in the empty space below the base, and the 20 km march cap ended the run long before the real base (~68 km out at the horizon). Rays at the horizon stopped inside the distant cloud bottom: per screen column a different cut through the cloud field, seen through bright horizon haze → the comb. The fog step colours that distant stuff with the haze colour, so lighting changes did not show.
- Fix: the march keeps the vanilla layer. In storms a virga stretch is put in front of it, from `MC_VIRGA_NEAR0` (2.5 km) to at most 30 km (`MC_VIRGA_FAR1`) or the vanilla start, and the empty gap up to the vanilla start is skipped (the march runs in a distance without the gap; haze and fog distance use the real step). The virga density also fades out between 15 and 30 km (`MC_VIRGA_FAR0/1`).
- Result (`MC_CURVE 1` and the default 40): image brightness back to the virga-off level (median 43.5 nits); the comb is gone; under the deck there is a soft veil with faint shafts, which also covers the ochre world edge. Not checked: a storm with a high base, near storm cells (2.5–15 km), cost.

## 12. The flat ochre band at the world edge is vanilla (2026-12-04, in game, OBS source screenshots via MoodyLab `tools/obs_ws.py shot --pq`)
Setup: Kuttenberg, a free camera on the slope above the road, looking at Kutna Hora (the terrain ends behind the city), 19.4 h `semicloudy_clear`, HDR on, OBS source screenshots decoded as PQ. Shots with the MoodyClouds dev pak (`MC_CURVE 40`), then with the Moody paks off in `pak.cfg` (restart; pak hashes unchanged).
- Behind Kutna Hora the terrain ends. Below the horizon line there is no geometry, only the haze / background colour (ochre at this hour). Above the horizon of its planet sphere the volumetric cloud pass draws the sky and the clouds and stops there: a straight, hard edge between the ochre plane and the blue sky.
- `r_VolumetricClouds 0`: no edge; haze and sky blend into one warm gradient (p99 139 nits instead of 443).
- Vanilla `Clouds.cfx`: the same band and the same hard edge. Not caused by MoodyClouds.
- `MC_CURVE 40`: the edge sits about 18 px lower (1280 px wide view), the band is thinner; low far clouds cover parts of it (§10).
- The engine switches that could hide the plane (`e_Fog`, `e_Terrain`, `e_SkyBox`, `e_WaterOcean`, `e_MaxViewDistance`) are locked in the release build.
- Idea (not tried): in the cloud kernel, do not cut at the planet horizon; for view rays a little below it, fade the sky / haze result out over ~0.5–1° (or extend the horizon haze downwards) so the plane takes the sky colour at the line. Check the cost, and that terrain silhouettes in front stay sharp (depth test).

## 13. Marbled cirrus: the domain warp folds the fibres (2026-12-04, offline repro on our `noise3d.dds`)
Seen first by Gemini 4 Carbon in a blind review of the `MC_CURVE` series (MoodyBot findings §22): in the sunset scene (`notes/curve/series_s2.png`) the thin high cloud around the sun shows concentric, marbled "wood-grain" swirls, the same at every curvature. Checked by eye: visible in all six tiles. The earlier "contour line" banding (§5f) was the same thing, only partly fixed then.
- Source: the cirrus term of `McHighLayer` (not vanilla). Repro: the cirrus formula in numpy on level 0 of our noise volume, top-down in layer uv (2 × 2 uv = 80 × 80 km), mask = 1.
- **Cause: the warp, not the Worley rings.** Without warp the fibres are clean, short diagonal streaks; with the warp they fold into marble rings. The warp offset is added before the fibre lookup multiplies y by `MC_CIRRUS_STRETCH` (4), and the warp lookup (`q * 0.5`, R/G channels with the Worley cones of `w4`) changes faster than one fibre spacing. Measured as the share of the image where the warped fibre coordinates fold (Jacobian < 0):

| Warp lookup | `MC_CIRRUS_WARP` | Folds |
|---|---|---|
| `q * 0.5`, mip 0 (shipped) | 0.5 | **25.0 %** |
| `q * 0.5`, mip 0 | 0.35 (before §5f) | 12.4 % |
| `q * 0.5`, mip 0 | 0.2 | 0.6 % |
| `q * 0.5`, mip 2 | 0.5 | 15.5 % |
| `q * 0.25`, mip 0 | 0.5 | 3.9 % |
| `q * 0.25`, mip ≥ 2 | 0.5 | **0.0 %** |
| `q * 0.25`, mip ≥ 2 | 0.3 | 0.0 % |
| none | 0 | 0.0 % |

- Look of the fold-free variants: `q * 0.25`, mip ≥ 2, warp 0.5 gives long, wind-swept fibres with large, smooth bends (the cirrus look we want); warp 0.3 bends less. Warp 0.2 at the old frequency is also fold-free but keeps short wavy fibres.
- Fix (same cost, no extra sample): warp lookup at `q * MC_CIRRUS_WARP_FREQ` (new define, 0.25) with LOD `max(MC_CIRRUS_WARP_MIP, McHighLod(...))` (new define, 2), `MC_CIRRUS_WARP` 0.5 kept. In `work/Clouds.cfx`; `FREQ 0.5` + `MIP 0` = the old look.

### In-game A/B (same evening, MoodyBot `experiments/cirrus_ab.py`, two dev builds, a fresh load of the Trosky pool save each)
- Setup: `t_castle_glade` cam, `semicloudy_clear_B`, 14 h (pitch 30° / 55°) and 20 h (pitch 6° / 20°), yaws 0 / 90 / 180 / 270, plus one 8 s pan clip per set; OBS source shots (raw PNG, see MoodyBot findings §21 for the `--pq` decode). A = `FREQ 0.5, MIP 0`, B = `FREQ 0.25, MIP 2`. Both builds compiled cleanly. The cumulus field, light and nits statistics line up between the passes (e.g. median 673 / 674 nits), so only the cirrus differs.
- **Sunset towards the sun (yaw 90°): A shows the marble swirls clearly, B shows long, straight fibres fanning across the sky, no rings.** Yaw 0° pitch 20°: A has curved "painted" ribbons in the corner, B soft broken patches. Yaw 180°: no visible difference.
- Noon: the cirrus is too faint under `semicloudy_clear_B` to tell A and B apart at sheet size; both show the same faint parallel hatching (not caused by the warp).
- Blind review (rows shuffled X/Y, key apart): Fable chose B in all 3 sunset rows with a visible difference (2× high, 1× medium) and named the marble swirls only in A tiles; noon 4× "no visible difference". Mine agrees. Gemini 4 Carbon (sunset sheet, 75 s): B in **all 4** rows (2× high, 2× medium; row 4 = yaw 180°, where Fable and I saw no difference: "finer, feathery wisps" vs. "smooth, blobby"), marble swirls / concentric loops named only in A tiles. Its only remark on B: mild, slightly "painted" parallel diagonal streaks in places. Noon sheet (178 s, after the verdict): "Y" in all 4 rows = B in rows 1–3, A in row 4 (1× high, 2× medium, 1× low), and it named faint "marble-like wiggles" in two B tiles and one A tile. Where Fable and I see no difference, Carbon still picks a side every time, here always the right-hand tile: read its calls on faint differences as noise (possible position bias), not as a vote.
- Not checked: shimmer in motion (pan clips recorded: noon towards yaw 0–40°, sunset yaw 270–310° away from the sun, so the sunset pan shows little cirrus); a clearer noon profile with more cirrus.
- Shots: MoodyBot `notes/cirrus_ab/A|B/`, blind sheets `notes/review/cirrus_ab_blind/`.

## 14. Release check of 1.0.0 (2026-12-04, release build from the patch vs the installed dev pak)
- The dev pak in the game (built 17:58 for the cirrus A/B) used 10 tuning values from the loose `MoodyCloudsTuning.cfi` that were never adopted into `Clouds.patch.json`: `MC_POWDER` 1.3 (release 1.0), `MC_MULTI_SCATTER` 0.85 (1.0), `MC_DETAIL_EROSION` 0.39 (0.35), `MC_CURL` 0.40 (0.35), `MC_SHAPE_TILE` 6900 (5200), `MC_SHAPE_EROSION` 0.6 (0.7), `MC_AMBIENT` 0.5 (0.6), `MC_CIRRUS_OPACITY` 0.6 (0.8), `MC_CIRRUS_COVER` 0.38 (0.45), `MC_ALTO_OPACITY` 1.2 (1.5). These are tuning rounds 1-2 of §8; only `MC_DECK_FILL` went into the patch. So the in-game looks of §9-§13 (walls, curve, comb, cirrus) were judged with these values, the release has the older ones. Code outside the tuning block is the same (apart from one reworded comment).
- `build_dev.py` keeps tuned values in the loose cfi across builds (`merge_tuning`), so a dev look can drift from the release without anyone adopting it. Check with a define diff (release pak cfx vs dev pak cfi) before every release.
- Release pak 1.0.0: `Clouds.cfx` 146 912 B, `clouds.cfxb` 111 331 B, `noise3d.dds` identical to the dev pak. Smoke test in game (day 54, kutnohorsko): pak opened, no shader error in `kcd.log`.
- **Decision (user, same evening): the dev values go into the release.** Adopted into `Clouds.patch.json` (only the 10 numerically different values; `work/Clouds.cfx` matches the patch), rebuilt and installed: release `Clouds.cfx` defines = dev cfi, `clouds.cfxb` 111 352 B. `clear_user_cache` removed 9 `clouds@*` binaries the game had compiled into the user cache during the smoke test with the first release build.
- The cost in §6b is from the 2026-12-02 build; the curved layer, the virga gap skip and the deck fill came later and are not benched yet (PLAN, next steps 6).

## 15. Cost of the 1.0.0 release build (2026-12-04, MoodyBot `experiments/clouds_cost.py`)
- Setup: `t_castle_glade` free cam (Trosky), 13 h, yaw 0, views "mixed" (pitch 15, tree line + sky) and "sky" (pitch 40), `cloudy_no_rain` with rain pinned 0 and `foggy_storm` with rain pinned 1 (override, director off), time ratio 1, HUD off, `r_VolumetricClouds 1`, 2560×1440. Per view two `mb_ab r_VolumetricClouds 0 1 8 6` runs (cost = clouds on minus off, paired medians). Pass 1 MoodyClouds release pak (dev values adopted), pass 2 vanilla clouds (`moody pak disable clouds`, user cache cleared), same save and sequence. Raw: MoodyBot `notes/clouds_cost/`.
- First try aborted: the save's leftover rain grew to 0.75 under `cloudy_no_rain` (MoodyBench logs rain per phase); rain is pinned since. MoodyBench result lines are wrapped at 80 characters: parsers must join the continuation lines.

| Weather, view | Vanilla | MoodyClouds | Extra |
|---|---|---|---|
| `cloudy_no_rain`, mixed | +0.47 / +0.53 ms | +1.13 / +0.85 ms | **+0.5 ms** |
| `cloudy_no_rain`, sky | +0.86 / +0.83 ms | +0.95 / +0.98 ms | **+0.1 ms** |
| `foggy_storm`, mixed | +0.61 / +0.52 ms | +0.65 / +0.67 ms | **+0.1 ms** |
| `foggy_storm`, sky | +0.75 / +0.74 ms | +0.71 / +0.73 ms | **±0 ms** |

- Frame times without clouds: 8.9 ms (mixed) / 7.0 ms (sky) in `cloudy_no_rain`, 9.7 / 7.8 ms in the storm.
- Far below §6b (+3.1 ms on a cloudy day). The vanilla cost at this spot is also lower than in §6b (+0.5–0.85 against +1.46 ms), so spot and view explain part of it. The OBS shots explain the rest: at this spot MoodyClouds draws `cloudy_no_rain` and `foggy_storm` as a nearly structureless grey deck (a dense deck ends the march early), while vanilla shows structured clouds; the MoodyClouds cloudy sky also shows a dark round spot. Sheet: `notes/clouds_cost/compare_vanilla_vs_moodyclouds.jpg`.
- Control (same evening): a dev pak with the old 1.0.0 values of the ten tuning values adopted in §14 (`build_dev.py --set`), same script with `--runs 0` (OBS shots only). Same flat deck and the same dark spot: the adopted values do not cause them; they come from the shader itself (all four shots nearly identical to the release values). Sheet: `notes/clouds_cost/compare3_vanilla_old_new.jpg` (columns vanilla / old values / release).
- (Solved in §16.) Open was: why `cloudy_no_rain` (cloudiness 0.6) and `foggy_storm` read as a structureless deck here while vanilla shows cloud shapes, and what the dark round spot in the cloudy sky is (screen x the same in both views, so maybe tied to the view). Next: debug view at the spot, compare with the 13 h shots of the §8 matrix.
- README, zip README and Nexus text now quote these numbers (cost up to ~+0.5 ms cloudy, ~+0.1 ms storm; the +3 ms of §6b as the broken-sky upper end).

## 16. Flat grey deck: the coverage boost saturated the envelope (2026-12-04, fixed)
- Cause (§15): `MC_COVERAGE_GAIN` 1.5 and `MC_COVERAGE_BIAS` 0.12 (§5b, made for fair-weather clouds) push the envelope `m` to 1 almost everywhere once the global cloudiness reaches ~0.6. With `m` = 1 the billow erosion cannot cut gaps any more (`shape` never drops below 1 - `MC_SHAPE_EROSION` = 0.4), so the layer is a uniform dense deck. `cloudy_no_rain` at 13 h runs at 0.66 here (MoodyWeather TOD patch ×1.1, dev mod), `foggy_storm` at 0.76. Since §9 the local values come from the current weather everywhere (`MC_MAP_LOCAL` 0), so nothing varies them across the sky.
- Test (variant script `notes/clouds_cost/variant.sh`: dev pak with `--set`, launch, OBS shots, quit; loose cfi reset to the release values first): `MC_COVERAGE_GAIN` 1.0 + `MC_COVERAGE_BIAS` 0.0 → cloud shapes and gaps back in both weathers, the dark spot gone.
- The dark round spot was only visible through the uniform deck; with structure it does not show. (Likely a cloud blocker cavity or the daytime moon behind a thin uniform deck; not pinned down.)
- Fix: new `MC_COVERAGE_FADE0` 0.45 / `MC_COVERAGE_FADE1` 0.75: bias and gain fade out with the global cloudiness (`boost = 1 - smoothstep(FADE0, FADE1, cloudiness)`; bias × boost, gain lerp(1, GAIN, boost)). Fair weather (≤ 0.45: `cloudless_sunny*`, `semicloudy_clear*`) computes exactly as before; `cloudy_no_rain` 0.6-0.66 keeps 20-50 % of the boost, storms (≥ 0.75) none (`MC_DECK_FILL` still adds coverage from 0.7). OBS shots: structured clouds in `cloudy_no_rain` and `foggy_storm`, storm heads a bit brighter than vanilla's. Sheet: `notes/clouds_cost/compare_fix_vanilla_release_fade.jpg` (vanilla / before / fix).
- The cost table of §15 was measured before this fix and stays published (decision of the user, no time for a new bench). Grey skies with gaps likely cost somewhat more than the flat deck (the march ends later), still not measured.
- Not checked yet: dawn / dusk and night under grey skies, `summer_overcast` (0.67), `cloudy_frequent_showers` (0.63 / 0.7), motion.

## 17. The horizon band at low sun across both maps; a soft horizon in the cloud kernel does not fix it (2026-12-05 night, MoodyBot artifact sweep + `experiments/p2_horizon_ab.py`, release 1.0.0 pak, OBS SDR tone map)
- Sweep at 19.4 h (dry, `semicloudy_clear`, 22 camera spots on both maps, ring of 16 views each, two independent reviewers): the flat ochre band of §12 shows at **9 of 21** valid spots, not only behind Kutna Hora. Blockers (a viewer sees it at a glance): `k_skyline` (the finale view), `t_castle_glade` (5 of 8 directions). Visible: `k_valley`, `k_treeline`, `k_windmill`, `t_troskovice`. Minor: `k_suchdol`, `k_meadow_sky`. At 5 h under fog the same edge shows as a dark-red strip (`k_valley`, `t_troskovice`). At the tour's own hours (sweep pass 1) it showed at 4 spots: `k_skyline` (19.4 h) and `t_castle_glade` (20.2 h) blockers, the dawn strip at `k_valley` and `t_troskovice`; the midday and rain spots were clean.
- An edge detector (MoodyLab `artifacts.horizon`, line fit on per-column edge rows) scores the band 0.37–0.76 where it runs unbroken; where treelines cut it into pieces it stays below 0.25 although both reviewers see it.
- **Soft horizon prototype** (`MC_SOFT_HORIZON` 0.026, monolithic kernel only, never released): sky pixels at far-plane depth with −0.026 < `dir.z` < 0 march the horizontal ray and fade the result in with a smoothstep. Same views, release vs prototype:
  - `k_finale` (Kutna Hora, 19.4 h): band unchanged (scores 0.56 / 0.54 / 0.61 → 0.60 / 0.48 / 0.76), and a new thin smeared line across the whole width just above the band and the far treeline.
  - `t_dawn_fog` (5 h, fog): the dark-red strip stays; the score drops (0.42 → 0.07) only because the same new line replaces the hard edge.
  - `k_valley_dawn`, `t_castle_sunset` (key views of the tour shots): no change (≤ 0.21 both).
  → Rejected. The band is not drawn by the cloud pass: below the horizon there is no geometry, the ochre comes from the haze / background behind the terrain's end (§12), and the cloud kernel only reaches the sky above it. A fix would have to colour that plane (fog / sky pass) or extend the terrain view distance, not fade the cloud result.
- Consequence for the MoodySuite showcase: `k_finale` left the tour; the castle sunset view (`t_castle_glade` at the tour's yaw, scores ≤ 0.09) closes the video instead.

## 18. Midday cumulus sits on the game's HDR peak (2026-12-05, MoodySuite tour cut, OBS PQ recordings, HDR monitor; luma of the 10-bit PQ frames)
- The user saw flat, clipped cloud tops from `k_cumulus` (11 h, 37 s into the cut) on. Not the pipeline: NVDEC and CPU decode of the OBS copy are bit-identical; the OBS copy itself, the dedupe and the night-4 clip (decoded on the CPU) all top out at the same plateau, PQ code 667–671 of 940 ≈ **560–570 nits**: the game's HDR output ceiling (MoodyBot FINDINGS §21: vanilla hard ceiling ~547 nits).
- In `k_cumulus` at 38 s the bright cloud bodies are the plateau (mask of pixels within 3 codes of the max: the sunlit cumulus, nothing else); nits p50 235 / p90 507 / p99 558 / max 569. Share of the frame ≥ code 655 (≈ 470 nits) per second of the cut: `t_zdar_cumulus` 10–12 %, `k_cumulus` 13 %, `k_silver` 7 %, all other shots ≤ 5 %.
- **Moody vs vanilla, same shot** (`t_zdar_cumulus`, 12.5 h, A/B renders): both reach the ceiling (max 672 / 673), but MoodyClouds puts three times the area on it: ≥ 665: 5.2 % vs 1.7 % of the frame, ≥ 655: 12 % vs 5.9 %. Storm shots stay below it (`k_storm_tower` moody p99.9 666, vanilla 609–620).
  → MoodyClouds' sunlit cumulus is brighter than vanilla's and runs into the game's tone-mapping peak, where it flattens. Fix ideas: a soft shoulder on the lit cloud colour near the peak, or less direct-light gain at high sun; check SDR too (there the same clouds may clip at white). Measure with `hdr_view.py` on OBS PQ recordings, A/B against vanilla.

## 19. Night 6: structure in the HDR highlights — light ladder and shoulder (2026-12-06 night, MoodyBot `experiments/cloud_hdr_ab.py`, dev paks from `work/`, OBS PQ recordings, coarse set: `k_cumulus` 11 h ×4 views, `k_silver` 15.5 h ×2, `k_storm_tower` 17 h)
- **Method**: per view an OBS source still (the look) and a 1 s OBS recording (Rec.2100 PQ) whose middle frame is read as nits (BT.2020 → 709 luminance, 1280 wide). `ceil` = share of the frame ≥ 540 nits (the game's HDR ceiling ~560–570, §18), `≥470` = close to it, `struct` = mean log2 spread inside 16×16 px tiles with a mean ≥ 250 nits (a flat plate ≈ 0), `flat` = share of those tiles with a spread < 0.03.
- **The loose `MoodyCloudsTuning.cfi` does not matter for a dev pak**: the same debug pak (`MC_DEBUG_VIEW 5`) once with a loose cfi holding 0, once holding 5, gave the same bands and the same numbers (`k_cumulus_y180` ceil 1.01 / 0.97 %, ≥470 8.38 / 8.35 %). The compiled cfxb in the pak decides.
- **Baselines** (mean of 7 views, ceil / ≥470 / struct): vanilla 0.02 / 2.1 / 0.095, release 1.0.0 4.54 / 14.0 / 0.182. MoodyClouds has twice the structure of vanilla, but toward the sun (`k_cumulus_y180`) 13.3 % of the frame sits on the ceiling and 38 % of the bright tiles are flat (vanilla 0 % / 43 %: vanilla's flatness is soft grey, not clipped).
- **Light ladder** (new tuning values, neutral = release look: `MC_SUN_GAIN` on all sun terms, `MC_SUN_HIGH_DIM` dims the sun light at high sun, `MC_SHADOW_DENSITY` raises the optical depth of the light march): sun gain 0.85 / 0.70 / 0.55 → ceil 3.05 / 1.79 / 0.91 %, ≥470 12.3 / 10.3 / 7.8 %, struct 0.178 / 0.178 / 0.164. Shadow density 1.5 with gain 0.85 / 0.70 → 2.19 / 1.35 % (struct 0.184 / 0.173). High-sun dim 0.4 → 2.03 %. Ambient 0.3 (instead of 0.5) with gain 0.85 → 3.01 % = gain 0.85 alone: the sky ambient does not drive the plateau.
- **Why less light does not give structure**: nits histogram of `k_cumulus_y180`: release 7.1 % of the frame at 500–540 and 13.3 % at 540–560; gain 0.55 9.3 % / 4.1 %; vanilla 0 % above 540. The frame median barely moves (264 → 245 nits). The game's tone curve squeezes everything above ~450 nits into the last ~100 nits, so dimming the clouds only slides the pile-up down; the toward-sun bodies stay on the curve's shoulder even at gain 0.55 (4.1 % ceil there), and the structure metric does not grow.
- **Where the bright bodies sit in the shader** (`MC_DEBUG_VIEW 5`, cloud light in units of the isotropic sun single scattering, one band per octave): first with the colour per alpha (inscatter / alpha) the scale was bimodal (interiors < 0.5, thin edges ≥ 8: useless); with the premultiplied light the clipped sunlit bodies at `k_cumulus` 11 h sit at **1/8–1/2**, nothing above 1/2. (The white rims in the debug image are the real min-depth colour, stored before the debug override.)
- **Shoulder** (`MC_SHOULDER`, `MC_SHOULDER_KNEE`, `MC_SHOULDER_POW`; 0 = off): above the knee the premultiplied cloud light grows only with the power (0.5: 4× the knee becomes 2×), applied to the inscatter and the min-depth colour in `RenderCloudMonolithicCS`. A first version with a Reinhard-style roll-off towards knee + room was replaced before it was measured: it flattens the brightest bodies towards an asymptote, the opposite of the goal. Results: see below.
- **Repeatability**: release 1.0.0 measured twice and the dev pak at release values (`dev0`) give the same numbers: mean ceil 4.54 / 4.49 / 4.52 %, ≥470 13.99 / 13.93 / 13.97 %, struct 0.182 / 0.186 / 0.182; per view within 0.1 % except `k_storm_tower` (lightning, ±0.1). Differences of a few tenths between builds are real. (The first `dbg5` capture, debug view 5 by mistake taken for "dev pak at release values", is not a baseline.)
- **Shoulder, first round** (shoulder on the main clouds only, before the high layer is added): knee 0.125 / pow 0.5
  (`sk12p5`) mean ceil 1.24 %, ≥470 3.90 %, struct 0.153; knee 0.25 / pow 0.35 (`sk25p35`) similar. Away from the
  sun the clipping is gone (cumulus y000 / y090 / y270 and silver y000: ceil 0.00 %, ≥470 0.1-2.4 % instead of
  12-15 %), the SDR look keeps its shapes. But toward the sun nothing changed: `k_cumulus_y180` ceil 5.8-6.0 %
  (release 13.3 %), `k_silver_y180` 2.9 %, and the ceiling map shows the red plates in the top half of the frame,
  the upper clouds near the sun. Cause: the MoodyClouds **high layer** (`McHighLayer`, `MC_HIGH 1`) is added to
  `inscatter` after the shoulder, so its forward-scattered light toward the sun was never compressed. The lower
  struct mean is a metric bias: with the bodies below 250 nits only the flat high-layer plates are left in the
  bright-tile average.
- Fix (2026-12-06 03:2x): the shoulder now runs once on the whole cloud colour after the high layer;
  `cloudColorMinDepth` keeps the main clouds' factor (it is stored before the high layer). Rebuilt and re-measured
  as `sk40p5`, `g85s15sk25`, `hd40s15sk25`, `sk25p5`, `t12p5`, `t25p35` (the old-placement paks are kept in
  MoodyBot `notes/night6/builds/clouds/_old_shoulder/`).
- **Shoulder after the high layer** (coarse set, mean ceil / ≥470 / struct): knee 0.4 pow 0.5 (`sk40p5`)
  0.20 / 9.44 / 0.153; with gain 0.85 and shadow density 1.5, knee 0.25 (`g85s15sk25`) 0.01 / 2.44 / 0.140;
  high-sun dim 0.4 + shadow 1.5 + knee 0.25 (`hd40s15sk25`) 0.00 / 1.72 / 0.133 (release 4.54 / 13.99 / 0.182).
  Toward the sun (`k_cumulus_y180`) ceil 13.3 % (release) → 0.5 / 0.1 / 0.0 %: the clipping is gone everywhere.
  The struct mean falls because it only counts tiles ≥ 250 nits and the bright bodies now sit below that; the
  share of flat bright tiles stays the same (e.g. y180 38 % release, 31–32 % shoulder builds). In the OBS SDR stills
  `sk40p5` still reads as bright white cumulus with shading inside, `g85s15sk25` / `hd40s15sk25` read greyer and
  more overcast (a look judgement for the review, not a metric).
- Shoulder strength ladder (moved shoulder, release light, mean ceil / ≥470 / struct): knee 0.4 pow 0.5
  0.20 / 9.44 / 0.153, knee 0.25 pow 0.5 (`sk25p5`) 0.04 / 4.25 / 0.135, knee 0.25 pow 0.35 (`t25p35`)
  0.00 / 1.07 / 0.124, knee 0.125 pow 0.5 (`t12p5`) 0.00 / 0.45 / 0.142. Every step takes the bright share down
  monotonically; candidates for the full set: `sk40p5`, `s15sk40` (shadow density 1.5 + knee 0.4), `sk25p5`,
  `t12p5`, `g85s15sk25`, against release and vanilla.
- **Full set** (2026-12-06 05:16–06:30, `cloud_full.log`, 21 views: `k_cumulus` ×4, `k_silver` ×4, `k_overcast` ×2,
  `k_storm_tower` ×2, `k_finale` ×2, `k_valley_dawn` ×2, `t_castle_sunset`, `t_zdar_cumulus` ×4; tags `*_F`),
  mean ceil % / ≥470 % / struct / flat %:

  | Build | values | ceil | ≥470 | struct | flat | worst view ceil / ≥470 |
  |---|---|---|---|---|---|---|
  | vanilla | – | 0.02 | 1.54 | 0.122 | 29.6 | 0.2 / 4.5 |
  | release 1.0.0 | – | 2.71 | 9.62 | 0.165 | 14.6 | 13.3 (`k_cumulus_y180`) / 22.8 |
  | `sk40p5` | knee 0.4, pow 0.5 | 0.13 | 5.11 | 0.130 | 19.9 | 1.4 (`k_silver_y090`) / 18.0 |
  | `s15sk40` | + shadow density 1.5 | 0.07 | 4.17 | 0.135 | 19.0 | 0.9 / 16.2 |
  | `sk25p5` | knee 0.25, pow 0.5 | 0.03 | 2.43 | 0.120 | 19.3 | 0.3 / 12.5 |
  | `g85s15sk25` | gain 0.85, shadow 1.5, knee 0.25 | 0.01 | 1.42 | 0.117 | 20.4 | 0.1 / 8.4 |
  | `t12p5` | knee 0.125, pow 0.5 | 0.00 | 0.27 | 0.118 | 22.3 | 0.0 / 2.6 |

  The ranking of the coarse set holds on all 21 views. Toward the sun (`k_cumulus_y180`, `k_silver_y180`,
  `t_zdar_cumulus_y180`) release 13.3 / 9.9 / 6.4 % ceil, every shoulder build ≤ 0.5 / 0.8 / 0.0 %. The views
  without bright clouds (`k_finale`, `k_valley_dawn`, `k_storm_tower_y180`) do not move. One side effect to judge
  by eye: at `t_castle_sunset_y000` (low sun, no clipping in any build) the shoulder lowers the bright-tile struct
  from 0.23 (release) / 0.20 (vanilla) to 0.10 (`sk40p5`) and 0.03–0.05 (knee ≤ 0.25): at low sun `g_McSunRef`
  is small (likely cause, not measured): the knee in sun units sits lower in nits and also catches the lit sunset rims.
  In the SDR stills the six MoodyClouds builds look nearly the same there (blind sheet: shapes, pink rims and
  shading match), so the drop is in the HDR nits, not a visible loss in the tone-mapped look.
- **Blind look review of the full set** (8 views as letter sheets, OBS SDR stills, a reviewer without the key):
  `sk25p5` > `g85s15sk25` > `s15sk40` ≈ `sk40p5` > `t12p5` > release > vanilla. `sk25p5` keeps the sunlit tops
  bright with gradients on the rims in every view and the least flat light area of the bright builds;
  `g85s15sk25` is the same a touch greyer; `s15sk40` / `sk40p5` are livelier but keep 14–17 % of the sky as broad
  bright patches (`sk25p5` 4–9 %); `t12p5` has no bright patch anywhere and the most visible self-shadow, but reads
  grey and overcast (fails "not dull" in cumulus, zdar and sunset); release has the largest flat pale areas (up to
  ~31 % of the sky). Vanilla shows its own, much thinner cloud field (MoodyClouds' coverage is off), not comparable
  on light. No build showed artifacts or banding. Finalists for the review page: `sk25p5`, `g85s15sk25`,
  `s15sk40`, `sk40p5`, `t12p5`.
- **Cost of the shoulder** (2026-12-06 06:31–09:19, MoodyBot `experiments/clouds_cost.py`, MoodyBench
  `mb_ab r_VolumetricClouds 0 1 8 6` at `t_castle_glade` 13 h; cloudy_no_rain and foggy_storm, mixed and 40° sky
  view, 2 runs each; paired cloud cost = on − off, ms):

  | Pass (launch state) | cloudy mixed | cloudy sky | storm mixed | storm sky | base off, cloudy mixed |
  |---|---|---|---|---|---|
  | release (A) | 2.46 / 2.58 | 1.58 / 1.56 | 2.13 / 2.74 | 2.61 / 2.50 | 6.35 / 5.82 |
  | release again (A) | 2.53 / 2.62 | 1.58 / 1.57 | 2.24 / 2.75 | 2.63 / 2.51 | 6.20 / 5.80 |
  | `dev0` = dev pak at release values (B) | 2.41 / 2.36 | 1.62 / 1.65 | 2.18 / 2.80 | 2.61 / 2.49 | 8.46 / 8.08 |
  | `sk25p5` (B) | 2.58 / 2.59 | 1.72 / 1.74 | 2.27 / 2.96 | 2.75 / 2.60 | 8.40 / 8.08 |
  | `sk25p5` again (B) | 2.54 / 2.44 | 1.71 / 1.74 | 2.19 / 2.89 | 2.73 / 2.59 | 8.49 / 8.15 |
  | `s15sk40` (B) | 2.63 / 2.60 | 1.72 / 1.76 | 2.30 / 2.94 | 2.75 / 2.61 | 8.43 / 8.01 |

  - The shoulder costs **≈ +0.1 ms** (sk25p5 vs dev0 in the same state: +0.1 on every view; shadow density 1.5
    adds nothing measurable on top). The cloud pass itself stays at 1.6–2.9 ms.
  - The base frame time (clouds off) comes in two states ~2 ms apart, set at game launch, not by the pak: (A)
    6.2 ms when the game window was not in the foreground at its creation (one screen wake per launch, Steam in
    front), (B) 8.4 ms when it was (two wakes, game in front from the first second; MoodyBot `display.py watch`
    log). 9 of 9 launches tonight follow this, including three rain passes with the release cloud pak (two B, one A).
    Paired costs only compare within the same state; the cloud cost barely moves between states (release A vs
    dev0 B within ±0.15 ms).
- **Adopted (2026-12-06, after the review)**: `sk25p5` = `MC_SHOULDER` 1.0, `MC_SHOULDER_KNEE` 0.25,
  `MC_SHOULDER_POW` 0.5 are the new release values in `Clouds.patch.json` (`## Unreleased`). The other night-6
  defines stay neutral (`MC_SUN_GAIN` 1, `MC_SUN_HIGH_DIM` 0, `MC_SHADOW_DENSITY` 1). Check: the release pak's
  `Clouds.cfx` equals `work/Clouds.cfx` (modulo CRLF), and equals the tested dev build `sk25p5` except for the
  tuning block / include line, with the same define values; cfxb 114322 bytes (dev build 112077 + cfib 3930).

## 20. Flat sheet seen from below on grey skies: deck lift (2026-12-06, in game, adopted)
- User observation (play, release + night-6 pak): on well-clouded skies the upper half of the clouds looks great,
  but from below the deck often reads as one continuous flat surface.
- Cause (code reading, §3 numbers): the cloudy profiles put the density peak almost at the layer floor (base/height
  ratio 0.046, base 3.57 km, thickness 3.57 km), and the base fades in over `MC_BASE_SHARP` 0.06 of the layer
  (~210 m). Once the envelope `m` saturates over large areas (merged deck), every column starts at the same
  height: one plane. The billow / detail erosion carves the sides and tops, but not the shared floor.
- Change (`work/Clouds.cfx`, patch regenerated): `MC_DECK_LIFT` 0.3 raises the base into the layer on grey skies,
  ramped by global cloudiness `MC_DECK_LIFT_C0` 0.35 → `MC_DECK_LIFT_C1` 0.6, off for storm towers. The lifted base
  varies with a coarse Worley channel (noise G, tile `MC_DECK_LIFT_TILE` 12 km, `MC_DECK_LIFT_VAR` 0.6: base between
  40 % and 100 % of the lift, i.e. ~0.43-1.07 km above the floor on `cloudy_no_rain` at full lift), fades in over
  `MC_DECK_SOFT` 0.12 of the layer (~430 m) and gets extra detail erosion `MC_DECK_FRAY` 0.25 near the base. Wisps,
  curl and top rounding now use the height above the lifted base. Cost: one extra noise sample per density lookup
  in the lifted band (none below it: early out), only on grey skies.
- ShaderCacheGen build of the dev pak passes.
- In game (2026-12-06 evening, MoodyBot `experiments/cloud_hdr_ab.py --set deck`, dev pak with the defaults above,
  kutna `k_fields_sky` spot, OBS source shots + PQ frames, 10 views; run notes in MoodyBot
  `notes/decklift_2026-12-06/`): undersides of `cloudy_no_rain` 13 h and `cloudy_frequent_showers` 17 h read as soft,
  rounded grey bulges instead of one plane (PQ structure 0.09-0.17, flat bright tiles 6-22 %). The user judged the
  lift pass "viel besser" from the shots and cancelled the `MC_DECK_LIFT 0` pass, so there is no paired
  off-measurement. Adopted as release values (already in the patch).
- Open: `summer_overcast` 13 h stays fairly uniform from below (structure 0.04-0.05, 47-57 % flat bright tiles);
  `cloudy_frequent_showers` 17 h towards the horizon shows a dark band with a straight lower edge (likely the
  horizon band of §17, not checked against lift off); cost not measured (one extra noise sample per lookup in the
  lifted band, grey skies only).

## 21. Cirrocumulus grain: Nexus feedback, rework in progress (2026-12-07 night, MoodyBot `cloud_hdr_ab.py --set alto`, OBS source shots, kutna `k_fields_sky`, `cloudy_no_rain` 15 h + `semicloudy_clear` 16 h, 20 degrees up x 4 directions; run notes MoodyBot `notes/alto_2026-12-07/`)
- Feedback (Nexus, 2026-12-06): "finely textured appearance, forming lots of small clusters" over about half of a blue
  afternoon sky; a second user called it cirrocumulus.
- Which layer: confirmed as our cirrocumulus (`McHighLayer`, alto branch). A build with `MC_ALTO 0` removes the
  milky, finely grained sheets over the blue (up to 9.8 % of the pixels change by > 8 grey levels against the
  installed build, `a_semi16_y180`); the volumetric layer is the same.
- Cause (code): one Perlin-Worley cell pattern at 6x the high tile (cells ~0.4-1.6 km at 9 km), a fine fBm field
  mask with 45 % cover and a soft 0.3 edge, full from cloudiness 0.4: uniform grain over large parts of the sky on
  every cloudy day.
- Rework (`work/Clouds.cfx`, not in the patch yet): separate fields from a large Worley fBm (`MC_ALTO_FIELD` 0.12,
  `MC_ALTO_COVER` 0.22, edge 0.06), a core with bigger, thicker cells and smaller, thinner ones at the edge
  (`MC_ALTO_CORE`, `MC_ALTO_SCALE` / `_EDGE`, `MC_ALTO_EDGE_THIN`), bent mackerel rows (`MC_ALTO_ROWS`,
  `_ROW_ANGLE`, `_ROW_WARP`, `_ROW_DEPTH`, faded out where a pixel covers a quarter row), cells from the fine Worley
  fBm (channel B) with a cell threshold (`MC_ALTO_CELL` / `_EDGE`) and a finer octave fraying the edges
  (`MC_ALTO_FRAY`); fade-in from cloudiness 0.25 instead of 0.15. Cost: up to 4 more noise samples per pixel inside
  a field.
- Rounds (dense variants with `MC_ALTO_COVER` 0.5 so a field is in view):
  1. default cover 0.22: no field in any of the 8 views (vs `MC_ALTO 0`: <= 0.2 % pixels differ). Rarer as wanted.
  2. dense, cells from channel R, threshold 0 in the core: smooth opaque white stripes, no cells. Cause: with the
     mask at 1 the old threshold `1 - mask` is 0, every cell fills.
  3. own cell threshold, rows 32: still smooth parallel stripes like contrails. Channel R has only 4 cells per
     noise tile (~3 km cells at scale 3.5, 6 km stretched): cells merge into the rows.
  4. cells from channel B, scale 2.5 / 4, rows 20, depth 0.6: separate elongated blobs in rows, too big, smooth and
     opaque ("sausages").
  5. scale 4 / 6.5, fray 0.5, opacity 1.2: small soft frayed puffs, natural, but the rows no longer read; row depth
     0.85 (round 5b) changed little in these views (the field edge was in view).
- User pick: round 5 (soft frayed puffs) as the default (`MC_ALTO_ROW_DEPTH` 0.3), with readable rows only as a rare
  "easter egg": `MC_ALTO_EGG0/1` 0.82/0.9 on the field noise's B channel switch a field to deep rows of bigger,
  stretched cells (`MC_ALTO_EGG_SCALE` 2.5, `MC_ALTO_EGG_STRETCH` 2). Forced everywhere (`eggdense`): long readable
  row pieces like round 3. Open: a view that shows a field core; the high layer is lit flat (light x alpha), so
  "brighter in the middle" comes only from thickness. Cost: not measured (measured before a release).

## 22. Deck cells: the storm cell look on grey skies (2026-12-07 night, same runs as §21, `--set cells` / `alto`)
- User: storm clouds are the highlight (clear single cells even under a closed cover); on non-storm skies single
  clouds look great, but merged areas read unnaturally thin and lose all structure from below.
- Storm vs grey sky inputs (§3): storm base 0.5 km, thickness 4 km, base/height ratio 0.5, turbulence 0.9, plus our
  tower path (`MC_STORM_DENSITY` 1.5, no top rounding, anvil); cloudy base 3.6 km, ratio 0.046 (density peak at the
  floor), turbulence 0.53. On decks the envelope saturates (§16), so the billow erosion cannot cut valleys.
- Change: `MC_DECK_CELLS` 1 (ramp `MC_DECK_LIFT_C0/C1`, not on towers): density peak moved to `MC_DECK_CELL_PEAK`
  0.45 of the layer, billow erosion `MC_DECK_CELL_EROSION` 0.85 (0.6 elsewhere), envelope capped at
  `MC_DECK_CELL_CAP` 0.8 for the erosion, density x `MC_DECK_DENSITY` 1.5.
- Result (`nocells` vs `cells`, PQ structure / flat bright tiles): `summer_overcast` 13 h up 0.038 -> 0.061 /
  56.5 -> 29.8 % and 0.052 -> 0.080 / 47.1 -> 24.4 % (a cell pattern with small gaps instead of one sheet);
  `cloudy_frequent_showers` 17 h up 0.116 -> 0.196 / 5.6 -> 1.4 % and 0.091 -> 0.148 / 50.0 -> 0.0 % (heavier,
  darker undersides with separate cells); `cloudy_no_rain` 13 h +0.006 structure (slightly more defined). The storm
  reference view (`foggy_storm_no_rain` 17.5 h) was a dark uniform sky, useless as a reference: next time the
  showcase storm scene.

## 23. Clean edges, fair density, edge refinement, fine octave (2026-12-07 night, `--set alto`, `edgesoff2` vs `edges2`)
- User: fair-weather clouds look frayed, could be denser; asked what "burning" frame time could buy (clean edges and
  soft fringes where wanted).
- Why edges are soft: the view march has the user's 96 steps over up to 20 km (~200 m steps, an entry edge lies
  anywhere between two samples, jitter + reprojection smear it), a slow density ramp at the edge, and one detail
  erosion everywhere. Release users also render the clouds at 1/3 resolution.
- Changes: `MC_EDGE_CLEAN` 0.7 / `MC_EDGE_W` 0.15 (above the soft base band `MC_EDGE_SOFT_BASE` 0.12 the edge ramps to
  most of the density at once, detail erosion halved there), `MC_FAIR_DENSITY` 1.3 below the deck ramp,
  `MC_EDGE_REFINE` 1 with `MC_EDGE_REFINE_STEPS` 4 (empty -> cloud steps of the view march: bisection to the edge, the
  missed segment is accumulated; entry edges only, exits stay coarse), `MC_DETAIL_FINE` 0.35 (a 3.7x finer octave of
  the detail noise, faded out 1.5 -> 5 km).
- Result (PQ structure, 8 views): +5 to +28 % in every view (cloudy 15 h 0.092 -> 0.118, 0.084 -> 0.094, 0.098 ->
  0.115, 0.102 -> 0.125; semicloudy 16 h 0.160 -> 0.169, 0.128 -> 0.149, 0.132 -> 0.152, 0.127 -> 0.152). In the
  shots: clear, dense silhouettes, the milky frayed rim is gone, small clouds compact instead of shredded.
- Pak size: +16 KB in total over 1.0.0 + deck lift (cfx +5.5 KB, cfxb +5 KB, dev cfi/cfib +5 KB); the cfxb is the
  tokenized script (`edges2` and `edgesoff2` have byte-identical cfxb, 118364 bytes, only the cfib differs); the GPU
  code is built by the game into the user cache. `noise3d.dds` stays 9.59 MB (97 % of the pak). A 256^3 volume
  would be ~73 MB VRAM and a ~75 MB zip; not pursued (bandwidth at mip 0, the fine octave covers the near range).
- Cost: not measured (the user measures before a release).


## 24. Flat undersides seen from below: base relief and underside shading (2026-12-07, MoodyBot `cloud_hdr_ab.py --set relief`, kutna `k_fields_sky`, OBS source shots + PQ frames, run notes MoodyBot `notes/relief_2026-12-07/`)
- User report (third time, after §20 deck lift and §22 deck cells): looking up, cloud undersides are smooth flat
  plates; structure only at the rim. Seen in the release 1.1.0 pak as well: `cloudy_no_rain` 13 h and
  `cloudy_frequent_showers` 17 h show large uniform grey plates, storm 13 h a uniform dark ceiling.
- Cause (code reading): (1) storm towers skip the deck lift, their base is one plane (`h / MC_BASE_SHARP`, ~240 m
  ramp at a fixed height); (2) the deck lift varies only on 12 km tiles, so up close it is a plane as well;
  (3) the light at the base depends only on the height in the layer (`hc` in the ambient and ground terms) and on
  the sun shadow, which is saturated under a thick body: a plane base gets one colour; (4) since the clean edges
  (§23) the ray is opaque a few metres past the base, so only that colour is seen.
- Change (`work/Clouds.cfx`): base relief for every layer, towers included: the base rises by up to `MC_RELIEF_M`
  between the bulges of a Worley noise (noise G, tile `MC_RELIEF_TILE`, plus `MC_RELIEF_FINE` of a 2.8x finer one;
  bulge centres hang lowest), sampled only in the band the relief can reach; and underside shading: the view march
  scales the in-scattered light of a sample by `1 - MC_RELIEF_SHADE * (2r - 1)` (r = relief noise, bulges darker,
  raised valleys brighter), faded out over `MC_RELIEF_SHADE_H` 0.25 of the layer above the base (`g_McShade` /
  `g_McShadeUse`, 1 outside the view march). Cost: up to two noise samples per density lookup in the base band.
- A/B (release `rel110` vs `relief1` = tile 2500 m, 500 m, fine 0.35, shade 0.35 vs `relief2` = 4000 m, 700 m,
  fine 0.45, shade 0.5; PQ structure / flat bright tiles):

  | View | rel110 | relief1 | relief2 |
  |---|---|---|---|
  | cloudy 13 h up y000 | 0.140 / 13.6 % | 0.148 / 12.5 % | 0.145 / 13.9 % |
  | cloudy 13 h up y180 | 0.105 / 36.3 % | 0.109 / 34.0 % | 0.110 / 33.5 % |
  | overcast 13 h up | 0.073 / 38.2 % | 0.084 / 33.1 % | 0.089 / 35.3 % |
  | showers 17 h up | 0.239 / 0.0 % | 0.228 / 0.0 % | 0.245 / 3.1 % |

  The tile metric barely moves (it counts tiles >= 250 nits; the grey undersides sit below that), but in the
  shots the plates turn into lumpy undersides with darker bulges and lighter seams: relief1 fine and cottony,
  relief2 bigger bulges with more contrast. Storm 13 h / 17 h from below: no visible change (a dark, hazy ceiling,
  p99 34-100 nits).
- Adopted (user pick, 2026-12-07): `relief1` = `MC_RELIEF_M` 500, `MC_RELIEF_TILE` 2500, `MC_RELIEF_FINE` 0.35,
  `MC_RELIEF_SHADE` 0.35, `MC_RELIEF_SHADE_H` 0.25 as release values (patch regenerated, MoodyClouds 1.1.0).
  Cost not measured: the suite cost run (MoodyClouds 1.1.0 vs vanilla, plus MoodyRain 1.2.0 vs vanilla rain) was
  cut for time and goes to the night shift (MoodyBot `reports/cost_2026-12-07/`). The 1.1.0 docs keep the 1.0.0
  table with a note that grey skies cost somewhat more.

## 25. A square in the night sky: the sun shadow volume footprint (2026-12-07, user in game, release 1.1.0 values)
- User report (night, rain, night vision potion, three screenshots): lumpy relief undersides only in a bounded field
  overhead, "clearly a square"; outside it the underside is smooth or brightly moonlit.
- Cause (confirmed by eye with debug view 6, see below): `GetOpticalThicknessCombined` switches hard at the footprint of the sun
  shadow volume (`shadowTC.xy` in [0, 1]). Inside, the light from above and below comes from the volume, which is
  built from our shape and so knows the relief; outside it is `density x distance` to the flat layer planes (no
  relief), and the light march drops from 6 to 3 steps. The relief makes the old vanilla seam visible.
- Debug table row 15 (new; debug view 6 tints the frontmost lit sample green = inside the volume, red = outside) at night,
  cloud base 3.0 km, thickness 1.2 km: the shadow volume is **16 x 16 km, 1.2 km high** (= layer thickness),
  centred on the camera (offset 0.07 km). From the ground (161 m) its edge sits about 20 degrees above the horizon.
- Confirmed (user, debug view 6, overcast night): the green / red border runs exactly along the edge
  of the square; seen from the ground the volume corner shows as a V across the sky.
- Change (`work/Clouds.cfx`, `MC_SHADOW_RIM` 0.25 = 4 km of the 16 km): the sky / ground optical thickness fades
  from the volume to the estimate over the rim (smoothstep, low detail samples use the volume alone only in its
  core). The estimate outside now works like the volume path: local density over the first third of the column
  above, one density sample for the rest (vanilla: local density x full height); the distance down runs to the cloud
  base (relief + deck lift, `g_McBaseM`), not to the flat layer bottom. Cost: one extra density lookup per lit view
  sample outside the volume core (beyond ~4 km). User look check (dev pak, 2026-12-07): "Sieht gut aus", adopted.

## 26. A bright jagged seam under the closed storm deck at the horizon (2026-12-07 night, MoodyBot showcase pass 1, release 1.1.1, OBS PQ recording)
- Shot `k_storm_builds` (Ratbor, 13 h, `semicloudy_clear` → `mw_set foggy_storm 1`, time ratio 600, pan −15°,
  pitch −6°). Once the storm deck has closed (~7 s), a thin line sits on the horizon above the far treeline for the
  rest of the shot. It is bright, jagged like a saw blade, and lit pink. It reads as a seam, not as sky. The blind
  contact-sheet review (Claude subagent, no hint) named it on its own: "a bright cloud band sits on the horizon like
  a seam".
- The same shot rendered in night 5 with **1.0.0** (16 h): in its place an evenly bright strip of sky under the deck
  with soft storm structure above. With 1.1.1 at 16–19 h (preview stills, night 7) the seam is brighter and orange.
  So it comes with the 1.1.x deck (deck lift §20 / deck cells §22: the bulging underside, cut off where the layer
  ends?). Cause not checked.
- `k_storm_tower` (`cloudy_frequent_showers`, 17 h) shows no seam with 1.1.1, nor with 1.0.0. Vanilla shows the
  flat ochre band of §17 there.
- Frames: MoodyBot `notes/night7/qc1/storm_n5_vs_p1.png`, `storm_sheet.png` (git-ignored run notes).

## 27. Cost of the 1.1.1 release against vanilla and 1.0.0 (2026-12-07 morning, MoodyBot night 7 block K, `experiments/clouds_cost.py` through `experiments/launch_state.py`, `WHGame.dll` vanilla, Trosky `t_castle_glade` 13 h, MoodySuite `docs/COST.md` key K3)
- Paired cost of the cloud pass (`mb_ab r_VolumetricClouds 0 1 8 6`, on minus off, ms). The cost moves with the
  game's launch state (MoodyBot FINDINGS §32), so the comparison that counts is the same-state one: every build
  measured after an alt-tab out and back (refocused state, cloudy only, one run per launch):

  | Build | cloudy mixed | cloudy sky |
  |---|---|---|
  | vanilla | +1.05 | +1.20 |
  | 1.0.0 | +2.05 | +1.76 |
  | 1.1.1 (6 launches) | +3.61 … +4.35, median +4.11 | +3.03 … +3.22, median +3.20 |

- **Extra over vanilla: 1.0.0 +1.0 / +0.6 ms, 1.1.1 +3.1 / +2.0 ms** (mixed / sky). 1.1.x roughly triples the
  extra cost of 1.0.0. Candidates (not split yet): deck cells (§22), edge refinement and the fine octave (§23), base
  relief and underside shading (§24), the soft shadow rim (§25: one more density lookup per lit sample beyond ~4 km).
- Full set, 1.1.1, two runs, fast state (Steam in front at launch): cloudy mixed +4.35 / +4.60, cloudy sky +2.96 /
  +2.87, storm mixed +3.75 / +5.13, storm sky +5.56 / +5.31. Vanilla two runs (base 8.16 / 5.75, state not
  certain): cloudy +0.96 / +1.07, +1.18 / +1.12, storm +0.97 / +0.95, +1.01 / +0.97. The storm sky view is the
  worst case of 1.1.1 (~+4.4 over vanilla).
- In the slow state (most normal launches: game in front) 1.1.1 cloudy mixed is +5.4 to +5.7 (4 launches); 1.0.0
  +2.45 in one slow-looking launch. Frame time with the clouds on, cloudy mixed: 1.1.1 10.8 (fast) / 14.1 (slow) /
  12.4 (refocused), vanilla 9.2–9.9.
- Rule 7 of the suite ("cost without a visible gain is removed"): this is for the user to weigh (look of 1.1.x vs
  ~2 ms); a per-feature split (dev cfi toggles, one launch, refocused state) would show what each part costs.

## 28. 1.1.1 in the night-7 showcase: thin dawn sky, flat storm deck (2026-12-07 afternoon, user review; MoodyBot FINDINGS §34)
- `t_dawn_fog` (Trosky, 05:00, `foggy_drizzly_B`, time-lapse ratio 300, cloud map override 1): with 1.0.0 (night 5)
  a closed cloud layer lit pink from below; with 1.1.1 (night 7) an almost clear sky, faint wisps, bright specks
  (stars by their fixed position). The user read them as "bright spots instead of clouds". The night-7 compare
  sheet (MoodyBot `qc.py compare`) shows the same loss on `t_semin_fog` (06:30) and `k_valley_dawn` (05:12).
- `k_storm_builds`: 1.1.1 builds a flat, structureless dark deck, with the seam of §26 at the horizon; 1.0.0 showed
  dark cloud masses with a front. The user preferred the night-5 storm.
- **Feature A/B** (2026-12-07 afternoon, MoodyBot `notes/fix_2026-12-07/`, `showcase.py --preview`, stills via OBS;
  release values + one change each, `build_dev.py --reset --no-install --set`): full storm (`foggy_storm` 16 h,
  `k_ratbor` yaw 0) and the dawn sky.

  | build | dawn deck | storm seam |
  |---|---|---|
  | 1.1.1 `943216ad` | gone (wisps, specks) | yes |
  | 1.0.0 | closed, lit | no (structured sky, bright gap) |
  | `MC_DECK_CELLS` 0 `faed5f37` | gone | yes |
  | `MC_DECK_LIFT` 0 `5f6bfb65` | gone | yes |
  | `MC_EDGE_CLEAN` 0 `bec7e2ba` | gone | yes |
  | `MC_RELIEF_M` 0 `bbf2e8ee` | **back** | yes |

  The base relief (§24) erases thin layers: `reliefH = MC_RELIEF_M / thickness`, so 500 m of relief on a layer
  thinner than 500 m lifts the base through the whole layer wherever the Worley value is low. The seam does not
  come from any of the four 1.1.0 features tested.
- Change: `MC_RELIEF_MAX` 0.5, `reliefH = min(MC_RELIEF_M / thickness, MC_RELIEF_MAX)`: layers of 1 km and more
  unchanged, thinner ones keep at least their upper half. Patch regenerated, CHANGELOG `## Unreleased`, build
  `469ed54b` (`dist/MoodyClouds-1.1.1-unreleased.zip`).
- **Storm seam: the HDR shoulder** (§19). Round 2 (same scene, full storm, yaw 0): 1.1.0 release: seam; release +
  relief cap with `MC_SHADOW_RIM` 0 `5d17c3ba`: seam; with `MC_SHOULDER` 0 `4fc984b3`: **no seam, and the storm
  sky has structure again** (dark masses, a lighter gap, like 1.0.0). The shoulder measures the cloud light in units
  of the sun's single scattering (`g_McSunRef`); storm profiles dim the sun to almost nothing, so every storm cloud
  sat far above the knee and was compressed by the power 0.5: the deck went flat, and the far band at the horizon,
  lit differently, stood out as the jagged seam.
- Relief cap check (round 2, release values + cap `469ed54b` vs 1.1.1): dawn deck back; `cloudy_no_rain` undersides
  from below unchanged; `summer_overcast` from below a little more closed (a thinner layer, now capped).
- Tried first: shoulder unit = sun + ambient sky light on the clouds (`c_fix2` `98b33fb9`): seam and flat deck
  stayed (round 3), dropped.
- Change: the shoulder fades out with the global cloudiness, `MC_SHOULDER_GREY0` 0.55 → `GREY1` 0.8 (weight
  `saturate(MC_SHOULDER) × (1 − smoothstep)`); `foggy_storm` has cloudiness 0.75 (§14 debug table), weight ~0.1;
  fair-weather 0.41 keeps the full shoulder, `cloudy_no_rain` 0.6 ~0.9. Round 4 (`83b852cd` = relief cap + this):
  storm at yaw 0 and −90 structured, no seam, the same as `MC_SHOULDER` 0; dawn deck there. The sunlit cumulus check
  failed twice on the weather (rain carried over, §33 of MoodyBot), so fair skies are checked in the showcase
  re-render (code path unchanged below cloudiness 0.55).

## 29. A fan of rows in the night sky: cirrocumulus rows in every field (2026-12-09, user in game, build `83b852cd` = §28 round 4; noise statistics from `dist/noise/noise3d.dds`, VERSION 2)
- User (two shots, night, looking up): the high cloudlets fill the whole sky with even small puffs; seen towards the
  horizon they line up in rows that run together at one point on the horizon, like a fan ("ich sehe Muster").
- Cause (code reading, not measured in game): our cirrocumulus (`McHighLayer`, alto branch), not the volumetric
  layer (it has no direction-dependent term). Every field had rows, not only the egg fields: `MC_ALTO_ROW_DEPTH` 0.3
  cut the gaps 30 % deep everywhere, every 2 km (40 km tile / `MC_ALTO_ROWS` 20), always along one world direction
  (`MC_ALTO_ROW_ANGLE` 1.9), and `MC_ALTO_STRETCH` 1.4 drew the cells out along them. The layer is a plane at 9 km,
  so parallel world lines meet at a vanishing point on the horizon: the fan. Across them, the same field reads as
  even dots. One field is tens of kilometres wide, so under it the pattern fills the sky.
- Field and egg shares (z slices and frequencies of the shader on the noise volume, smoothstep as in the shader;
  scratchpad scripts, not kept):
  - field area (mask > 0) by `MC_ALTO_COVER`: 0.22 → 5.3 %, 0.20 → 4.3 %, 0.18 → 3.7 %, 0.16 → 3.1 %,
    0.14 → 2.7 %, 0.12 → 2.2 % of the layer (field noise G channel at `uv × MC_ALTO_FIELD`, z 0.41).
  - egg on the field noise's B channel (§21): B follows G (both Worley fBm), so the "rare" egg covered 28.5 % of the
    field area at 0.82 / 0.9 (15.9 % fully); 0.9 / 0.96 still 15.9 %.
  - egg on the patch noise's B channel (`uv × 0.25`, z 0.13, independent of the fields): 0.70 → 11.0 %,
    0.75 → 7.1 %, 0.80 → 3.9 % of the field area (ramp width 0.08).
- Change (user: rows away, fewer cirrocumulus): `MC_ALTO_ROW_DEPTH` 0, `MC_ALTO_STRETCH` 1 (normal fields: round,
  frayed cells, no direction), `MC_ALTO_COVER` 0.16 (field area 5.3 → 3.1 %), egg from `patch.b` with
  `MC_ALTO_EGG0/1` 0.72 / 0.8 (~9 % of the field area). Egg spots take one of three row directions 60° apart
  (`MC_ALTO_EGG_TURN` 1.0472) picked by `patch.g`; neighbouring directions cross-fade, each evaluated in full (a
  smoothly varying angle would swirl the rows, the rotation runs about the world origin). The cell code moved into
  `McAltoCells`; up to three evaluations (3 noise samples each) only in egg ramps and direction seams, one elsewhere.
- Dev pak installed (`build_dev.py --reset`; the plain run took the old loose tuning file from 2026-12-07 with the
  old alto values, so a dev install after a shader change needs `--reset`). Not yet checked in game; cost not
  measured (measured before a release).
- First in-game check (2026-12-09 night 9, MoodyBot `cloud_hdr_ab.py --set alto_night`, kutna `k_fields_sky`,
  `cloudy_no_rain` / `semicloudy_clear` 22 h at 12 and 45 degrees up, `semicloudy_clear` 15 h, OBS source shots +
  PQ frames; builds `83b852cd` (old), `e56d7c71` (new), cover-0.5 test builds with old row values / new values):
  not conclusive. Old and new differ by <= 0.3 PQ codes (10 bit) in all 12 views, the dense builds as well; at
  22 h even dense vs normal cover differ by <= 0.6 codes (the night sky sits at PQ ~50-84): no field shows in these
  views. By day dense vs normal differ (13.8 codes at 15 h). The night soak windows (MoodyBot night 9 block P)
  look for the rows in the director's own skies.

## 30. Rain curtains in the distance (W): first in-game rounds (2026-12-09 night 9, MoodyBot `cloud_hdr_ab.py --set curtain`: `k_meadow_sky` / `k_fields_sky` / `t_castle_glade`, `cloudy_frequent_showers` (+ `_B`) 14-15 h, `foggy_storm` 16-17 h, a fair control, OBS source shots; research MoodyBot `notes/night9/w_research.md`, Fable reviews `notes/night9/fable/V1_w_design.md`, `V3_w_pass1_blind.md`; code in `work/Clouds.cfx` only, not in the patch)
- Research (offline): the cloud shader has no rain value per place (the engine decides rain only at the player from
  the local cloud value); proxy = raw cloud mask `horizontal + 1 - localCloudiness` above 0.55 (the densest tenth,
  ~0.85 km median cells). Today's virga gate `mcStorm` is 0 on both shower profiles (thickness 2000 m) and 0.33 on
  `foggy_storm_B`. Shower gate (turbulence >= 0.75, thickness >= ~1.7 km, cloudiness >= 0.6, cloud sky light < 2): 1
  on the four rain profiles and `foggy_storm_no_rain`, 0 on dry ones except `cloudy_no_rain_C` at dawn / dusk /
  night. The view march ends at the depth buffer, so terrain cuts the shafts; the maps are 4096 m, so a floor is
  needed past the edge. Storm bases (300-500 m) meet the horizon at ~10.7 km (`MC_CURVE` 40): storm curtains are a
  band a few degrees high, showers (3 km base) are the case for W.
- Code (`MC_RAIN_CURTAIN` 0 = off, numerically today's shader): the virga lead slab reaches `MC_RAIN_FLOOR` under
  raining cells; the curtain fills the band under the lowest lifted base (`lift * (1 - MC_DECK_LIFT_VAR)`) down to
  the floor; `McMarchDepth`: the lead takes `MC_RAIN_STEPS` (24) linear steps of its own in front of the layer's 96
  quadratic steps (a shared budget would leave a shower layer 12-33 steps); no edge refinement on curtain steps;
  leads < 500 m skipped.
- Pass 1 (fade-in 2.5-4.5 km, density 0.25 / 0.35 / 0.6): curtains appear on showers, none in the storm or fair
  views, no comb in the §11 views. But too near and too solid: frame-high dark columns from 2.5-5 km ("tornado"),
  streak fans converging upwards, hard slab edges, and sunlit samples far below the base read white (the light march
  from there finds no cloud above); the densest build showed saturated blue-black blobs at the curtain foot.
- Pass 2: curtain samples lit from the cloud base above them (`mcLightPos.z = max(z, cloudAltitude + 1)`): white
  pillars and blue blobs gone. With a fade-in of 5-10 km (density 0.2) one faint grey shaft remains in 15 views; with
  6-12 km (0.12) none. In these small maps most shower cells in view stand within 5 km.
- Open: a smooth veil (solid share 0.85) at 5-9 km fade-in, density 0.15-0.25 (paks built, MoodyBot
  `notes/night9/paks/c9_w3a.pak` / `c9_w3b.pak`); cost not measured (no candidate passed the look).
- W pass 3 checked (2026-12-11 night 11 F5, MoodyBot `cloud_hdr_ab.py --set curtain_k`: the 4 kutna curtain views,
  8 shots, same game day 54, release clouds swapped for the night-9 paks; sheet MoodyBot `notes/night11/w_pass3_sheet.png`):
  the curtains still read as vertical lines in the sky in all three; c9_w3b draws them as hard, bright vertical bars
  (the most artificial), c9_w3a in between, pass 2 (c9_w2a) single thin lines. No smooth veil: pass 3 does not pass
  either. (These paks are night-9 code, before the §32 work.)

## 31. Weather blends darkened into a grey sheet and snapped back: the HDR shoulder (2026-12-09 night 9, MoodyBot `experiments/blend_snap.py`, soak window inversion_day; kutna `k_meadow_sky` 10 h, `mw_set semicloudy_clear_B 0` then `summer_overcast_B` with a blend, OBS clip, mean of the upper half 0-255; Fable diagnosis MoodyBot `notes/night9/fable/V2_blend_snap.md`)
- Found in the director soak test: during the director's 2 h blend `semicloudy_clear_B -> summer_overcast_B` the sky
  darkened steadily into a flat grey sheet and at the blend end jumped back in one frame.
- Reproduced: build `e56d7c71`, blend 2 h at ratio 120: 147 -> 55, then +86.5 in one frame exactly at the blend end;
  blend 0.5 h at ratio 15 (play speed): 145 -> 66, +78.1 at the end. Vanilla clouds (pak off): 143 -> 138, largest
  step +0.6. So every director change towards such a profile showed it in play.
- Not the density, not a cbuffer jump: dev view 1 shows every input moving smoothly through the blend end
  (cloudiness 0.480 -> 0.481, thickness 1.229 -> 1.200 km, softness 0.993 -> 1.000, ...). Dev view 4 seemed to put
  the fault in the density (its vanilla half stayed smooth), but that half also runs the vanilla light (`g_McLit` 0)
  and so never had the shoulder. `MC_MAP_LOCAL` 1 only shrank it (146 -> 115, +24.9) and brought back the map walls
  (§9).
- Cause: the shoulder (§28) measures the cloud light in units of `g_McSunRef` = sun light x the profile's sun single
  scattering. `summer_overcast_B` (and other overcast profiles) set that scattering to 0. During the blend the unit
  shrank towards 0, every cloud went far above the knee and its light was cut like a square root (the grey sheet);
  at exactly 0 the guard `g_McSunRef > 0` switched the shoulder off (the one-frame jump). The grey fade of §28 did not
  cover it (cloudiness 0.48 < `MC_SHOULDER_GREY0` 0.55).
- Proof: `MC_SHOULDER` 0: 148 -> 133, largest step +0.4.
- Fix (`work/`): the unit is floored at `MC_SHOULDER_SUN1` 4 and the shoulder weight fades with
  smoothstep(`MC_SHOULDER_SUN0` 1, SUN1, sun single scattering). Identical for scattering >= 4 (fair profiles read 8)
  and at 0; in between the shoulder is weaker than before, never stronger. Blend 2 h ratio 120: 147 -> 133, largest
  step +0.4; 0.5 h ratio 15: 145 -> 132, +0.2. Fable diff review: no bug (`V2_shoulder_fix_review.md`).
- Steady states with the fix (sets that repeat within 0.3 PQ codes between launches): night views unchanged
  (0.3-1.1 codes), fair `semicloudy_clear` 15 h 14-19 codes different (46-56 % of the pixels by > 8), the
  `foggy_storm_no_rain` underside 23-43 codes: these profiles have a sun single scattering between 0 and 4, where the
  fix weakens the shoulder. Not adopted (approved fair / storm looks would change); in `work/` only (MoodyBot
  `notes/night9/paks/c9_shfix.pak`). Next: read the profiles' sun single scattering (dev view 1 row 2, field 2) and
  set SUN0 / SUN1 below the lowest steady value of the fair and storm profiles, so only the blend towards 0 changes.
- Decision 2026-12-09 (user, in-game tour after night 9): adopted. Blend "looks good, gaps stay, structure
  visible", fair cumulus 15 h "richtig gut", storm from below "nur geil". In the patch (`## Unreleased`, "Smooth Weather
  Changes"); the curtain code (§30) stays out of the patch (kept in the git-ignored `notes/night9/Clouds_work_with_W_and_shoulder.cfx`).
  User wishes for later: a smoother dark-to-grey gradient on undersides; not every near cloud with a grey floor.

## 32. Clean near clouds: no crumbs, no small white dots (2026-12-10 night 10 K, MoodyBot `cloud_hdr_ab.py --set near` = 23 near views 20-85 deg up, fair / broken deck / overcast, 10-23 h, kutna + trosky; `experiments/speck_scan.py` v3; blind sheets to Fable and Carbon; code `work/Clouds.cfx` only, edits in MoodyBot `notes/night10/kcode/`, not in the patch)
- User (2026-12-10): near clouds still fray; "never readable (indistinct) small white cloud dots".
- What the release does (Fable code review + shots): the detail erosion (750 m tile, 23-94 m cells; fine octave
  6-25 m under 5 km) cuts the thin rim of a body into detached cells, and the clean-edge ramp (`d / MC_EDGE_W` =
  x6.7) makes each of them solid white: crumb fields along every near edge. Separate from that, small round billow
  puffs (a few hundred metres) stand alone where the envelope is mid-range; at 5-15 km they are 5-25 px dots.
- New switches (all off = release, `work/Clouds.cfx`): near calm `MC_DETAIL_NEAR_EROSION` / `NEAR0` / `NEAR1`,
  `MC_EDGE_FLOOR` (after the gates, before the ramp), fragment gate `MC_SPECK_GATE0/1` on the body before the
  detail erosion, `MC_PUFF_GATE0/1` on the envelope, erosion taper `MC_DETAIL_TAPER` (erosion x
  saturate(body / K)), exit refinement `MC_EDGE_REFINE_EXIT` / `MC_EXIT_FAR` (exact rescale of the last step),
  coarse near detail `MC_DETAIL_COARSE` (blend to a 2x coarser octave below NEAR0..NEAR1, one lookup).
- Results (clear specks summed over the 23 views; release 93): near calm 0.4 alone 60 (fray barely lower); exit
  refinement alone 97 (no effect; with c5g vs c5gx 0.34 % of pixels > 8 levels); puff gate 0.15 / 0.20 = no change
  (acts too rarely); combination c1 (near calm 0.4 + gate 0.08 / 0.22 + floor 0.06 + soft base 0.06 + exit) 64,
  clean edges but round "inflated" bodies; taper 0.3 + gate + floor + puff (c4) 58, cauliflower kept; c5 (= c4 +
  near calm 0.7 @ 4-9 km) 50; coarse 0.7 + taper 0.3 (c8) 49 but smooth balloon edges, with taper 0.2 (c9) 66 and
  the most natural near lobes; strong gate 0.15 / 0.35 removes the lone puffs (c6 51, r2_c9g 52) but thins the sky.
- Blind reviews: release last in every judgeable row (Fable, Carbon, me); between the candidates Fable and Carbon
  independently ranked c5 the best balance (m2), r2_c9g the cleanest but emptiest.
- Pick **c5gx** (`MC_DETAIL_TAPER` 0.3, `MC_SPECK_GATE0/1` 0.10 / 0.25, `MC_EDGE_FLOOR` 0.06, `MC_PUFF_GATE0/1`
  0.15 / 0.20, `MC_DETAIL_NEAR_EROSION` 0.7 @ 4000 / 9000; no extra lookup): 54 specks, clean near edges, cloud amount
  near the camera unchanged; far views (`k_far`): PQ structure 0.060 -> 0.065, share >= 470 nits 2.72 -> 2.12 % (the
  Zdar cumulus thinner: gate and floor have no distance term). Strict alternative r2_c9g. Not checked: 1/3 cloud
  resolution, cost, flicker in motion.
- Correction (2026-12-11, night 11): the round-3 "pans" (`cloud_hdr_ab.py --pan`) were no slow pans. `showcase.cam_lua`
  takes key times in seconds and the script gave the end key t = 1.0, so the ±12° swing ran in the first second
  of the clip and the rest held the end view. "Clean in motion" is therefore not shown; flicker in motion stays
  open (script fixed: end key at t = `--pan`).
- Resolution (2026-12-11): the game the bot drives runs at `r_VolumetricClouds` 1, so all of K (and every night before) was judged at the 1/3 cloud image release
  users get; "c5gx at 1/3 resolution" is what was measured. Full resolution was not checked for c5gx.
- Repeat 2026-12-11 (night 11, MoodyBot `cloud_hdr_ab.py --set near_k`, the 9 kutna near views, 18 shots, both builds
  on the same game days 55-59, `r_VolumetricClouds` 1): `speck_scan` release -> c5gx mean score 23.3 -> 14.4, clear
  specks 257 -> 180, fray 9.34 -> 7.65; c5gx lower in 13 of 18 shots. Night 10's result holds on fresh shots.
- Storm views (night 11 F4, c5gx, `storm_k`): the storm took only at `k_storm_tower` (Sedlec / Ratbor stayed fair
  cumulus, director trap). There: one soft bright round blob at the deck's lower edge, no hard white flecks; a thin
  bright rim along the tree-line silhouette (1-2 px at 1280), matching the soft halo §(r_VolumetricClouds 1) noted
  for the half-res cloud image.
- **Tree-line halo = MoodyClouds at the 1/3 cloud image** (night 11 r6, `k_storm_tower` y0, `foggy_storm_no_rain` 17 h,
  same game day; tree-line crops 2x nearest: MoodyBot `notes/night11/k/halo_cv1_cv3_vanilla.png`): c5gx at
  `r_VolumetricClouds` 1 draws a distinct bright, warm 1-2 px rim along the tree-line silhouette; c5gx at full
  res (section 7) nearly none; vanilla at 1 no thin rim (a broad soft bright band behind the trees, the trees
  themselves blurred). So the rim comes from MoodyClouds' sharp upscale of the low-res cloud image at depth edges
  (Phase 4 / §7: "no halos at full res"), and it is what release users (always 1/3) see in every storm and overcast
  view with a tree line. Code reading: `CloudsBlendPS` (the upscale) is vanilla (bilateral weights `(min/max)^4` on the
  half-res min / max depth; `McMinMaxDepth` is the identity there), so the rim must come from the colours MoodyClouds
  computes for the low-res texels at the edge (the min-depth ray that ends at the trees, or brighter haze / light near
  the horizon) mixed in by the bilateral blend. Next: dev view of `scaledColorBuffer` / `scaledMinColorBuffer` at the
  tree line, vanilla vs MoodyClouds. Not started.
- Lead (code reading 2026-12-11 11:15, not tested): the halo was seen "in every storm still" (night 10), and only in
  storms (`mcStorm` > 0) MoodyClouds' virga stretch (`MC_VIRGA`, §11) marches below the cloud base and adds the lit
  rain shafts. A half-res texel on the tree line gets that light up to the far plane on its max-depth ray (sky) and
  only up to the trees on its min-depth ray, so the bilateral blend at the silhouette mixes two very different colours.
  Test: an `MC_VIRGA` 0 dev build vs release at `k_storm_tower` 17 h, `r_VolumetricClouds` 1 (the `halo_k` set).
- **Adopted into the patch as 1.1.3 (2026-12-12)**, values as above; the night-12 `MC_UPSCALE_*` switches and dev views come
  along at 0. Check: every `clouds@*` variant in the user shader cache of the play install (c5gx dev pak `3c03f249`, 10
  variants of 7 shaders) disassembles to the same DXIL as a variant of the release build (0 differing lines). The cached
  files hold several variants each: compare all of them, not the first (the first ones are different permutations).
  Cost of 1.1.3 not measured yet.

## 33. The night pattern is the volumetric layer, not the cirrocumulus (2026-12-10 night 10 B, MoodyBot `cloud_hdr_ab.py --set b_night`, kutna `k_meadow_sky` / `k_fields_sky`, 40-45 deg up; builds `83b852cd` (old), release 1.1.2 `2bd1d4dd`, release values with `MC_ALTO` 0; OBS source shots)
- The user's pattern shots (2026-12-08/09 night, §29) were taken with `83b852cd` (the user's logs: `MoodyClouds.pak`
  9 882 557 B in all four night sessions); the director had `summer_overcast_C` (23:49), `summer_overcast` (04:53),
  `cloudy_no_rain_C` (04:54) up, situation inversion.
- Reproduced: `summer_overcast` at 3 h, 40 deg up: with `83b852cd` the whole sky is a field of small, even puffs in
  rows converging on the horizon, as in the user's shots. The release shows the same kind of field with larger,
  fewer, less regular puffs.
- `MC_ALTO` 0 vs 1 (release values): identical in all 10 views (mean |diff| <= 0.25 of 255 in the upper part), so
  the cirrocumulus (§29's suspect) is not in these pictures; the puffs are the volumetric layer (grey-sky deck at
  night). The §29 row fix may still have been right for the rows the user saw towards the horizon; the even puffs
  overhead are the volumetric deck. Old vs release differ strongly in 4 of 10 views.
- Not done: vanilla A/B, FFT of the row spacing; the K pick (§32) on this view runs in the same night's last block.
- Vanilla A/B (2026-12-11 night 11, MoodyBot `cloud_hdr_ab.py --set b_night --tag vanilla_night`, clouds pak off,
  same views, same game days 55-57 as old / release; sheet MoodyBot `notes/night11/f6_old_rel_vanilla.png`): at night
  vanilla shows **no puff field**: `summer_overcast` 3 h and `summer_overcast_C` 1 h are an almost even dark deck.
  Radial power spectrum of the PQ frame (sky part, Hann window; energy, spectral centroid in cycles per frame height,
  power share at 8-40 cycles = puff scale): overcast 3 h release 3.7e5 / 3.0 / 9 %, old 1.1e5 / 4.2 / 13 %, vanilla
  1.4e4 / 1.2 / 0 %; overcast_C 1 h release 3.6e5 / 2.3 / 3 %, vanilla 5.9e3 / 1.7 / 1 %; dawn `cloudy_no_rain_C`
  4.5 h release 8.8e5 / 2.7 / 7 %, vanilla 8.2e5 / 1.5 / 1 % (same energy, larger and softer cells). So the night
  pattern is MoodyClouds' own structure on a deck that vanilla draws flat; at dawn both have cells, MoodyClouds' are
  about half the size and sharper.
- c5gx (§32 pick) on the same night views (2026-12-11, `c5gx_night2`, days 55-57; sheet MoodyBot
  `notes/night11/f1_old_rel_c5gx_vanilla.png`): practically the release's night deck. Spectra release -> c5gx:
  overcast 3 h y045 3.7e5 / 3.0 / 9 % -> 5.6e5 / 2.9 / 8 %, y225 5.0e5 / 2.9 / 8 % -> 6.6e5 / 2.8 / 7 %;
  overcast_C 1 h 3.6e5 / 2.3 / 3 % -> 3.9e5 / 2.5 / 4 %; dawn 8.8e5 / 2.7 / 7 % -> 6.0e5 / 2.7 / 7 %. c5gx neither
  removes nor adds to the night puff field (a bit more contrast at overcast 3 h); a calmer night deck needs its own fix.

## 34. The tree-line rim at the 1/3 cloud image is neither the upscale weights nor virga (2026-12-11 night 12 B1, MoodyBot `cloud_hdr_ab.py --set halo12`, `r_VolumetricClouds` 1, kutna, c5gx values from work; crops of `k_storm_tower` y0 17 h at 1280, tree line 3x nearest)
- User (16:45): the halo shows only in storms, only on far tree crowns, there always; very strong in the foggy-storm
  showcase clip.
- `MC_UPSCALE_EDGE` (CloudsBlendPS: Gaussian weight in the relative depth difference instead of vanilla
  (min / max)^4; 0.1 and 0.05): the rim is unchanged against the control u0. So the rim pixels do not mix the
  sky ray into the crowns.
- `MC_UPSCALE_EDGE` 0.1 + `MC_VIRGA` 0: the rim stays, light blue-grey instead of warm (and the sky above the trees
  lighter). Virga only tints it.
- The rim hugs the crowns on the sky side, 1-2 px at 1280. A sky pixel takes the max colour of its 4 texels at full
  weight; next to the trees those texels also hold scene depth. Next test: `MC_UPSCALE_SKY` (a sky pixel ignores the
  max colour of texels with scene depth, `pow(min / max, 64)`), builds s1 `0dd8eeb8`, s1 + u10 `53abe415`.
- `MC_UPSCALE_SKY` (s1, sky pixels from pure-sky texels only): rim unchanged (19:25). So neither the weights nor the
  texel choice of the upscale makes it. Settings read (no change): `r_Sharpening` 0, `r_AntialiasingTAASharpening`
  0 in the 2026-12-03 dump; the game renders at 2/3 scale and an upscaler draws the output. Next: the same views with
  `r_VolumetricClouds` 0 (no volumetric clouds) and 3 (diagnosis toggle, set back at once): does the rim belong to
  the cloud image at all?
- **The rim belongs to the 1/3 cloud image** (20:14, same session, c5gx control): with `r_VolumetricClouds` 0 (no
  volumetric clouds) the crowns stand clean against the sky, no rim; at 3 no rim either (the storm had thinned by
  then). Why s1 could not work: a sky pixel within ~1 texel of a crown has all 4 bilinear texels holding scene
  depth, so down-weighting them all keeps the same mix. `MC_UPSCALE_SKY` 2 (build s2 `4067e84e`): such a pixel takes
  the max colour of the pure-sky texels in the next ring (5x5 minus the inner 3x3, weighted 1 / (1 + d^2)).
- `MC_UPSCALE_SKY` 2 (s2, next pure-sky ring): rim unchanged (20:24). `ENABLE_FULL_SIZE_FOG` is off in this build,
  so the blend adds no fog of its own.
- **Dev view 7** (red = share of the min colours per pixel, d7 `ac299449`, 20:30): open sky reads orange (vanilla
  weights give min and max colour 50 / 50 where both depths are at the far plane), the sky pixels along the crowns
  read untinted (max colour only: their texels' min depth is the tree). So the rim is the jump from the 50 / 50 mix
  to max-only; in storms the min and max colour of a sky texel differ (the min ray gets its own fog / virga
  snapshot), at full res and without volumetric clouds there is no such texel edge. Fix candidate `MC_UPSCALE_SKY` 3
  (s3 `a3bdb1a4`): sky pixels never take the min colour; tree pixels unchanged.
- s3 (sky pixels max colour only): rim unchanged (20:40). **Dev view 8** (red = full-res depth > 0.999 = sky,
  green = cloud colour x depth elsewhere; d8 `6610842b`, 20:46): the sky test is right (sky red), and the rim is
  **green, i.e. on the tree side**: the crown pixels along the sky carry a brighter cloud colour than the trees
  below. Far crowns sit near the far plane, so the vanilla weight (d / D)^4 of an edge texel's max colour (a sky ray
  with clouds and virga up to 30 km) stays 0.3-0.8, and even a Gaussian in the relative depth (u10 / u05) leaks.
  Every sky-side fix (s1-s3) missed it. Candidate `MC_UPSCALE_SKY` 4 (s4 `3e6fd920`): a pixel with scene depth never
  takes the max colour of a texel whose max depth is the sky.
- s4 (scene pixels never take a sky texel's max colour): rim still there, perhaps a little thinner (20:55). So the
  crown pixels' min colour itself is brighter than the inside of the tree line, where vanilla mixes min and max
  50 / 50 (both rays end at the trees but get their fog separately: max ray at the cloud front depth, min ray at
  `distanceAvgMinDepth`). Candidate `MC_UPSCALE_SKY` 5 (s5 `758336c5`): scene pixels min colour only, sky pixels
  max colour only (max only as a fallback).
- s5 (21:02): rim fainter, not gone, virga unchanged; the best of the five, never installed. The crown texels' own min
  colour is still brighter than the inside of the tree line. Next: why (ray step spacing to 30 km against the trees, or
  the temporal reprojection rejecting edge texels). Crops: MoodyBot `reports/night12/halo_u0_s5.png`.

## 35. The fan by day: same pattern in the volumetric cumulus, origin still open (2026-12-13, two user screenshots in normal play, installed build not checked; offline measurements, no game run)
- **Cause found 2026-12-19: the base relief repeats every 2.5 km, see section 39.**
- User (two daytime shots, broken cumulus, ~15-30 deg up): the same fan as the night shots of §29 / §33, now in big,
  low cumulus: rows and streaks of the field run together towards one point on the horizon. So it is not the
  cirrocumulus (9 km, off-rows since 1.1.2) and not a night-only effect.
- No built-in direction in the inputs: the density code samples the coverage (`pc.xy / 30000`), shape, detail, relief
  and lift noise with one scale for x and y, the local map is off (`MC_MAP_LOCAL` 0). Vanilla `cloud_mask.dds`
  (`VolCloudMaskTex`, 2048², BC4, mean 0.356, sd 0.133): structure-tensor coherence over the whole tile 0.014; angular
  power spectrum flat within ±10 % at 64-256 cycles per tile, ±25 % at 16-64 (2-16 too few samples to read).
  `noise3d.dds` is cubic Worley / Perlin by construction (`tools/make_noise.py`).
- The shots (structure tensor in 48 px blocks, red marks masked): signed tilt goes from +0.48 (lines falling to the
  right) on the left to -0.37 on the right, zero near the frame centre (x 1043 / 1085 of 2000). That alone does not
  prove a fan: plain perspective of an isotropic field does the same (cells stretch along the iso-distance arcs
  around the zenith, U-shaped in a pitched-up view). The hint against plain perspective: in the top third the centre
  columns lose their horizontal grain (cos 2a +0.06 / -0.02 and +0.17 against +0.37 to +0.75 at the sides), while
  perspective would make the centre the most horizontal. ~~Weak to medium evidence~~ **Void, see the third shot.**
- Third user shot, same session, a few game minutes later, turned about 180 deg (compass SO-S-SW-W, centre ~SSW;
  larger, more separate clumps): **no pattern by eye**. The same measures give the same numbers as the two fan shots:
  tilt +0.44 left to -0.41 right, zero at x 1034; top third centre cos 2a -0.03 / +0.04 / -0.15 against +0.23 / +0.78
  at the edges. So these image-space statistics only show the perspective of the view and say nothing about the fan.
  A real measure needs the camera: rectify the sky to the cloud base plane (pitch and FOV known from MoodyBot) and
  look for a world direction there.
- What the third shot means: a world-fixed fan along the earlier view direction would have its twin (the opposite
  vanishing point) in this view; the user sees none. Either the fan comes and goes within minutes (field or weather
  state), or it needs a fine, dense field like the first two shots. A pure perspective illusion would also show here
  if the field were the same; it was not.
- Suspect (not tested): the cloud motion. A layer drifting with the wind has a screen flow that radiates from the
  wind's vanishing point on the horizon; anything that smears along the motion (temporal reprojection, §9 saw it smear
  the ribs) draws streaks towards that point, by day and night alike.
- Decisive test (one spot, a few minutes): turn the camera 90 / 180 deg (a world-fixed vanishing point stays on its
  landmark and has a twin behind; a perspective illusion stays in the frame centre), then
  `r_VolumetricCloudsTemporalReprojection` 0 for a moment (fan gone = reprojection; set back to 1), and the vanishing
  point against the wind direction (`GetWind`). Queued as MoodyBot night 13 block D.

## 36. Cost anatomy, level 1 / Lite switches and a storm look (2026-12-14, MoodyBot night 13 blocks O / S; code in `work/` only)
- **Anatomy** (code reading by a subagent, `notes/night13/clouds_anatomy.md`): the extra cost over vanilla sits in
  `RenderCloudMonolithicCS`. Per far cloudy pixel (cloudy mixed view, 96 steps) ~1180 texture fetches against
  vanilla's ~720: lighting of lit samples ~40 % (9-10 full density lookups per lit sample outside the shadow-volume
  core, vanilla 3), edge refinement ~25 % (~14 lookups per entry), view march ~35 %. Detail, fine and relief read
  mip 0 of a high-frequency 3D noise (cache misses). No integer math in the hot path. On a GTX 1060 the texture rate
  (not the integer multiply that hurts MoodyRain, MoodyRain FINDINGS section 23) is the bottleneck.
- **Switches** (all default to today's path; `notes/night13/clouds_l1_changes.md`): exact savers `MC_OPT_REUSE_DENSITY`
  (density at the light-ray origin reused), `MC_OPT_TURB_SKIP` (turbulence lookups skipped where |turbulence| <= 1
  cannot change the envelope), `MC_OPT_SUN_SAT` (sun march stops at the 1e-6 transmittance floor),
  `MC_OPT_SHADOWGEN_DEDUP`, `MC_OPT_EXP_OCT`; look levers `MC_EDGE_REFINE` 2 (bisection only, the missed segment lit
  with the sample), `MC_LIGHT_STEPS_LOW` / `MC_LIGHT_LOW_T`, `MC_LIGHT_DETAIL`, `MC_SKY_EST`, `MC_SHADOWGEN_DETAIL`,
  `MC_DETAIL_MIP`; compile-time guards for the zero values Lite uses.
- **The default path is not bit-identical in DXIL** (build of the pre-night file vs the new file with no `--set`,
  disassembled with the mod tools' dxcompiler): `computecloudmap`, `densityreadback`, `cloudsblend`, `reprojectclouds`
  and the vertex shader are identical; `rendercloudmonolithiccs` has 130 `sampleLevel` calls instead of 150 (fmul
  2793 vs 3166) and `cloudshadowgencs` 36 instead of 27. The subagent's edits alone already give this (bisected: its
  file without the storm switches differs the same way). It may be a different inlining / unrolling of the same
  arithmetic (the guards add `[branch]` structure), but that is not proven. Until it is, release 1.1.3 (`r113`,
  `14d400be`) is the reference for every look and cost comparison, and the default path of `work/` is not adopted
  into the patch.
- **Measured** (MoodyBot night 13 C1, 2026-12-14 04:47-06:19; K2, refocused, Trosky `t_castle_glade` 13 h, paired
  `r_VolumetricClouds` 0 -> 1, one run per view, one launch per build; rain = MoodyRain work base pak; ms, cloudy
  mixed / cloudy sky / storm mixed / storm sky):

  | build | cloudy mixed | cloudy sky | storm mixed | storm sky |
  |---|---|---|---|---|
  | vanilla clouds | +1.34 | +1.20 | +1.26 | +1.21 |
  | release 1.1.2 (`412140bc`) | +6.54 | +5.54 | +5.24 | +4.00 |
  | release 1.1.3 (`14d400be`) | +6.25 | +4.94 | +5.08 | +3.38 |
  | work defaults (`base`) | +6.32 | +4.82 | +5.15 | +3.48 |
  | level 1 exact savers (`l1`) | +6.37 | +4.86 | +5.17 | +3.52 |
  | l1 + `MC_EDGE_REFINE` 2 (`er2`) | **+3.85** | +3.27 | +2.99 | +2.27 |
  | l1 + edge 2, light steps low 2 @ T 0.1, no fine in light, no detail in the shadow volume (`l1b`) | +4.19 | +3.50 | +3.43 | +2.37 |
  | Lite (section 7b values) | **+1.71** | +1.75 | +1.83 | +1.98 |
  | Lite + edge refine 0 + 2 light steps (`lite2`) | +1.38 | +1.38 | +1.47 | +1.52 |

- 1.1.3 costs about **+4.9 ms over vanilla** in the cloudy mixed view (+3.8 storm mixed) under this key; 1.1.3 did
  not add cost over 1.1.2. The work defaults cost the same as 1.1.3 (within one-run noise): the DXIL difference
  above changes no cost. The exact savers of level 1 save nothing measurable (the fetch-count model of the anatomy
  overestimated them; the kernel is not fetch-bound there, or DXC already did the work).
- **The edge refinement is the big item**: `MC_EDGE_REFINE` 2 (keep the bisection, light the missed segment with the
  sample instead of a second density + lighting call) takes 2.4 ms off cloudy mixed (-38 % of the clouds' cost, -49 %
  of the extra over vanilla). Whether it is invisible is the open question (look A/B in night 13 S1). The other 1b
  levers add nothing on top.
- Lite lands at +0.4 ms over vanilla (cloudy mixed), lite2 at vanilla's cost.
- **Storm look, pass 1** (night 13 S1, 08:15-09:50; `cloud_hdr_ab.py --set s13`: Kutna Hora `k_cumulus` spot,
  `foggy_storm_no_rain` 13 h up 40 deg / horizon 6 deg, 17 h up 25 deg, `foggy_storm` 13 h in rain, Sedlec storm,
  storm tower; OBS stills). Builds: vanilla, 1.1.2, 1.1.3, `sc1` (`MC_SCUD` 1: ragged fragments in a 500 m band
  below the storm base, near and far, 1.6x the deck's drift), `st1` (storm towers: near detail kept, +500 m relief,
  +0.25 underside shade, billow erosion 0.85), `sa1` (both).
  - 1.1.2 and 1.1.3 look the same in the storm (no flattening by 1.1.3's near-cloud values).
  - Blind sheets (5 views x 5 builds, a real storm photo of the user as reference) to a Fable subagent and agy Gemini
    4 Carbon: both rank the scud looks first ("the only one that reads as low and pressing"), Carbon sa1 in 4 of 5
    rows, Fable sc1 in 3 and sa1 in 1. Both call 1.1.3 / vanilla a flat grey sheet, and both find **a vertical
    saw-tooth comb along the lower edge of the bright horizon band in 1.1.3** (Fable: "pale band with vertical comb";
    the same in st1, much stronger: its extra relief / shade make spiky stalactites).
  - Flaws of the scud look (both): a grey haze below the deck washes out the forest and fields, a slightly regular
    blotch pattern towards the horizon, soft smears right overhead (scud sits in the low-res cloud image), a bright
    halo on backlit tree lines. Pass 2: thinner band (350 m), bigger or sparser fragments, a near fade
    (`MC_SCUD_NEAR` 1.5-2.5 km), with only the near detail + erosion part of st1 (`sb2`, `sb3`, `sc2`-`sc4`).
- **Is `MC_EDGE_REFINE` 2 visible?** Split screen in one frame (`MC_SPLIT` 1, dev only: left half today's refinement,
  right half 2; pak `spl` `7457bcca`; coarse + cells + s13 sets, 12:09-12:26). At normal size no seam; at 1:1 a faint
  vertical line at the centre of grey decks: right (er2) slightly lighter and flatter, left more billow contrast.
  Blind test (6 split + 4 unsplit stills, shuffled): the Fable subagent found the seam in 3 of the 6 split images
  (clear in `d_cloudy13_up` looking up at a cloudy deck: z 7-9 in a column-step test; faint at the horizon; one
  outline step on a fair cumulus) and none in the 4 controls; agy Carbon, full frame only, saw no difference in any.
  So er2 is not "no visible loss": it flattens grey undersides a little. It stays a choice for the user (-2.4 ms
  cloudy mixed) and a Lite lever; not in the night-13 winner.
- **Fan, day sweep** (D, section 35; 12:37-12:45, `cloud_hdr_ab.py --set fan13`: Kutna Hora `k_cumulus` spot, 8
  headings at pitch 20 for `semicloudy_clear` 10 h / `cloudy_no_rain` 11 h / `semicloudy_clear` 12 h, 4 headings at
  pitch 35; release 1.1.3): no fan of rows in the volumetric cumulus in any of the 28 views. What does converge is the
  cirrus fibre layer (fixed world direction `MC_CIRRUS_ANGLE`, by design; parallel fibres meet at a vanishing point):
  visible at 10 h toward 45-135 deg and 12 h toward 0 / 90 deg. The user's fan (2026-12-13) is a dense field of small
  cells in rows, a state this sweep did not reach. The user's real photos of 2026-12-13/14 (MoodyBot
  `notes/night13/user_weather/` 05-07) show the same thing in a real sky: stratocumulus rows converging in
  perspective. A fan as such is natural; the open point is only why it came and went within minutes in game. Not
  pursued further tonight (low priority, user 2026-12-14).
- **Storm look, pass 2** (S2, 11:10-12:25: 1.1.3, `sc2` (cover 0.25, 2 km fragments, density 1.5), `sc3` (cover 0.3, 350 m
  band, density 1.3), `sc4` (amount 0.8, cover 0.35, 2.6 km fragments, density 1.6), all with `MC_SCUD_NEAR` 1.5-2.5 km;
  `sb2` / `sb3` = sc3 / sc2 + near detail + erosion 0.85). The near fade removes the soft smears overhead (looking up the
  scud builds read like 1.1.3 again). Blind: Fable ships sc4 ("few large dark ragged bands in front of a bright tower
  band", first in 4 of 5 rows) and calls the 1.4 km fragments of sc3 / sb2 / sb3 a "leopard pattern"; Carbon ships sc3
  (first in 4 of 5 rows) and finds sc4 "milky". Both: every scud build still greys the landscape (rays to the far ground
  cross the band). The structure part (near detail + erosion) wins nothing. Pass 3: `MC_SCUD_UP` 1 (scud only on rays
  above the horizon, `smoothstep(-0.01, 0.06, dir.z)`): `sc5` = sc3 + up, `sc6` = sc4 + up.
- **Pass 3** (S3, 13:37-13:52: `sc5` = sc3 + `MC_SCUD_UP`, `sc6` = sc4 + `MC_SCUD_UP`): the landscape stays exactly as
  hazy as without `MC_SCUD_UP` (sc5 vs sc3 horizon views): the haze does not come from scud on rays to the ground. Next
  suspect: the virga lead, which with scud starts at the camera (`leadStart` 0) instead of at 2.5 km, so every ray to
  the ground marches a stretch through the band region and its averaged fog distance changes. Pass 4 (`sc7` / `sc8` =
  sc6 / sc5 values): the lead starts at the camera only on rays that can see scud (`g_McScud x g_McScudRay` > 0).
- **Pass 4** (S4, 14:27-14:42): `sc7` (sc4 values) / `sc8` (sc3 values) with the lead to the camera only on rays above
  the horizon: **the landscape is as clear and dark as in 1.1.3 again** (the haze came from the lead, not from scud).
  Final blind (6 views: 1.1.3 / sc7 / sc8, user photo as reference): Fable and Carbon both ship **sc7** ("a few large
  dark ragged fragments in front of a bright gap / tower band", "broad soft-edged dark ragged low scud ... lowers the
  ceiling without looking noisy"), first in 4 of 6 rows each; sc8 turns into a blotch / leopard pattern toward the
  horizon; 1.1.3 again "flat grey sheet with vertical saw-tooth fringes". Flaws named: fragments partly stretched into
  horizontal bands (read as stratus), looking straight up little changes, a hard horizontal haze line along the tree
  line in the Sedlec view (sc7 and sc8; the lead start switched hard at the horizon band) -> `sc9` = sc7 with the lead
  start continuous over the band (S5).
- **Cost of the storm candidates** (W2, 14:42-15:10, one launch each, one run per view): sc7 cloudy mixed +6.89 /
  sky +4.77, storm mixed +5.71 / sky +4.02; sc8 storm mixed +6.80 / sky +4.76 (1.1.3 in C1: +6.25 / +4.94 / +5.08 /
  +3.38). sc7 lies ~0.6 ms above 1.1.3 in the cloudy views too, where no scud is drawn (storm weight 0): launch spread
  (and possibly the restructured default path), so sc7's scud costs less than one run's noise; sc8 (dense, thinner
  band) about +1.1 ms in the storm on top.
- **Pass 5 = night-13 storm winner** (S5, 15:17-15:25): `sc9` = sc7 with the lead start continuous over the horizon
  band (`MC_VIRGA_NEAR0 x (1 - ray weight)`): the haze line along the Sedlec tree line is gone (tree line as in 1.1.3),
  the scud bands stay. Installed for play at the night-13 handback (`1a647bee`, dev pak). Values: `MC_SCUD` 0.8,
  `MC_SCUD_COVER` 0.35, `MC_SCUD_TILE` 2600, `MC_SCUD_DENSITY` 1.6, `MC_SCUD_NEAR` 2500, `MC_SCUD_UP` 1,
  `MC_SCUD_DEPTH` 500, `MC_SCUD_DRIFT` 0.6. Open for the user's eye: in motion (the scud drifts 1.6x the deck), at
  dawn / dusk / night, in the director's own storm chain, and whether the fragments read as torn scud or as stratus
  bands.
- **sc9 at dusk and night** (P6, 15:34-15:48, set `s13b`, `foggy_storm_no_rain`; 1.1.3 vs sc9): 19 h: the scud fragments
  catch the warm low light (pink-lit rags in front of the dark deck), a clear gain over 1.1.3's even band; 22 h: both
  equally dark, nothing odd. 06 h: the storm weather did not take in either launch (fair sky), no comparison.
- **sc9 in motion** (P7, 16:18-16:27, showcase shots `k_storm_builds` (storm builds over Ratbor, ratio 600, director
  `mw_set foggy_storm 1`) and `k_storm_tower`, OBS clips, 1.1.3 vs sc9; side by side tone-mapped in MoodyBot
  `notes/night13/showcase/sbs_*.mp4`): sc9's scud drifts as layered dark bands under the deck and keeps the landscape
  clear; 1.1.3 shows the vertical comb at the horizon band in the tower shot. No flicker or popping seen in the
  scud at these speeds. Judgement for the user.
- **sc9 in the morning** (P8, 16:48-16:56, set `s13c`, 07:30, `foggy_storm_no_rain`): with the sun behind, the scud bands
  take the warm morning light (a gain); looking toward the low sun the scud lights up strongly (forward scattering): a
  broad bright glow at the side and a bright haze over the hill line. Either drama or a veil: the first thing to tune
  if the user finds it too bright (darker scud, less sun scattering in the scud band).

## 37. The clouds glow red until 22 h: the profiles' own cloud colour; earlier end of the sunset (2026-12-19, two user shots in play, `summer_overcast_C`, Kutna Hora, build `1a647bee`; profile curves read from the level data; code in `work/` only)
- User: the sunset should end earlier. Shots at 21:35 and 21:40, looking west-north-west: orange-red cloud bodies over a
  town that is already dark (first shot: picture median 0.64 nits, p99 4.2 nits).
- **Cause**: in the weather profiles the sun intensity is 0 from 21:00 on (most profiles), but the cloud light is mostly
  a colour of its own ("Cloud shading: Sun custom color", influence 0.5-1 in the evening). It stays deep red until 22 h
  and only its multiplier fades (`summer_overcast_C`: 0.2 at 21:00, 0.03 at 21:30, 0.01 at 22:00, 0 at 22:30); from 23 h
  it is the blue moonlight. Eye adaptation lifts the faint red rest.
- Model of the shader input `shadeColorFromSun`: lerp(sun x multiplier, custom colour x multiplier, influence), sun in
  lux / 10^4. It gives 0.11-0.12 for `foggy_storm` at 19.93 h, where the debug table had read 0.121 (§1). Luminance at
  20:45 / 21:00 / 21:15 / 21:30: `summer_overcast_C` 0.096 / 0.023 / 0.011 / 0.002, `cloudy_no_rain` 0.098 / 0.045 /
  0.021 / 0.003, `semicloudy_clear_B` 0.131 / 0.060 / 0.031 / 0.004. Moonlight 0.0004-0.009: brighter than the late red,
  so brightness alone cannot separate them; red / blue does (evening mostly 2-20, moonlight below 0.65).
- **Change** (`McDuskLight`, applied once where the kernel reads the sun colour): in the evening (sun in the west) a warm
  light turns into cool dusk light of `MC_DUSK_KEEP` 0.5 x its luminance while its luminance falls from `MC_DUSK_LUM1`
  0.08 to `MC_DUSK_LUM0` 0.015. `MC_DUSK_END` 0 = old look. Earlier end = higher LUM values.
- Computed share of the red that is gone (same on both maps): up to 20:45 0 % (except storms and one shower profile);
  21:00: overcast 96-99 %, `cloudy_no_rain` 57 %, `semicloudy_clear_B` 23 %, `cloudless_sunny` 0 %; 21:15: 98-100 / 98 /
  85 / 48 %; 21:30: 98-100 % in all normal profiles except `foggy_storm_B` (72 %, hardly red there). Storms start earlier
  (`foggy_storm` 48 % at 20:30), their light is dim all day. Dawn and moonlight 0 %. Quest profiles get it too (the
  shader does not know the profile): `q_M50_desperate_defence` 87 % at 21:24.
- First build `7e9224c4` **did nothing in game**: the evening test asked for the sun at world -x (taken from §13), clouds
  stayed red until 22 h in the tour. Measured with the number view (`MC_DEBUG_VIEW` 1, Kutna Hora, `summer_overcast_C`):

  | hour | sun direction x / y / z | light luminance |
  |---|---|---|
  | 20.8 | -0.024 / 0.999 / 0.027 | 0.065 |
  | 21.2 | 0.057 / 0.998 / -0.027 | 0.011 |
  | 21.6 | 0.139 / 0.987 / -0.078 | 0.0015 |
  | 22.0 | 0.222 / 0.967 / -0.124 | 0.0003 |
  | 22.6 (moon) | -0.142 / -0.884 / 0.446 | 0.0019 |
  | 4.5 | 0.976 / -0.206 / -0.076 | 0.002 |
  | 5.0 | 0.952 / -0.306 / -0.013 | 0.021 |

  The luminances match the model above. **No season effect**: game days 54 and 91 give the same numbers.
- Fixed build `6eb47d25` (`dusk2`, evening = sun direction y above 0.2 to 0.6), checked in game (fixed camera towards the
  sun, `semicloudy_clear_B`): 20:42 and 21:00 orange, 21:12 pale mauve, 21:24 blue-grey, 21:36 dark clouds over an
  orange horizon, 22:48 moonlit without red. Dawn 4:36 and 5:00 still orange-red. At 21:24 the blue is the strongest:
  first candidate for a milder tint. The change in motion was not watched.
- User (2026-12-19, in the tour): "sunset looks good", said about `7e9224c4`, i.e. the old course of the light.
  Asked with a picture of both, the user chose the earlier end: **`6eb47d25` installed for play** (2026-12-19 16:15).
  Open for play: the change in motion, the blue at 21:24, dusk in storms. Paks and the state before:
  `notes/dusk_2026-12-19/`. Not in the patch, not in the changelog.

## 38. A hard horizontal edge in storm rain: air haze of the cloud pass in front of the landscape (2026-12-19, user in play with `sc9`; code in `work/` only)
- User: in rain there is sometimes a hard border in the middle of the screen, like fog that is cut off. Reproduced at
  `k_treeline` (13 h, `foggy_storm`, rain 1.0): pale haze over the tree line above a horizontal line, dark and clear
  trees below it. Also on the right side of the Sedlec graveyard view.
- Not the rain: `r_Rain` 0 keeps the edge, `r_VolumetricClouds` 0 removes it.
- Cause: in storms the view march gets a lead below the cloud base (virga, scud), also on rays that end on the ground or
  a tree long before the cloud layer. The vanilla run is empty there. With the lead it added the cloud pass' air haze
  (`GetAtmosphericInscattering`, camera to lead start and along the lead) on top of the scene, which has its own fog. With
  scud (§36, `MC_SCUD_UP`) the lead starts at the camera only on rays from the horizon up: near trees got the haze above
  that line and none below. `sc9`'s continuous lead start only moved the line, the §36 check missed it.
- Fix: `MC_LEAD_HAZE` 0: no air haze on rays where only the lead runs; the shafts and the scud themselves still draw.
  Checked before / after at 4 spots, 5 pictures (13 h storm): edge gone, landscape clear, sky as before. Not checked:
  other hours, motion, cost.
- Correction to that check: its camera script passed radians where the game takes degrees, so all pictures were level views along
  yaw ~0-3 deg (two of the five nearly the same one). Before / after still hold; looking down or along other headings is unchecked.
- 1.1.3 starts the lead at 2.5 km on all rays, so this horizon line should not show there; landscape beyond 2.5 km should
  get the extra haze too (from the code, not checked in game).
- Installed for play: `2326b995` (`notes/edge_2026-12-19/dusk3.pak` = `dusk2` + this fix).

## 39. The fan is the base relief repeating every 2.5 km along the world axes (2026-12-19, user snap `231208_285` with four hand-drawn lines, day 92 04:23, `foggy_drizzly_B`, build `2326b995`; fix `f8eaac89` in `work/` only)
- The snap's json holds camera direction, pitch and FOV, which section 35 lacked: pitch 25.2 deg, yaw 49.1 deg, FOV 63.1 deg.
- **The user's lines meet at world yaw 45.0 deg** (best common point on the horizon; free least-squares point 44.5 deg, 4.6 deg
  below it; single lines 37-50 deg). That is the diagonal of a grid along the world axes.
- **Not the wind**: it blows along yaw ~172 deg, so its vanishing points are at ~172 and ~-8 deg, the latter ~57 deg right of
  the view direction and outside the picture. The reprojection suspect of section 35 is out for this shot.
- Sky rectified to the cloud layer (curvature as `MC_CURVE` 40: radius 159 km), local contrast normalised, autocorrelation
  against a square grid of free angle and spacing: best angle 0 deg to the world axes. With free curvature the mean
  correlation peaks at 0.367 for a layer 3.34 km up with a period of 2.37 km; at the profile's height (4.0 km, ~3.9 km above
  the camera) 0.36 with ~2.7 km. The relief tile (2.5 km) lies between the two.
- **Which noise**: the rectified sky folded to one tile, against slices of `noise3d.dds` (R / G / B, 16 depths each, offset
  free): best is G at z 0.375, r 0.68, i.e. the slice `MC_RELIEF_TILE` reads (G, z 0.37: r 0.675). Next best other slice
  |r| 0.52; the relief slice transposed / mirrored / rotated |r| <= 0.43.
- **Cause**: the relief (section 24, since 1.1.0) is a fixed 2D slice, `float3(pc.xy / 2500, 0.37)`, so the same 2.5 km picture
  repeats along x and y; its fine octave (2.8x) repeats every 0.89 km on the same axes. Rows of equal bulges run along 0, 45
  and 90 deg and meet on the horizon.
- Why it comes and goes (from the profile data and the code, not tested in game): `reliefH = min(500 m / thickness, 0.5)`. In a thin
  layer the relief carves up to half of it and its shading covers the rest, so the relief draws the cloud:
  `foggy_drizzly_B` is 100 m thick at 4.4 h. `semicloudy_clear` (2 of the 3 states in the night-13 sweep without a fan) is
  2000 m. It also needs a view near a grid direction. ~~`summer_overcast` (600 m, section 33) too~~: no 2.5 km repeat there, see below.
- Fix candidates, offline on the noise volume (40 x 40 km, weights 0.65 / 0.35; correlation of the field with itself):

  | relief lookup | 2.5 km along the axes | diagonal | highest below 20 km |
  |---|---|---|---|
  | now | 0.73 / 0.75 | 0.67 / 0.72 | 1.00 |
  | oblique slice (z rises with x, y) | - | - | 0.77-0.80 |
  | octaves rotated 17 / 52 deg | - | - | 0.96 |
  | z + 1 x cloud mask | 0.32 / 0.31 | 0.26 / 0.31 | 0.35 |
  | z + 2 x cloud mask, rotated 17 / 52 deg, oblique 0.31 / 0.19 | -0.01 / 0.03 | -0.01 / 0.01 | 0.19 |

  (Oblique and rotated rows: highest repeat in the whole 40 km field.) The last one needs no extra lookup: the 30 km mask is
  already read for the coverage. Contrast (sd 0.140 -> 0.147) and mean gradient (0.062 -> 0.068) stay close, so the bulges
  should keep their look. Adopted for the build below.
- **Fix built** (2026-12-19, `work/Clouds.cfx`, `f8eaac89`): `MC_RELIEF_BREAK` 2.0 = the last row of the table, 0 = the old fixed
  slice. Same number of texture lookups; cost not measured. Not in the patch, not in the changelog.
- **Checked in game, old `2326b995` against new** (one launch per pak, the place of the user's snap, director off, level view along
  yaw 1 deg; mean correlation at the axis grid, layer 4 km up, spacing 2.2-3.3 km; same grid turned 10-80 deg as control):

  | state | old | new | turned grids, highest old / new |
  |---|---|---|---|
  | `foggy_drizzly_B` 4.4 h (100 m thick) | 0.102 at 2.48 km | 0.013 | 0.058 / 0.035 |
  | `foggy_drizzly_B` 7 h | 0.023 | 0.019 | 0.013 / 0.015 |
  | `summer_overcast` 7 h | 0.131 at 3.2 km | 0.129 | 0.040 / 0.043 |

  The grid is gone in the state of the user's shot. It is weaker there than in the snap (0.36) because the level view shows
  only the far sky. The other two states have no 2.5 km repeat in the old build either, so they say nothing about the fix.
- Open: `summer_overcast` repeats at ~6.4 km (0.25) and half of that in **both** builds; turned grids reach 0.21, so this is weak
  evidence. Suspect, not tested: the billow noise (`MC_SHAPE_TILE` 6.9 km). The night pattern of section 33 may be this one.
- Run: MoodyBot `notes/fan39/`; state before: `notes/relief_repeat_2026-12-19/before/`.
- **Adopted into the patch as 1.2.0 (2026-12-20)**: the values of `f8eaac89` (scud of `sc9`, dusk end, `MC_LEAD_HAZE` 0, `MC_RELIEF_BREAK` 2),
  installed for play since 2026-12-19 23:24. Check: all 10 cached variants of the 7 `clouds@*` shaders of the play install are
  DXIL-identical to the release build. The other §36 switches are in the patch at their off values. Cost of dusk, lead haze and
  relief break not measured; scud see §36 (`sc7`).

## 40. The 1.2.0 storm sky in motion: dawn, dusk, night and the director's storm blend (2026-12-21 06:00-06:05, MoodyBot night 14 X1)
OBS PQ clips at `k_fields_sky` (static, pitch 6, time ratio 200, 15 s) and `k_ratbor` (pan, ratio 600, 20 s), installed
build = 1.2.0 (`f8eaac89`), `r_VolumetricClouds` 1, Kuttenberg pool save; contact sheets in MoodyBot `notes/night14/storm/`.
- **Dawn 05:18, `foggy_storm_no_rain`**: low sun lights the torn base from below (pink-orange gaps under a grey deck),
  the scud drifts visibly; reads as a heavy dawn sky, warmer than the midday storm. No jumps, no bands.
- **Director storm blend at dusk** (`semicloudy_clear` 18:30, `mw_set foggy_storm 1` after 1 s): fair cumulus to a
  dark low deck in ~10 s of the clip, ending near black with a thin red horizon band. The sky turns in one smooth
  move; the scud shows from about the half of the blend.
- **Dusk 19:48**: purple-grey deck with the sunset band under it, the torn base lit violet; no early glow past 21 h (§37).
- **Night 22:36**: near black in the SDR sheet; to be judged on the PQ clip (night rule), nothing stands out.
- The first second of each clip is the player view before the free camera (cut it).

## 41. Lite on 1.2.0 (2026-12-21, MoodyBot night 14 X9, dev pak `4fcb0c52`, nothing measured for cost)
- 1.2.0 + the night-13 Lite list (§36). Tour stills against the installed 1.2.0 (`f8eaac89`), blind (Fable): cumulus by
  day "small" difference within the weather of the take; storm cells "small", the full build a little richer (warm rim
  light on the tree line, darker cloud bases). Test pak in MoodyBot `notes/night14/lite/`.
- Release-style build since 2026-12-22: variant `Lite` in `tools/build.py` (`dist/MoodyClouds-1.2.0-Lite.zip`, pak `337c2075`), shader
  code and values equal to `4fcb0c52`. DXIL with fog + volumetric fog 37380 bytes, 113 branches (1.2.0: 65964 / 244), the
  smallest cloud shader we have, so also a candidate against the black dots (§43). Open before a release: cost on 1.2.0,
  look in motion and in more scenes than the four tour stills, page text.

## 42. Nexus report "small flickering square black dots in the clouds" (1.2.0, "not before 1.1.3"): not reproduced (2026-12-21, MoodyBot night 14 N)
- Code: everything 1.1.3 added to the density (detail taper, near calm, fragment / puff gates, edge floor, clean edges)
  is clamped and guarded against a division by zero; the new upscale weights (`MC_UPSCALE_EDGE` / `_SKY`) are 0 =
  off in every release. No NaN source found in the diff 1.1.2 -> 1.1.3.
- Footage: a speck detector (MoodyBot `notes/night14/dots.py`: pixels below 40 % of their 9x9 median in the sky above
  the first dark silhouette, blobs up to 16 px, sampled every 0.5-1 s) on today's 1.2.0 showcase clips and the night-12
  clips (pre-release 1.1.3 code): 0-6 speck px per frame, the same in both; what it marks are tree tops at the horizon.
- In game, `k_fields_sky`, `r_VolumetricClouds` 1 / 2 / 3 (set back to 1 after; on this machine 3 is the private
  full-res patch), fair cumulus at 11 h and a second take at 15 h (the storm deck did not take: fair clouds again):
  0 / 0-2 / 2-13 px (cumulus), 0 / 0-4 / 9-25 px; at 3 the marks are horizon edges and one dark object that stays
  4.5 s and drifts smoothly with the pan (a bird or similar), no flicker in place. RTX 5070 Ti, HDR on, no upscaler
  or frame generation.
- Needed from the reporter: GPU and driver, cloud quality setting, upscaler (DLSS / FSR / XeSS) and frame
  generation, HDR on or off, other sky or shader mods (ReShade, BohemianSkies), the time of day / weather, and a
  screenshot or a short clip.

## 43. The black dots: reporter's setup and screenshots; ERVWHDO forces three cloud cvars (2026-12-21, Nexus reply to §42; nothing run in game)
- Reporter's setup: AMD Radeon RX 9070 XT (RDNA 4), driver 32.0.32031.5009, FSR on, HDR off, ERVWHDO v3.0 and
  MoodyWeather installed (reporter: "had no impact", unclear whether tested without them), daylight near Troskowitz,
  "they show always, some pixels are flickering". Cloud quality: not found in the menu, not given.
- Two 1920x1080 screenshots: black, slightly wider than tall dots (~15x8 px), on a **regular screen grid with a 48 px
  period in x and y** (rows at y = 50, 98, 146, ...), present only where the cloud layer is, nearly one per grid cell
  inside dense cloud, sometimes merged into short dashes along a row. In the landscape shot the bottom rows lie over
  the tree line where clouds are behind the trees: the dots survive the depth-aware upscale / compose.
- A screen-fixed grid points at a per-tile effect in a screen-space pass (one pixel per thread group or per block of the
  temporal / checkerboard pattern, a cloud texel that turns NaN or negative and stays black through the upscale), not at
  the world-space density or the shadow volume.
- ERVWHDO 3.0.6 (`Scripts/mods/ervwhdo.lua`, read locally from the user's backup, nothing taken) runs on every load:
  `r_VolumetricCloudsRaymarchStepNum 256`, `r_VolumetricCloudsShadowResolution 256`,
  `r_VolumetricCloudsStereoReprojection 0` (it restores the old values from its own menu). It also switches `e_SkyType`
  and many `e_svoTI_*` values. None of these settings was tested with 1.2.0 on the dev PC (here 96 / 64, §42 ran with
  those).
- Open suspects, in order: (1) the ERVWHDO cvars (testable here, no AMD needed), (2) AMD / RDNA 4 behaviour (real fp16
  for `min16float`, NaN handling of min / max / rcp differ from NVIDIA), (3) FSR's render resolution and jitter.
- Next: set the three cvars in game on 1.2.0 (fair cumulus, standing still) and look for the grid; ask the reporter
  for his resolution and FSR mode and to try `r_VolumetricCloudsShadowResolution 64` /
  `r_VolumetricCloudsRaymarchStepNum 96` in the console.
- Tested (2026-12-21 evening, the user in his running game, installed build `f8eaac89`, RTX 5070 Ti, upscaler not noted): the
  three ERVWHDO cvars typed into the console (256 / 256 / 0) give **no dots**, only a large fps drop. Suspect (1) is out
  on NVIDIA; left: AMD / RDNA 4 behaviour and FSR. The reporter's 1.1.3 had no dots on the same machine, so the cause
  is in the 1.1.3 -> 1.2.0 diff.
- Shader diff 1.1.3 -> 1.2.0 read (both built from the tagged patches on today's vanilla, 337 new lines): what runs in
  fair weather is the relief break (`MC_RELIEF_BREAK` 2, rotated relief taps shifted by the coverage mask), the column
  sample of the sky estimate (`MC_SKY_EST` 1) and the dusk light (`McDuskLight`, division guarded). Scud / virga /
  storm terms are gated by the storm weight, the `MC_OPT_*` paths are compiled out. No new uninitialised local, no
  unguarded division, log or pow, no `min16float` or group-shared data in the new code: nothing that explains a
  per-tile pixel by reading alone.
- Tested (same evening, the user in game, `f8eaac89`): FSR as upscaler on the RTX 5070 Ti gives **no dots** either.
  Left: AMD / RDNA 4 (or its new driver). Waiting for the reporter: FSR off, and 1.1.3 again on his current driver.
- Not tested here and a likely cheap fix: a stale shader cache after the update. The dev PC never runs an update with
  an old cache (the build tools remove the `clouds@*` entries of `Saved Games\kingdomcome2\shaders\cache\d3d12\` on
  every install), and the release README says nothing about the cache. First step for the reporter: delete that
  `cache` folder and reset the AMD driver shader cache (Adrenalin: Graphics, Advanced, Reset Shader Cache).
- **Reporter's tests (2026-12-22):** shader cache and driver cache cleared: dots stay. FSR off and other FSR modes: dots
  stay. **1.1.3 on the same machine and driver: no dots.** 1920x1080, FSR 4.1 Quality. So cache, FSR and a new driver
  are out; it takes the 1.2.0 shader and his AMD card together (one reporter so far).
- **The dots are one row of the thread group** (both screenshots measured, black below 45 of 255): one cloud texel is 6
  screen px (cloud image 320x180, a quarter of the 1280x720 render size), so 48 px is one 8x8 thread group of
  `RenderCloudMonolithicCS`. In the first shot all 547 bad texels lie in row 0 of their group, columns 0-7:
  177 219 29 25 24 26 20 27 (72 % in the first two). Second shot: the same row 0 (trees below the sky add stray dark
  texels). Row 0 is most likely wave lanes 0-7. No cloud formula knows the position in the group.
- DXIL (mod tools' dxcompiler, all three variants): no undefined value outside metadata and resource calls, no 16-bit
  float maths, so our source reads nothing uninitialised. **Working hypothesis, not proven:** the AMD driver miscompiles
  this very large shader (scalar registers saved into the lanes of a vector register would hit exactly the low lanes).
- Correction to the diff reading above: the column sample of the sky estimate is not new, 1.1.3 has it too. And "gated
  by the storm weight" does not clear the scud: its code is compiled in and changes the register allocation of every pixel.
- Test paks built from the 1.2.0 patch (`notes/nexus_2026-12-22/build_tests.py`,
  compiled clean, **not run in game**). Size with fog + volumetric fog; live = most SSA values alive at once, a rough
  proxy for register pressure:

  | build | change | DXIL bytes | branches | live |
  |---|---|---|---|---|
  | 1.1.3 (night-13 `old`) | | 65572 | 235 | 184 |
  | 1.2.0 | | 65964 | 244 | 191 |
  | TestA `7dc1ba4f` | `MC_EDGE_REFINE` 2 | 45460 | 150 | 177 |
  | TestB `98423dd8` | `MC_SCUD` 0 | 62220 | 233 | 189 |
  | TestC `475f41f2` | `MC_SCUD` 0, `MC_RELIEF_BREAK` 0, `MC_DUSK_END` 0, `MC_LEAD_HAZE` 1 | 60756 | 233 | ~188 |

- Reading the answer: A clean = fix candidate (smallest shader; look cost in §36: grey undersides slightly flatter).
  B clean = the scud code triggers it. B dots, C clean = relief break, dusk light or lead haze. All three with dots = the
  restructured density / light code of 1.2.0 itself.
- User decisions 2026-12-22: the in-game check moves to the night (MoodyBot `reports/night15/BRIEF_inside.md`, block C);
  after it the test paks may go up as one optional file; a Lite version may become a real file once it is ready.
  Zip for the reporter: `dist/MoodyClouds-1.2.0-AMD-test.zip`, folders Test A to Test C as above and Test D = Lite (§41).

## 44. The four AMD test paks in game, test A and Lite against 1.2.0 (2026-12-23 11:00-11:59, MoodyBot night 15 block C, RTX 5070 Ti, `r_VolumetricClouds` 1, MoodyLUT on)
- All five paks (1.2.0 `2786efde`, A `7dc1ba4f`, B `98423dd8`, C `475f41f2`, D = Lite `337c2075`) load, draw clouds in every view and
  log no shader error: fit to hand out. Whether the dots go away only the reporter's card can tell.
- **Test A (`MC_EDGE_REFINE` 2) cannot be told from 1.2.0.** 17 still views (cumulus, silver, storm tower, grey decks looking up and
  towards the horizon, overcast, showers) and 4 clip frames, three builds per row shuffled, judged before the key was opened: A was
  never the odd one out, also not on the grey undersides that looked "slightly flatter" in night 13 (§36). Median nits within 5 %,
  p99 within 3 %, tile structure within 8 % in every view. So A can become 1.2.1 for
  everybody: 45 KB instead of 66 KB of shader code, and the user's eyes on the sheets are the last check.
- **Lite is recognisable side by side**: picked as the odd one in 22 of 23 cloud rows (one undecided). Harder, cut-out edges, patchier dark undersides
  with visible lumps, warm gaps in the storm deck; brighter by up to 10 % (median, one view). Without the comparison it still reads
  as a good sky; it needs an honest line on the page ("simpler clouds"), not "looks the same".
- B and C differ from 1.2.0 in one view only (cumulus at yaw 180: structure 0.042 against 0.087), the effect of `MC_SCUD` 0.
- Black dots: none here in any of the five (speck count on the cumulus clip, 8 frames each: median 0, at most 7 px per frame, tree tops at
  the horizon as in §42), as expected on this card.

## 45. Cost of 1.2.0, test A and Lite (2026-12-23 12:18-13:15, MoodyBot night 15 block D, user's go)
`clouds_cost.py --runs 1`, refocused state, Trosky `t_castle_glade`, 13 h, RTX 5070 Ti, 2560x1440; ms per frame, clouds on minus off:

| build | cloudy mixed | cloudy sky | storm mixed | storm sky |
|---|---|---|---|---|
| vanilla | 1.21 | 1.19 | 1.08 | 1.15 |
| 1.2.0 | 6.66 | 4.53 | 5.44 | 3.65 |
| test A | 4.72 | 3.48 | 3.74 | 2.64 |
| Lite | 1.80 | 2.03 | 1.94 | 2.02 |

- **Test A saves 1.0-1.9 ms (23-31 % of the cloud pass)** for a picture that could not be told from 1.2.0 (§44): on this PC the cloudy mixed view
  goes from 16.7 to 14.7 ms per frame. With that it is the better default for everybody, whatever the reporter's card says.
- **Lite costs 0.6-0.9 ms more than the vanilla clouds**, a tenth to a third of the extra cost of 1.2.0.
- 1.2.0 costs about as much as 1.1.3 did in night 13 (6.25 / 4.94 / 5.08 / 3.38).

## 46. The user's look at test A (2026-12-23, blind picture, four sky views, phone)
- "I find it hard to see any difference. B could be a little sharper, but I think I am imagining that." B was test A in three of the four rows. So test A
  passes: candidate for 1.2.1, to be built and released on the user's word.

## 47. 1.2.1 candidate built (2026-12-23 19:03)
- `MC_EDGE_REFINE` 2 is the default in the patch now. The built shader source is byte-identical to test A of §44-46, the compiled cache differs in 9 stamp bytes. Pak `f664f859`,
  installed for the user's play test; released only after it.

## 48. "Blurrier than heck": most players see the clouds at a quarter of the resolution (2026-12-24, Nexus comment, read only)
- `sys_spec_VolumetricEffects.cfg` (menu "volumetric effects"): levels 1-4 set `r_VolumetricClouds` 2 (cloud image 1/4), **only level 5 (Experimental)
  sets 1 (1/2)**. The dev machine runs level 5, so every look here was tuned at 1/2. Nothing the game offers is sharper (section 7).
- Fits the reports: the AMD reporter's cloud image was 320x180 at 1280x720 render size = 1/4 (section 43).
- Advice for players: volumetric effects on Experimental, or `r_VolumetricClouds = 1` in `user.cfg` (only the clouds; holds until the effects level is
  changed in the menu, MoodyWeather FINDINGS 13b). It costs frame time: 0.57 ms at 1440p on an RTX 5070 Ti with an early build (MoodyBot FINDINGS
  11), not measured with 1.2.0. Open: how the look holds up at 1/4, which has never been a tuning view:
  planned for night 18 (MoodyBot `reports/night18/BRIEF_light_scouting.md`, block Q).

## 49. Release 1.2.1 (2026-12-25)
- The candidate of §47, released on the user's word. Release build pak `111c9415`: `Clouds.cfx` and `noise3d.dds` byte-identical to the candidate `f664f859`, the
  compiled cache differs in 9 stamp bytes. Only the main file; Lite is measured (§45) but has no page text yet.
- The page now shows the costs of §45 (shader of 1.2.1) instead of those of 1.1.3: +3.5 ms over vanilla on a cloudy day instead of +4.9 ms. New line on the cloud
  resolution of the *Volumetric Effects* levels (§48).
- Open at the release: whether 1.2.1 removes the black dots of §43 (it is the shader of test A there). Answer: §51.

## 50. Crisper clouds at a quarter of the resolution (2026-12-25 04:45-, night 18 Q, MoodyBot `notes/night18/`, work copy only, nothing in the patch)
- At `r_VolumetricClouds` 2 the cloud image is 427x240 for a 1707x960 render (854x480 at 1; dev view 1). `vc.cloudGenParams.w` ("upsampling scale" in the vanilla source) reads
  0 in both; the ratio is `vc.fullScreenSize.x * vc.screenSize.z` (4.0 / 2.0). `r_VolumetricCloudsRaymarchStepNum` 100 still arrives as 96.
- The blend pass scales the image up with four bilinear taps: that is the blur the players see.
- New switches in `work/Clouds.cfx`, all without effect at half resolution: `MC_Q_UP` (4x4 cubic instead of bilinear for open sky, held within the four texels around the pixel + `MC_Q_RING`;
  from 2 on an edge-directed filter after FSR 1), `MC_Q_HIST` (cubic read of the history), `MC_Q_EDGE`, `MC_Q_DETAIL` (factors for the march). Pixels with a tree in the 4x4 texels
  keep the old path. Dev: `MC_Q_DIAL` takes the variant from the millimetre digit of the camera height, so a free camera shows every variant on one sky.
- First round, 6 skies, lossless OBS shots, edge sharpness / high-pass energy against the quarter picture right before and after: **half resolution 1.05 / 1.07**; cubic 0.5 1.01, 0.75 1.07,
  **cubic 1 1.33 / 1.17**; edge x0.5 0.99, detail x0.5 1.00, x1.6 1.02 (the march alone does nothing visible); cubic 1 + edge 0.4 + detail 0.6 **1.36 / 1.21**. No rims at tree lines.
  Cubic 1 leaves a fine staircase on slanted edges at 3x zoom: hence the edge-directed filter (second round).
- Second round (05:34-05:55): **`MC_Q_HIST` freezes the clouds** (mean change between start pictures 4 s apart 0.07 instead of 2.6-4.8; why is open): dropped. It makes a test bench,
  though: every upscale variant on exactly the same cloud. There: cubic 1 1.15 / 1.26, cubic 0.85 1.08 / 1.19, **edge-directed 1.30 / 1.53** with smooth slanted edges, but with a
  dotted dark blue seam in the sky along the edge (overshoot, `MC_Q_RING` 0.15). Third round: no overshoot.
- Third round (06:06-06:22, the frozen picture as test pattern, 6 views; edge high pass against bilinear / share of edge pixels brighter or darker than everything within 3 px):
  cubic 1 without overshoot 1.22 / 1.3 %, edge-directed without overshoot 1.37 / 1.0 %, **the same with more smoothing along the edge (`MC_Q_ALONG` 0.7) 1.30 / 0.5 %**, with a range from
  all 16 texels 1.24 / 0.3 %. ~~Candidate~~ `MC_Q_UP` 2, `MC_Q_RING` 0, `MC_Q_ALONG` 0.7: slanted edges smooth, no seam **on the frozen picture; it does nothing on live clouds, see the fourth round**.
  (The "frozen" cloud image turned out to be an old view through a window: with the cubic read the history is never replaced. Never use `MC_Q_HIST`.)
- Vanilla for comparison (8 skies): half against quarter 0.94 / 1.02, soft at both; MoodyClouds at a quarter is crisper than vanilla at half.
- **Fourth round, live clouds, 8 skies (08:50-09:05): without overshoot no variant does anything** (edge sharpness / high-pass energy: cubic 1 1.00 / 1.00, edge-directed 1.00 / 1.00, wide range 1.00 / 1.00;
  half resolution 1.04 / 1.08, one sky 1.39). Why: the edges in the quarter image itself are soft, a ramp over several texels, and any filter that stays inside the range of the texels draws
  the same ramp as the bilinear one. The frozen test picture had hard texel edges, so it flattered the filters. **The gain of the first round (cubic 1.31 / 1.13, `MC_Q_RING` 0.15) was the
  overshoot**, i.e. sharpening with a faint rim. Lesson: judge an upscale on live clouds, never on the frozen picture.

## 51. The black dots on AMD are gone with 1.2.1 (2026-12-25, Nexus reply of the reporter)
- "You fixed it! No dots anymore!" Same reporter as in §43 (RX 9070 XT). So `MC_EDGE_REFINE` 2 alone is enough; tests B to D are not needed for this.
- What it shows: the dots hung on the exact edge refinement (`MC_EDGE_REFINE` 1, second density lookup and light march) together with the rest of 1.2.0. 1.1.3 had the same
  refinement and no dots, so neither part alone explains them. It fits the driver hypothesis of §43 (very large shader) but does not prove it. One card, one player.
- For later builds: keep `MC_EDGE_REFINE` 2. DXIL with fog + volumetric fog was 65964 bytes / 244 branches with dots (1.2.0), 45460 / 150 without (1.2.1), but also 65572 / 235
  without (1.1.3): size alone is no safe limit. A build that grows back towards 1.2.0 needs a test on an AMD card before its release.

## 52. "The veil gets darker the higher I look" is the eye adaptation, not the clouds (2026-12-25 15:20, user report, two F10 shots, HDR files measured offline)
- Shots 9.5 s apart from one spot in Kuttenberg, `cloudy_no_rain_C` 11.7 h, camera pitch 33° and 77°, same yaw. MoodyClouds pak `f664f859`, `r_HDREyeAdaptationMode` 1.
- The veil is the high layer (`McHighLayer`: cirrus / cirrocumulus), not virga: virga runs only in storms (`mcStorm` > 0; 0 on 2000 m thick layers, §30).
- Every pixel mapped to its world direction, then the same direction compared in both shots. Clear sky with veil, 83000 px at 1280x720: **the 77° shot shows
  0.595 of the nits of the 33° shot (p10 / p90 0.584 / 0.636), and the same factor at every elevation from 44° to 64°** (0.607 to 0.594). Within one shot the sky does not get darker upwards
  (33° shot: 159 nits at 42-50°, 191 at 50-66°).
- A wooden gable in both shots, which no cloud shader touches, drops too: 7.1 -> 3.1 nits (0.44) away from the sky. Next to the bright roof edge it does not (0.91 to 1.25): glow of the
  sky behind it, stronger with the sky filling the picture.
- So the whole picture gets darker as bright sky and clouds fill the view. The blue drops most (R 0.67, G 0.60, B 0.52), which also turns the sky from blue to grey-teal: the "darker" look is
  partly a loss of colour.
- `McHighLayer` has no term that depends on where the camera points, only on the ray direction. `MC_HIGH_BRIGHT` would be the wrong knob: it would lift the veil at every pitch.
- Levers in the game: `wh_r_ExposureBias` shifts everything, `r_HDREyeAdaptationSpeed` only the speed; no cvar for an upper limit was found in the DLL (only `wh_e_HDREyeAdaptationEVMin`).
  The shader clamps the EV (`imageLib.cfi`, `ComputeExposure`), so a limit would be a post-process shader patch.
- Best place for a limit (read in the vanilla source, not built): the first metering pass, `HDRPostProcess.cfx` `HDRSampleLumInitialPS`. It divides luminance by the GBuffer albedo and counts the sky as
  albedo 0.2 everywhere in the picture (no centre weight, it is commented out). A higher value there darkens less, but also lifts every flat outdoor view with sky in it; so it would have to rise only
  with the camera pitch or the share of sky. All users of the exposure read this one 1x1 result. MoodyRain does too, but its drops are a fixed share of that
  illuminance (`MR_LIGHT_MODE` 1, `MR_ADD_UNIT` 1), so they should keep their brightness on screen (from the code, not seen in game). Test planned: MoodyBot night 19, block E.
  Only one pak can own `HDRPostProcess.cfx`: MoodyLUT's shader step (its PLAN, phase 4) and the lit storm clouds (§6) want the same file.
- **MoodyLight checked, not involved**: its engine pak is off (`kcd.log`: only MoodyRain and MoodyClouds are opened). Its Lua mod 0.2.0 sets four cvars and no exposure value:
  `e_svoTI_PropagationBooster` 1.2, `wh_e_ReflexLightDiffuseMultiplier` x2, `r_3PLAverageIlluminanceAttenuationMin` 0.01 (all three everywhere, so the same in both shots) and
  `e_svoTI_SSAOAmount` x0.8 inside rooms only. Inside / outside comes from rays around the camera position, not from the view direction; last change "outside" 27 s before the first shot.
  No installed mod under `Mods/` names an exposure cvar or profile variable (136 paks searched; 4 text paks not readable), `user.cfg` neither.
- How strong the same drop is with vanilla clouds: §53.
- **Another mod for the same symptom** (Nexus 4238 "Limited Eye Adaptation" 1.5.3, code read 2026-12-25, not run): Lua, no shader. On its hotkey it sets `r_HDREyeAdaptationSpeed` and
  `r_HDRRangeAdaptationSpeed` to 0 between 8:00 and 20:30 and raises `wh_e_HDREyeAdaptationEVMin` to 11.25. Speed 0 stops the adaptation (`HDRCalculateAdaptedLumPS`: previous + difference x factor), so
  the exposure stays at the value of that moment, whatever comes next: rooms, storms, the evening. It has no check for rooms. A limit for looking up only still needs the metering pass.
  Its "vanilla" value for `wh_e_HDREyeAdaptationEVMin` is 6.5, set at every start, also while switched off; the game's own is 0 = disabled (MoodyBot night 18, `start_values.json`). Effect of 6.5 not measured.

## 53. Looking up with our clouds, with the game's, and a first cure (2026-12-26 04:17-09:00, night 19 E, MoodyBot `experiments/sky_pitch.py`)
Same sky directions in nits at five camera pitches, up and down again, from the place of §52 (Kuttenberg, 11.7 h, `cloudy_no_rain_C`, 20 s per pitch, one PQ recording), pitch 0 = 1. **Only rows with the same sky may be compared**:
right after a launch the place has a closed grey deck, five minutes later broken bright cumulus (checked on the pictures).

| sky | build | 15 | 33 | 55 | 77 | 55 | 33 | 15 | 0 | 33 -> 77 |
|---|---|---|---|---|---|---|---|---|---|---|
| grey deck | the game's clouds (our pak out) | 0.96 | 0.82 | 0.64 | 0.56 | 0.63 | 0.82 | 1.03 | 1.14 | 0.68 |
| grey deck | ours, control build | 0.98 | 0.77 | 0.60 | 0.52 | 0.59 | 0.81 | 1.07 | 1.21 | 0.68 |
| grey deck | ours + cure (twice) | 0.96, 0.97 | 0.75, 0.76 | 0.69, 0.70 | 0.70, 0.70 | 0.68, 0.69 | 0.78, 0.79 | 1.03, 1.05 | 1.17, 1.18 | **0.93, 0.92** |
| cumulus | ours, control build | 0.84 | 0.64 | 0.42 | 0.34 | 0.41 | 0.60 | 0.81 | 0.82 | 0.53 |
| cumulus | ours + cure | 0.83 | 0.64 | 0.50 | 0.48 | 0.50 | 0.60 | 0.81 | 0.83 | **0.75** |
| other cumulus | ours 1.2.1 as installed | 0.90 | 0.71 | 0.50 | 0.41 | 0.50 | 0.69 | 0.90 | 1.01 | 0.58 |
| other cumulus | ours, both adaptation speeds 0 | 1.03 | 1.04 | 1.04 | 1.04 | 1.04 | 1.04 | 1.02 | 0.98 | 1.00 |
| none, `cloudless_sunny` | the game's clouds | 1.01 | 1.01 | 1.01 | 1.01 | 1.01 | 1.01 | 1.01 | 1.00 | 1.00 |

- **Proven: it is the eye adaptation, all of it.** Frozen, the sky keeps its nits at every pitch. The method gives 0.595 for the user's own pair of §52.
- **Our clouds are not at fault**: under the same deck the game's own clouds dim just as much (0.68 and 0.68). Bright cumulus dim more than a grey deck.
- **A cloudless sky does not dim at all**: the exposure stands at its limit there from the start.
- **A cure by shader works in a prototype** (never released, MoodyBot `notes/night19/skyexp`, pak `e04`): the metering pass counts the sky as albedo 0.2; it now counts it as up to 0.4 the more of the picture is sky (0.2 up to half the
  picture, smooth from there on). At 77 degrees the sky is x1.35-1.41 brighter than without it, at 0-33 degrees it is the same picture.
- **Other weather and hours** (camera up 45-70 degrees, cure against control, houses in the picture as the measure because the clouds differed): noon with the sun in view x0.95, cumulus at 70 degrees x1.05, storm with rain x1.04, dawn x1.04,
  dusk x1.33, moon night x1.05, cloudy night x1.31. So there it does nothing or a little, nothing gets burnt out (share above 500 nits not higher). Level views of a meadow and of fields x1.00.
- **Traps**: the pass gets no per-view constants. A build that reads `CV_CameraFrontVector` compiles, but the metering then does not run at all and the exposure stands still, which looks like a perfect cure
  (control and full dial both 1.03-1.07). So the share of sky is counted on a 10 x 6 grid in the GBuffer. And a first comparison (0.93 against 0.60) was wrong because the skies differed: a control build under the same sky belongs into every run.
- **User in the game (2026-12-26, compare tour, grey sky at noon and dusk): no change seen while looking up, exactly as wanted.** It goes into MoodyLight 0.3, not into this mod.
- Not measured: a slow pan (pumping; the user saw none), drops of MoodyRain at a steep pitch, tree crowns (the place did not answer the bridge). No live switch is possible in this pass, so a compare tour needs one start per version.
