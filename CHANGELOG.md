# Changelog

## 1.2.1
- **Same Clouds, Less GPU Time**: the clouds cost 1.0 to 1.9 ms less per frame, 23 to 31 % of their total (RTX 5070 Ti, 2560x1440). On a cloudy day they now take 4.7 ms instead of 6.7 ms. The search for the exact cloud edge stays, only the lighting of the thin piece in front of it is simpler. In blind picture comparisons it could not be told from 1.2.0.
- **No More Black Dots on AMD**: 1.2.0 could show small flickering black dots in the clouds on AMD cards. The simpler shader of this version fixes that, confirmed by a player with an RX 9070 XT.

## 1.2.0
- **Torn Clouds Below the Storm**: ragged dark fragments drift below the base of storm decks, faster than the deck itself, so a storm hangs low and heavy instead of reading as one flat grey sheet. In low sun they catch the light.
- **The Sunset Ends Earlier**: the clouds kept glowing red until about 22 h over a town that was already dark. Now the red fades into cool dusk light from about 21 h on, earlier under overcast and storm skies, later on clear evenings. The sunset itself, dawn and moonlight stay as they were.
- **No More Fan of Rows**: the bulges of the cloud base repeated every 2.5 km, which showed in thin cloud layers as rows running together towards the horizon. That repeat is gone.
- **Clear Landscape in Storms**: the pass that draws the distant rain shafts also laid a second layer of haze over the landscape in front of them. It no longer does; the shafts themselves stay.

## 1.1.3
- **Solid Near Clouds**: the fine detail carved the thin rim of near clouds into detached crumbs, and the clean edges turned each crumb into a hard white dot. The detail now eases off where a cloud gets thin and near the camera, so near clouds keep solid edges with natural lobes and the same amount of cloud.
- **Fewer White Specks**: tiny lone fragments and small puffs that stood apart from any cloud no longer show (about 30 to 40 % fewer specks in test views). Far fair-weather clouds are slightly thinner at their lower parts.

## 1.1.2
- **Thin Cloud Layers Stay**: the structured undersides of 1.1.0 lifted the cloud base by up to 500 m everywhere, which erased thin layers (dawn and fog-day decks, high thin sheets) almost completely and left a clear sky with a few bright specks. The base now rises by at most half of the layer (`MC_RELIEF_MAX` 0.5); layers of 1 km and more look as before.
- **Storm Skies With Structure**: the HDR highlight shoulder of 1.1.0 compressed storm and overcast skies too: it measures the cloud light against the sun, which those skies dim to almost nothing, so storm decks went flat and a jagged bright seam showed at the horizon. The shoulder now fades out on grey skies (cloudiness 0.55 to 0.8, `MC_SHOULDER_GREY0` / `GREY1`); sunlit fair-weather clouds keep it.
- **Smooth Weather Changes**: when the weather turned towards an overcast sky, the sky darkened into a flat grey sheet while the change ran and then jumped back in a single frame when it finished. The HDR highlight shoulder measured the cloud light against the weather's sun scattering, which overcast skies set to zero; it now fades out with that value instead (`MC_SHOULDER_SUN0` / `SUN1`). Fair and storm skies keep slightly different highlights.
- **No Fan of Rows in the High Clouds**: cirrocumulus fields no longer line up in faint rows that all run the same way across the world, which looked like a fan of lines meeting at the horizon. Normal fields are round, frayed puffs; readable mackerel rows show only in rare spots, each in one of three directions. Cirrocumulus fields are also rarer (about 3 % of the high layer instead of 5 %).

## 1.1.1
- **No Square in the Sky**: the cloud light no longer switches hard at the edge of the game's 16 km sun shadow volume around the player, which showed as a square (or a V at its corner) across overcast skies, most clearly at night and on the structured undersides. The light from above and below now fades over a 4 km rim (`MC_SHADOW_RIM` 0.25), and outside the volume it is estimated from the cloud column above and the real cloud base instead of the flat layer.

## 1.1.0
- **Structured Undersides**: seen from below, clouds are no longer smooth flat plates. The base hangs lower in rounded bulges about 2.5 km wide (finer ones between them), with lighter seams in between, and the low-hanging bulges are shaded darker. Works on every cloud type, storm towers included.
- **Storm-Style Cells on Grey Skies**: cloudy, overcast and shower skies take the look of the storm clouds: bulging single cells with valleys between them, heavier and darker from below, even under a closed cover, instead of a thin, flat sheet.
- **Clean Cloud Edges**: clouds get clear, dense silhouettes instead of a milky frayed rim; soft wisps stay only at the cloud base. Fair-weather clouds are denser. Where the view ray enters a cloud, its edge is searched precisely, and near clouds get a finer detail layer.
- **Cirrocumulus With Identity**: the high cloudlets no longer cover half the sky with fine grain. They come in separate fields with clear edges, bigger and thicker cells in the middle, and much more rarely. Once in a while a field shows clear mackerel rows.
- **Soft Cloud Bases on Grey Skies**: on cloudy weather the cloud base rises into the layer, by up to about 1 km on a typical cloudy sky (`MC_DECK_LIFT` 0.3, ramped in between cloudiness 0.35 and 0.6, not on storm towers). The base hangs lower in soft bulges, fades in over a wider band and frays out, so from below the deck no longer reads as one flat sheet. Fair-weather cumulus keeps its flat base.
- **HDR Highlights**: sunlit cloud bodies keep their gradients on HDR displays instead of piling up into flat white areas at the display peak. A soft shoulder compresses the cloud light above a knee (`MC_SHOULDER` 1, `MC_SHOULDER_KNEE` 0.25, `MC_SHOULDER_POW` 0.5): toward the sun the share of the frame at the HDR ceiling drops from 13 % to under 1 %. Cost about 0.1 ms.
- **Links**: the readme points to the Nexus pages of MoodyRain, MoodyClouds and MoodyWeather, and credits [KCD2 - Native DLSS Frame Generation](https://www.nexusmods.com/kingdomcomedeliverance2/mods/3942) by chronicallybored, which the Moody mods are developed and tested with.
- **Install with an AI assistant**: [AGENT_INSTALL.md](AGENT_INSTALL.md) guides an AI assistant through installing, updating and removing MoodyRain, MoodyClouds and MoodyWeather from the Nexus zips; the readme gives the sentence to hand it.

## 1.0.0
First public release.
- **Cloud Bodies**: billows carved from MoodyClouds' own 3D noise, flat bases, rounded heads, wispy base edges, fine detail on near clouds (fading with distance).
- **Structured Grey Skies**: cloudy, overcast and stormy skies keep their cloud shapes instead of merging into a flat grey sheet.
- **Storm Towers**: towers with anvils on stormy weather; heavier, darker storm clouds. Heavy decks (storms, heavy overcast) close their small gaps, so no bright sunlit specks sit on a dark deck.
- **Light That Glows**: silver linings towards the sun, light scattered deep into the clouds, sky light on cloud tops, no dark rims, finer sun shadows inside towers. Sunsets glow, clouds stay faintly visible at night; storms keep vanilla's darkness but show structure. Lightning flashes brighten the cloud deck.
- **Depth to the Horizon**: the cloud layer curves down towards the horizon, so distant clouds settle onto it as one bank instead of a stack of thin tiers and cover the flat band at the edge of the world. Overhead clouds stay where they are.
- **No Cloud Walls**: no ribbed cloud "walls" with stepped tops near the horizon (worst in time-lapses): the clouds take the current weather's values instead of the game's coarse local cloud map, whose edges cut straight through the cloud field.
- **High Clouds**: cirrus on fair days, streaming across the sky in long, gently bent strands; cirrocumulus on cloudy days; hidden under overcast.
- **Virga**: soft rain shafts below distant storm cells, a gentle veil under low storm decks.
- **Gameplay Stays the Same**: rain and ground cloud shadows follow the new cloud shapes. No graphics option or cvar is changed.
- **Tidy Install**: everything lands in the `Engine` folder (`MoodyClouds.pak`, `MoodyClouds_README.txt`, `MoodyClouds_CHANGELOG.md`), nothing in the game folder itself.
