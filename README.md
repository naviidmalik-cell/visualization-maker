# VizMaker

Fast audio visualization video generator. Turn any song into a polished
visualization video for YouTube, Shorts, Reels, TikTok and Facebook.

Built on native FFmpeg filters (fastest path, no browser, no GPU needed)
plus Pillow-generated themed backgrounds with gradients, glow orbs,
grids, stars and waves.

## Features

- **20 visualization styles**: bars, mirrored bars, dots, frequency line,
  waveform line/point/p2p/centred, spectrogram, fire spectrogram, CQT
  piano spectrum, CQT bars, lissajous, polar circular, histogram,
  bit scope, volume meter, dual stacked, bars+wave, spectrum+wave
- **14 full design themes**: neon-night, gold-royal, prime-blue, sunset,
  ocean, forest, candy, mono, fire, ice, royal-purple, retro-wave,
  desert, mint-fresh. Every theme has its own gradient background,
  pattern, accent colours and text colour.
- **10 one-click templates**: youtube, shorts, reels, tiktok, facebook,
  square, premium, minimal, prime, lofi
- **All ratios**: 16:9, 9:16, 1:1, 4:5, 21:9 or custom width/height
- Title, subtitle and badge text with shadow, custom background image,
  logo overlay (5 positions), glow effect
- Audio trim (start/duration), fade-in, loudness normalization
- Random style/theme with seed, dry-run mode, list commands
- Fast encoding presets from ultrafast to medium, CRF quality control

## Requirements

- Python 3.9+
- FFmpeg with libx264 and libfreetype
- Pillow (`pip install pillow`)

## Usage

```bash
# Classic YouTube video
python3 vizmaker.py song.mp3 -o out.mp4 --style bars --theme neon-night \
  --title "MY SONG" --subtitle "AI Song" --badge "AI SONG" --glow

# Shorts / Reels / TikTok in one click
python3 vizmaker.py song.mp3 --template shorts --title "MY SONG"

# Premium gold look
python3 vizmaker.py song.mp3 --template premium --title "MY SONG"

# Surprise me (reproducible with seed)
python3 vizmaker.py song.mp3 --style random --theme random --seed 7

# Clip a 30 second hook starting at 45s, loudness normalized
python3 vizmaker.py song.mp3 --start 45 --duration 30 --loudnorm --fade 1

# Custom background + logo
python3 vizmaker.py song.mp3 --background cover.jpg --logo logo.png

# Explore
python3 vizmaker.py --list-styles
python3 vizmaker.py --list-themes
python3 vizmaker.py --list-templates
```

## Options

| Option | Meaning |
|---|---|
| `--style` | visualization style or `random` |
| `--theme` | design theme or `random` |
| `--template` | preset bundle (size + style + theme + layout) |
| `--size` | 16:9, 9:16, 1:1, 4:5, 21:9 |
| `--width/--height` | custom resolution |
| `--scale` | 0.5 = half resolution, much faster |
| `--title/--subtitle/--badge` | on-screen text |
| `--background` | custom background image (auto darkened) |
| `--logo` | logo overlay, `--logo-pos` tl/tr/bl/br/tc |
| `--viz-h/--viz-y` | visualizer height / vertical position (0-1) |
| `--glow` | soft glow around the visualizer |
| `--fps` | frames per second (default 30) |
| `--start/--duration` | clip a section of the song |
| `--loudnorm/--fade` | loudness normalize / fade-in |
| `--preset/--crf` | encode speed vs quality |
| `--seed` | reproducible random + background pattern |

## License

MIT. Use it for your own channels, client work and commercial releases.
Only visualize audio you own or have rights to use.

---

Built by **Prime Prospect B2B** — Turning Prospects Into Profit.
B2B lead generation, prospect research, GTM support, branding, websites,
dashboards and SaaS explainer videos.
