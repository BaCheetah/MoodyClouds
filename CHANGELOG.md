# Changelog

## Unreleased
- Heavy cloud decks (storms, heavy overcast) close their small gaps, so no bright sunlit specks sit on a dark deck.
- Works with full-resolution clouds (dev: MoodyBot's WHGame.dll patch, `r_VolumetricClouds 3`): the shader handles a depth input without a min channel.

## 1.0.0
- Cloud bodies: billows carved from MoodyClouds' own 3D noise, flat bases, rounded heads, wispy base edges, fine detail on near clouds (fading with distance).
- Storm towers with anvils on stormy weather; heavier, darker storm clouds.
- Light: silver linings towards the sun (dual-lobe phase), multiple scattering deep into the clouds, sky light on cloud tops, no dark rims, finer sun shadows inside towers.
- Sunsets glow, clouds stay faintly visible at night; storms keep vanilla's darkness but show structure. Lightning flashes brighten the cloud deck.
- High clouds: cirrus on fair days, cirrocumulus on cloudy days, hidden under overcast.
- Virga: rain shafts below distant storm cells.
- Rain and ground cloud shadows follow the new cloud shapes. No graphics option or cvar is changed.
