# MoodyClouds — Plan

Volumetric cloud overhaul for *Kingdom Come: Deliverance II* (PC, CryEngine / D3D12): a reworked `Clouds.cfx` shipped as an engine pak, part of the Moody suite next to **MoodyRain** (rain shader), **MoodyWeather** (weather director) and **MoodyLab** (probe + MoodyBench).

Goal in one line: **the most beautiful clouds KCD2 has seen** — crisp, sunlit cumulus on fair days, a heavy low deck on grey days, dark towering storm cells that the director's `brewing → storm → passing` chain can be seen arriving and leaving. **Look comes first; the mod may cost frame time** (decision 2026-12-02). Performance work only keeps the cost reasonable and the image stable, it does not gate features.

Sources used for this plan: MoodyRain `CLAUDE.md` + `CHANGELOG.md`, MoodyWeather `CLAUDE.md`, `docs/PLAN.md`, `docs/FINDINGS.md` (§ numbers below refer to it), MoodyLab `CLAUDE.md` / `README.md`, the local prototype `<game>\MoodyClouds_proto\` and the vanilla `Clouds.cfx` from the KCD2 Mod Tools.

---

## 1. What we already know

### 1.1 Delivery (from MoodyRain, proven)
- Engine pak `Engine\MoodyClouds.pak`, one line `engine\MoodyClouds.pak` in `Data\pak.cfg` after `engine\shadersbin.pak`. `Mods\` paks cannot override engine files.
- Pak = `Shaders/HWScripts/CryFX/Clouds.cfx` (patched) + `Shaders/Cache/D3D12/clouds.cfxb` (ShaderCacheGen). For `PostEffectsGame` a pak without the cfxb showed vanilla; every look change needs a ShaderCacheGen build.
- ShaderCacheGen pitfalls: `#define X v // comment` crashes it (comments on their own line); dxc runs with `-Werror`; errors still produce a cfxb (check the log for both error formats). The clouds shader list has **16 `clouds@` entries** (prototype `build_clouds.py`).
- Repo rule: no Warhorse source. The change lives in a patch JSON (positions + SHA-256 of vanilla + our lines), built by `make_patch.py`. No installer scripts in the zip (Nexus flagged MoodyRain 1.0.1).
- **Open contradiction worth a spike (S2)**: BohemianSkies ships 16-byte *stub* binaries and the game compiles its cloud shaders into the user cache (`Saved Games\kingdomcome2\shaders\cache\d3d12`). MoodyRain saw no runtime compile for `PostEffectsGame`. If stubs trigger a runtime compile for `Clouds`, the dev loop gets much faster (no ShaderCacheGen per tweak).

### 1.2 Vanilla `Clouds.cfx` (CryEngine 5 volumetric clouds + Warhorse "[WH]LH" density)
- Passes: `CloudShadowGen`, `ComputeCloudMap`, `InjectCloudDensityAndShadow` (3D density + shadow volume), `RenderCloud` (froxel path) **or** `RenderCloud_Monolithic` (per-pixel raymarch, 8×8 groups), `ReprojectClouds` (temporal), `CloudsBlend` (upscale to full res), `DensityReadback`.
- Density `GetCloudDensity`: 2D Voronoi mask (`VolCloudMaskTex`, tiles every 30 km) minus `1 - cloudiness`, 2D param map (`VolCloudParamTex`: local cloudiness, edge threshold, turbulence, base/height ratio), a two-segment vertical profile, 3 octaves of a turbulent edge noise, `smoothstep` around the edge, `maxDensity 0.012`. **No** shape/detail erosion, no height-dependent erosion, no curl distortion, no cloud type by altitude.
- Light `AccumulateRadiance`: precomputed sun shadow volume or a 6-step light march, Mie phase LUT (`cloud_mie_phase_function.dds`) + Schlick low-order lobe, isotropic high-order / sky / ground terms, multi-scatter as "preservation" lerp, **powder applied to every term** (sky and ground light too → dark rims all around), energy-conserving step integration.
- Disabled in vanilla: `ENABLE_CIRRUS_CLOUD_LAYER` (alto/cirrus plane), atmospheric Mie / transmittance on clouds. Atmosphere in front of clouds: only 4 steps.
- **`DensityReadbackCS` samples the injected 3D density at one point and the CPU reads it back.** Findings §11: *rain follows the cloud field over the player*. → Changing the density that reaches `InjectCloudDensityAndShadow` very likely changes **gameplay rain and lightning** (`wh_env_LocalCloudinessPeak`, `wh_env_CloudDensitySaturationValue`). Hard rule: the macro density (coverage, mean per column) stays vanilla-compatible in the inject path; erosion and detail are visual only. Spike S4 verifies.
- Quality cvars the user owns: `r_VolumetricClouds`, `r_VolumetricCloudsRaymarchStepNum` (vanilla shader reads it as `cloudRaymarchParams.z`), `r_VolumetricCloudsShadowResolution`, the volumetric-effects menu (sets `r_VolumetricClouds` 1 → 2 when changed, §13b). MoodyClouds never writes them (suite rule, MoodyWeather `CLAUDE.md` §3.2).

### 1.3 Weather and light inputs (from MoodyWeather / MoodyRain findings)
- Cloud look per weather comes from the TOD profile variables (global cloudiness, altitude, thickness, turbulence, softness, scattering, cloud wind…, §5). Curves are almost flat over the day (§7): **time-of-day character must come from lighting, not from the profile**.
- Global cloudiness per profile (§7): clear 0–0.08, fair 0.23–0.42, cloudy 0.6–0.7, overcast 0.48–0.85, showers 0.63–0.7, mist/fogday 0.35–0.7, storm 0.76–0.9. Rain probability, wind velocity 0.2–5.7 → usable to tell cloud *types* apart in the shader (only cloudiness and the cbuffer reach the shader, not the profile name).
- The director blends without `RebuildClouds`: new clouds **drift in** with the wind (§1b), which is the wanted look, but storms "could be denser on arrival" (§8). A rebuild is visible outdoors (§10: light jump at night), so the director only rebuilds indoors (§11). MoodyClouds must make drift-in look good and must not make rebuild pops worse.
- Rain light (MoodyRain): in rain `CV_SunColor` ≈ 0.002, `CV_SkyColor` / `CV_FogColor` = 0. BohemianSkies needed a minimum sky light (`SC_MIN_SKY_LIGHT 1.5`) because `foggy_storm` with sky light 0 left **black cloud patches**. → Storm clouds need an ambient floor that does not depend on the profile's sky light being > 0.
- Rain intensity is not in the cloud cbuffer; `p1.y = 8 × rain intensity` is a `SceneRain` value only (§17).

### 1.4 Performance baseline (prototype, local)
- Local install runs BohemianSkies at 96 steps, `ShadowResolution 64`, volumetric effects 1/2 res. `MoodyBench` watch lines on the test spot: **19.5 ms → 35 ms** frame time with clouds in view (pitch ≈ 0, dawn, rain 0.14).
- Prototype `make_adaptive.py`: coarse-to-fine raymarch in the monolithic kernel (16×16 blocks, 4× → 2× → full res where neighbours differ in alpha / luminance / depth), runtime switch through `r_VolumetricCloudsRaymarchStepNum % 4`. Built on the BohemianSkies file. **No A/B result was logged yet** (`mb_start` never produced a `RESULT` line).
- History: the performance track started because ERVWHDO forced `r_VolumetricCloudsRaymarchStepNum 256` on every load (MoodyWeather `CLAUDE.md` §3.2). With ERVWHDO gone, the repo no longer waits for a proven FPS gain: MoodyClouds is a **look mod**. The adaptive kernel stays an option to buy back cost for more expensive lighting.
- BohemianSkies is the visual bar the user already plays with (shape/detail erosion, AO, alto + cirrus, history clip, sharp upscale). It is third-party: **reference for the look only, nothing of its code, defines or its noise texture is reused** (suite copyright rule). MoodyClouds is written on vanilla, and the adaptive kernel (our own code) is re-targeted to vanilla.

---

## 2. Look targets ("sexy" made concrete)

Each target is checked with fixed screenshot tours (see 4.3) against vanilla and against the BohemianSkies reference.

| # | Target | Means in the shader |
|---|---|---|
| L1 | **Readable cloud bodies**: cauliflower tops, flat dark bases, wispy edges | Shape erosion with a low-frequency Perlin-Worley 3D noise, detail erosion with Worley 3D, height-dependent erosion (tops billowy, bases flat and dense), curl-noise distortion of the detail lookup near edges |
| L2 | **Cloud types by weather** | Height profile chosen from cloudiness + thickness: stratus (thin, flat) on mist / fogday / overcast, cumulus on fair / cloudy, towering cumulonimbus with an anvil when cloudiness ≥ ~0.75 and thickness is high (storm, brewing) |
| L3 | **Sunlight that glows** | Dual-lobe HG phase (strong forward lobe = silver lining, weak back lobe), octave multi-scattering (attenuated extinction + flattened phase per octave) instead of the "preservation" lerp, powder only on the sun term |
| L4 | **Volume, not flat cards** | Height-graded ambient (bottom darker, top lit by sky), cheap AO along the up direction, ground bounce tinted from below |
| L5 | **Distance and scale** | Aerial perspective: far clouds take sky / fog colour by distance, horizon haze matching the volumetric fog; no hard cut at the max march distance |
| L6 | **Storms that look dangerous** | Dark, dense bases with an ambient floor (no black patches), lighter anvil tops, optional rain shafts (virga) below dense cores when cloudiness is high |
| L7 | **High layers** | Our own procedural alto(cumulus) and cirrus planes, driven by cloudiness (fair → cirrus streaks, cloudy → altocumulus fields), lit with the same phase |
| L8 | **Calm motion** | Wind-driven drift, slow evolution of the detail noise, wind shear tilting tall clouds; no boiling, no ghosting trails |
| L9 | **Night and twilight** | Moonlit clouds with a cool tint, warm sunset undersides, no light jump at dusk |

Non-goals: changing which weather happens (MoodyWeather), colour grading (MoodyLUT), rain drops (MoodyRain), touching quality cvars.

---

## 3. Phases

### Phase 0 — Spikes
Run with the MoodyLab tools; results go into `docs/FINDINGS.md` with numbers.
Status (2026-12-02): **S3 ✅** only the monolithic kernel runs (findings §1). **S2 dropped**: a real cfxb builds in ~10 s (findings §2). S5 first two points ✅ (findings §3), full tour pending. S6 in progress (findings §4: one path-bound volume compiles, two collide). S1, S4, S7 open.

Phase 2 status (2026-12-02): coverage matches vanilla per weather after three split-screen rounds (findings §5); shapes approved by the user ("sieht jetzt schon echt geil aus"). Still open in Phase 2: detail visibility at 1/3 resolution, wind shear, drift-in check. Earlier: first shape build (`MC_SHAPE 1`, own 128³ noise volume, billow + detail erosion, flat bases, rounded heads, storm towers with anvils, detail LOD by distance) installed for the first in-game look; `MC_SHAPE 0` = vanilla density for A/B.

- **S1 Adaptive A/B (optional, no longer a gate).** Install `Shaders_BohemianSkies.switch.pak` (or re-target to vanilla first, see Phase 1), stand still at 3 spots (open field, forest edge, village) × 3 weathers (fair, cloudy, storm), `mb_start 8 6`. Record paired median deltas. Also `mb_ab r_VolumetricClouds 0 1` to get the total cloud cost at the user's settings.
  - Gain ≥ 10 % of the cloud cost without visible artefacts in debug tint → adaptive goes into MoodyClouds (Phase 4) and pays for richer lighting. Otherwise drop it.
- **S2 Stub cfxb runtime compile.** Pak with patched `Clouds.cfx` + 16-byte stubs (as BohemianSkies does): does the game compile it into the user cache and use it? If yes, the dev loop is "edit cfx → repak → restart" without ShaderCacheGen; the release still ships a real cfxb (no first-start hitch). Check whether a loose `.cfi` include is then re-read on start (would make tuning instant).
- **S3 Which path runs.** Debug tint per technique (monolithic vs froxel `RenderCloud`) at `r_VolumetricClouds` 1 and 2 and each volumetric-effects menu level. Every look change must land in the path(s) that actually run; if both run depending on settings, keep both in sync or route both through shared functions.
- **S4 Density readback = gameplay.** Dev build that scales the *inject* density by 0.5 under `foggy_storm` + rebuild: does `GetRainIntensity()` (`mwp_watch`) or lightning change vs vanilla? Expected yes → confirms rule 1.2 (macro density untouched in the inject path).
- **S5 cbuffer readout per weather.** Debug view (MoodyRain style: values as bars / digits in the top-left of the cloud output) for `cloudGenParams` (altitude, thickness, cloudiness), `cloudShapeParams`, `densityParams`, `shadeColorFromSun`, `skylightRayleighInScatter`, `sunScatteringParams`, `multiScatteringParams`, `cloudRaymarchParams`, `vfTimeParams`, wind/anim params. Tour: every director group (clear … storm, fogday) at 07 / 12 / 19 / 23 h (`mwp_set <profile> 0 1 1`, `Calendar.SetWorldTime`). Output: a table like findings §7, but of shader inputs. This is the data L2 / L6 / L9 are tuned against.
- **S6 Own textures by path.** Bind a Texture3D declared with a path string (vanilla does it for `cloud_mie_phase_function.dds`, `"%ENGINE%/EngineAssets/..."`) to our own `EngineAssets/Textures/moodyclouds_*.dds` in the pak. Check 3D DDS formats that load (R8 / BC4, mip chain).
- **S7 Readback of time and frame data.** Is there a stable time value for noise evolution (`vfTimeParams`, `cloudNoiseParams.w` frame count) that does not jump on save load or time skip (§1c: skip runs at ratio 43–101)?

### Phase 1 — Repo, pipeline, tooling
- `CLAUDE.md` (MoodyRain template: pseudonymous `BaCheetah`, copyright rule, how the mod works, build, releases), `README.md`, `VERSION`, `CHANGELOG.md`, `.gitignore` (`dist/`, `extract/`, `notes/`, `CLAUDE.local.md`), `CLAUDE.local.md` with `<game>` / `<KCD2Mod>`.
- `tools/make_patch.py`: MoodyRain's version only supports one anchor block. Clouds touches density, lighting, several kernels → **multi-hunk patch**: ops keyed by line index in the whole vanilla file (still no vanilla text, SHA-256 pinned), with a context hash per hunk so a game patch reports *which* hunk moved.
- `tools/build.py` (release) and `tools/build_dev.py` (dev pak with `MoodyCloudsTuning.cfi` + its `.cfib`) adapted from MoodyRain: 16 `clouds@` shader list entries, swap `system.cfg`, restore the vanilla cfx in the mod tools after every compile, error scan.
- Tuning block `// MoodyClouds: tuning begin … end` with `#define MC_*` values; `tools/tuner.py` reused (sliders, `RANGES`, `HELP`, Build & Install, Adopt & install release). Shared code between MoodyRain and MoodyClouds tools: copy first, consider a shared module in MoodyLab once both are stable.
- Install toggle for testing: BohemianSkies and MoodyClouds both override `Clouds.cfx` → a dev command that swaps the `pak.cfg` line (`vanilla | bohemian | moodyclouds`), refusing while the game runs. Screenshot A/B needs all three.
- `MC_DEBUG_VIEW` (dev only, 0 in release): 1 = value rows (S5), 2 = step-count heatmap, 3 = adaptive tint, 4 = density / light terms split.
- Own noise generator `tools/make_noise.py` (standard library + optional numpy): tileable Perlin-Worley 128³ (shape), Worley 32³ (detail), curl 2D 128², written as DDS. Our own asset, generated at build time (not committed as binary).
- Re-target `make_adaptive.py` to vanilla `Clouds.cfx` (the kernel split into `SC_CloudPixel` + coarse-to-fine driver is our code; only the anchors change).

### Phase 2 — Shape (L1, L2, L8)
Order: get one fair-weather cumulus field right before touching storms.
1. Keep the vanilla macro coverage (`VolCloudMaskTex`, param map, cloudiness) as the *envelope*; erode it with shape noise, then detail noise. Erosion only removes density at edges, so the column mean the readback sees stays close to vanilla (verify with S4 setup: rain under storms within ±10 %). If the inject pass must stay exactly vanilla, apply erosion only in the render kernels.
2. Height gradient per cloud type, blended continuously from cloudiness / thickness / turbulence (no switch → no pop during a director blend). Anvil: widen coverage near the top for cloudiness ≥ ~0.75, shear along the wind direction.
3. Height-dependent erosion: detail inverted (wispy) near bases → billowy near tops; flat sharp bases at the layer bottom.
4. Curl distortion of the detail lookup, scaled by turbulence.
5. Detail LOD by distance (fade detail and drop to the shape noise only beyond a few km) — this is also the main cost saver.
6. Motion: drift with the profile wind, detail evolves slowly (S7 time source), shear proportional to height.
7. **Drift-in arrival** (findings §8): no shader trick can know the target profile; check whether the faster/denser look of incoming storm cells comes for free from L2 (cloudiness rises during the blend → types change in place). If not, a weather-module task for MoodyWeather (longer `brewing`), not a shader hack.

Check: screenshot tour, fair / cloudy / overcast at noon, compared to vanilla and BohemianSkies. User verdict per weather.

### Phase 3 — Light (L3, L4, L6, L9)
Status 2026-12-02: items 1–4 are in (two octaves on top of the vanilla terms; the vanilla powder stays on the vanilla light because storm profiles get their darkness from it). Item 5 is a small `MC_SKY_FLOOR` for now. A/B in findings §5d.
- Item 6 is in: 6 near steps over 1.5 km plus one long step to 6 km, about 8 density samples instead of vanilla's 6.
- Item 7 is checked: storm tour from dusk to dawn, no light jumps, the dawn glow is fixed (findings §5e).
- Item 8: vanilla already fogs the clouds with the terrain's volumetric fog at their averaged distance (`ENABLE_AVERAGED_DISTANCE_FOG`, kernel end), so nothing is needed unless the tour shows a mismatch.

1. Dual-lobe HG with a tuned forward lobe; keep the vanilla Mie LUT as an option (A/B in the tuner).
2. Multi-scattering octaves (3 octaves: extinction ×a^n, scattering ×b^n, phase g ×c^n) replacing the preservation lerp.
3. Powder on the sun term only; ambient terms without powder (removes vanilla's dark rims).
4. Height-graded sky ambient + ground bounce; cheap 2–3 tap upward AO.
5. **Ambient floor for storms and rain** (S5 data): when sky light is ~0 (foggy_storm), derive ambient from the fog / volumetric fog colour already in the cbuffer (`vfColGrad*`, `vfScatteringColor`) instead of a hard constant, so bases are dark grey, never black.
6. Sun light march: short steps near the sample + one long step (catches self-shadowing of towers); reuse the precomputed shadow volume when the light march is off.
7. Twilight and night: sun colour from `shadeColorFromSun`, warm undersides at low sun, moon / night sky as the ambient source; check 18–22 h and 04–07 h for light jumps (MoodyWeather §10 saw one at a rebuild).
8. Aerial perspective (L5): more than 4 atmosphere steps only if cheap; otherwise blend by distance toward the fog colour that `VolumetricFog` uses, so clouds sit inside the same haze as the terrain.

Check: sunrise, noon, sunset, night, storm, against the sun and away from it.

### Phase 4 — Performance and temporal stability
Status 2026-12-02: short bench done (findings §6b).
- Fair weather costs +3.1 ms over vanilla, storms +0.5 ms, at "experimental" in 2560×1440 on the user's setup (DLSS).
- Decision: **look first**. No cost cuts now, and the numbers go into the README.
- A lighter variant for smaller PCs may follow later (first lever: light-march samples without the fine detail).
- Temporal check: a pan without flicker or ghosting (findings §5h).

- Budget: **look first**. MoodyClouds may cost clearly more than vanilla; the numbers are measured and published in the README (cost per spot at the user's settings) so players can choose. Cost that buys nothing visible is removed.
- The shader may spend more work internally (own step multipliers, light-march steps, detail octaves as `MC_*` values); it still never writes a quality cvar. Measured with `mb_ab` (A = vanilla pak, B = MoodyClouds is not switchable at runtime → use a dev `MC_*` feature mask read from a spare cbuffer field only in dev builds, or compare paired runs across restarts with `mb_watch` at fixed spots).
- Levers: detail LOD by distance, early exit at transmittance < 0.01, step size growing with distance, empty-space skipping on the coverage map, light-march steps cut for far samples, adaptive coarse-to-fine (if S1 passed).
- Step count follows the user's `r_VolumetricCloudsRaymarchStepNum` (quality cvar = user's choice); MoodyClouds only distributes those steps better. The prototype's `% 4` mode switch is dev-only and never in a release.
- Temporal: blue-noise / interleaved jitter (vanilla already offers both), reprojection with neighbourhood clamping against ghosting on fast drift, sharper upscale on edges against the sky. Check: turning the camera fast, galloping, a time skip (ratio up to 101).

### Phase 5 — High layers and extras (L7, L6)
Status 2026-12-02: a first high layer is in (`MC_HIGH*`, `MC_CIRRUS*`, `MC_ALTO*`): a thin shell at 9 km or more, cirrus fibres on fair days, cirrocumulus cells on cloudy ones, hidden under overcast, lit with the main clouds' light. Checked in game, no flicker (findings §5f). Virga is in (`MC_VIRGA*`, user verdict good). Ground shadows probably follow our shape already (findings §5g). S8 closed: neither `Clouds.cfx` nor the fog lightning pass can see the other's data without engine code. The clouds brighten with the flash through the diffuse sky light (findings §6).

- Alto and cirrus as procedural 2D layers (own noise; vanilla's disabled cirrus path needs `PlaneClouds*` textures that may not be bound — S3/S6 tell). Presence from cloudiness: cirrus on clear/fair, altocumulus on cloudy, hidden under overcast.
- Virga / rain shafts below dense storm cores (cheap: extra density below the base where cloudiness and coverage are high), visible from a distance only. Coordinate with MoodyRain: no overlap with near rain.
- **Rain curtains in the distance** (idea 2026-12-08): extend the virga into shafts that reach the ground under single cells, on showers as well as storms, so from a dry hill you see the shower three valleys away. The cloud pass runs whatever the rain at the player does; the engine's scene rain is drawn only around the camera and not at all below intensity ~0.01, and any intensity above 0 starts NPC rain talk, so faking distant rain through the rain intensity does not work. Risks: the storm comb of findings §11 (keep the virga as its own stretch in front of the layer), cost in the view march (1.1.x is already +2-3 ms over vanilla, findings §27), shafts must sit under a cell that rains.
- Cloud shadows on the ground (`CloudShadowGen`): match the new shapes so sun patches move with the visible clouds.
- **Lightning inside the clouds** (user wish, findings §6): the engine flash is a glow in the fog pass (`HDRPostProcess`, `LightningPos` / `LightningColSize`), only when rain intensity > `wh_env_LightningThreshold`. Goal: storm towers light up from inside at the engine's flash (same timing as thunder). Spike S8: do the lightning values reach `Clouds.cfx`? Else extend the fog lightning pass to brighten cloud bodies (needs the cloud targets there).

### Phase 6 — Suite integration
- **MoodyWeather**: shader looks keyed to the director's groups via cloudiness / thickness ranges from S5. Document in both READMEs that MoodyClouds is tuned for the director's weather; the director needs no change unless Phase 2 step 7 shows that storms must brew longer.
- **MoodyRain**: no shared files (different shaders); recommend each other. Visual check: storm clouds + MoodyRain downpour, drizzle under overcast (MoodyWeather drizzle on `cloudy_*` / `summer_overcast`).
- **BohemianSkies**: incompatible (same file). README + Nexus text: remove its `pak.cfg` line. Optional: detect it is listed after ours? (not possible from the shader; README only.)
- **MoodyLab**: a cloud tour command (`mwp_clouds` or in the bench): set profile + rebuild, set the hour, 4 headings, one screenshot each, logged with time and profile — the repeatable look check for every phase.

### Phase 7 — Release
- Version 1.0.0 when Phases 2–4 pass on all tour spots; 5 can follow in 1.1.
- Zip: `Engine\MoodyClouds.pak`, `MoodyClouds_README.txt` (install: one `pak.cfg` line, remove BohemianSkies), `MoodyClouds_CHANGELOG.md`. No scripts.
- GitHub release = source only, tag `vX.Y.Z — <F1>, <F2> & <F3>`; pak/zip only on Nexus.
- After a game patch: `build.py` reports the SHA mismatch per hunk; re-apply and regenerate.

---

## 4. Method

### 4.1 Rules (suite)
- No Warhorse or BohemianSkies files in the repo; ideas reimplemented from scratch.
- Never touch quality cvars; no Lua component unless a spike shows the shader cannot do something alone.
- One change at a time, each with a tuner value and hover help; debug views stay dev-only.

### 4.2 Measuring
- Frame time: MoodyBench (`mb_ab`, `mb_watch`), stand still, paired medians, 3 spots × 3 weathers.
- Gameplay safety: `mwp_watch` rain intensity under the same storm + rebuild, vanilla vs MoodyClouds (S4 rule).
- Shader inputs: `MC_DEBUG_VIEW 1` rows read from screenshots (downscale with ffmpeg before reading).

### 4.3 Look checks
- Fixed save, fixed spots (open field, forest edge, village, hill view), the cloud tour at 07 / 12 / 19 / 23 h per weather, three builds (vanilla, BohemianSkies, MoodyClouds) side by side.
- Motion checks recorded live by the user: fast turn, gallop, time skip, a director blend `cloudy → brewing → storm` without rebuild.

## 5. Risks
| Risk | Mitigation |
|---|---|
| Density changes alter gameplay rain / lightning | S4; macro density untouched in the inject path |
| ShaderCacheGen turnaround too slow for look tuning | S2 (stub runtime compile), tuning `.cfi` include |
| Cost too high on mid GPUs | Measured cost in the README, detail LOD by distance, adaptive kernel if S1 proves it |
| Black / grey-flat storms (sky light 0 in rain) | Ambient floor from fog colours (Phase 3.5) |
| Pops on director blends or rebuilds | Continuous type blending (no thresholds), tour through a full blend |
| Two cloud paths (monolithic / froxel) | S3 decides; shared density / light functions |
| Game patch changes `Clouds.cfx` | Per-hunk SHA check, documented re-apply |

## 6. Next steps
1. Phase 1 tooling skeleton (patch, build, dev build) on a no-op patch.
2. S3 (which path runs) and S5 (cbuffer table) with the first debug build.
3. Phase 2 shape, then Phase 3 light. S1 whenever cost becomes a question.
4. ~~Before the next release: drop the `CHANGELOG.md` line that pointed to MoodyBot's private WHGame.dll patch~~ (done 2026-12-04: nothing changes for players, so the line is gone).
5. **Full-res clouds stay a local dev patch** (decision 2026-12-03): MoodyBot `tools/cloudres_patch.py` + `r_VolumetricClouds 3` (findings §7). Not part of MoodyClouds' pak or zip: a patched `WHGame.dll` is a Warhorse file, a patcher breaks the "no scripts" rule and every game update. For Nexus only as a separate mod later (e.g. an ASI plugin that patches memory at runtime; an ASI loader is already installed locally), own project with a C++ toolchain.
6. ~~Before the Nexus upload: re-bench the cost~~ (done 2026-12-04, findings §15; open: the flat deck it showed) (`mb_ab r_VolumetricClouds 0 1 8 6`, `cloudy_no_rain` and `foggy_storm`, vanilla vs MoodyClouds). The published +3.1 / +0.5 ms (findings §6b) are from the 2026-12-02 build; the curved layer, the virga gap skip and the deck fill came after it.
7. Rain curtains in the distance (Phase 5): night brief 2026-12-08, together with the MoodyRain look ideas (MoodyRain `docs/PLAN.md`).
