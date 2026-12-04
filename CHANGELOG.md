# Changelog

## Unreleased
- Heavy cloud decks (storms, heavy overcast) close their small gaps, so no bright sunlit specks sit on a dark deck.
- No more ribbed cloud "walls" with stepped tops near the horizon (worst in time-lapses): the clouds take the current weather's local values (cloudiness, softness, turbulence, base) instead of the game's local cloud map, whose edges cut straight through the cloud field.
- More depth in the sky: the cloud layer curves down towards the horizon, so distant clouds settle onto the horizon as one bank instead of a stack of thin tiers, and cover the flat band at the edge of the world. Overhead clouds stay where they were.
- Storms: no more bright "comb" of streaks on the horizon under low storm decks; rain shafts in the distance are a soft veil now.
- Cirrus: no more marbled "wood-grain" swirls in the high clouds (most visible around a low sun); the fibres now stream across the sky in long, gently bent strands. Same cost.
- Works with full-resolution clouds (dev: MoodyBot's WHGame.dll patch, `r_VolumetricClouds 3`): the shader handles a depth input without a min channel.

## 1.0.0
- Cloud bodies: billows carved from MoodyClouds' own 3D noise, flat bases, rounded heads, wispy base edges, fine detail on near clouds (fading with distance).
- Storm towers with anvils on stormy weather; heavier, darker storm clouds.
- Light: silver linings towards the sun (dual-lobe phase), multiple scattering deep into the clouds, sky light on cloud tops, no dark rims, finer sun shadows inside towers.
- Sunsets glow, clouds stay faintly visible at night; storms keep vanilla's darkness but show structure. Lightning flashes brighten the cloud deck.
- High clouds: cirrus on fair days, cirrocumulus on cloudy days, hidden under overcast.
- Virga: rain shafts below distant storm cells.
- Rain and ground cloud shadows follow the new cloud shapes. No graphics option or cvar is changed.
