#!/usr/bin/env python3
"""VizMaker - fast audio visualization video generator.

Turn any song into a polished visualization video for YouTube, Shorts,
Reels, TikTok and Facebook. Built on FFmpeg (fastest native filters)
plus Pillow-generated themed backgrounds.

Examples:
  python3 vizmaker.py song.mp3 -o out.mp4 --style bars --theme neon-night
  python3 vizmaker.py song.mp3 --template shorts --title "My Song"
  python3 vizmaker.py song.mp3 --style random --theme random --seed 7
  python3 vizmaker.py --list-styles
"""
import argparse, json, math, os, random, subprocess, sys, tempfile
from pathlib import Path

# ---------------------------------------------------------------- themes
# bg1, bg2 = background gradient, accent/accent2 = visualizer colours,
# text = title colour, pattern = background decoration
THEMES = {
    "neon-night":   dict(bg1="#0b0620", bg2="#2b0a4a", accent="#ff2e9a", accent2="#22d3ee", text="#ffffff", pattern="orbs"),
    "gold-royal":   dict(bg1="#120c02", bg2="#3a2703", accent="#f5c542", accent2="#ff8a00", text="#fff7e0", pattern="orbs"),
    "prime-blue":   dict(bg1="#eaf6fd", bg2="#cdeafb", accent="#0181c0", accent2="#02acdf", text="#1e2936", pattern="grid"),
    "sunset":       dict(bg1="#2b0a2e", bg2="#7a1e3f", accent="#ff7a45", accent2="#ffd166", text="#ffffff", pattern="orbs"),
    "ocean":        dict(bg1="#02141f", bg2="#063a52", accent="#22d3ee", accent2="#34d399", text="#e0fbff", pattern="waves"),
    "forest":       dict(bg1="#04150c", bg2="#0d3a22", accent="#4ade80", accent2="#a3e635", text="#ecfdf5", pattern="stars"),
    "candy":        dict(bg1="#2a0a2e", bg2="#571c5e", accent="#f472b6", accent2="#a78bfa", text="#ffffff", pattern="stars"),
    "mono":         dict(bg1="#0a0a0a", bg2="#262626", accent="#ffffff", accent2="#9ca3af", text="#ffffff", pattern="grid"),
    "fire":         dict(bg1="#1a0500", bg2="#4a1200", accent="#ff5722", accent2="#ffc107", text="#fff3e0", pattern="orbs"),
    "ice":          dict(bg1="#06121f", bg2="#123a5c", accent="#7dd3fc", accent2="#e0f2fe", text="#f0f9ff", pattern="stars"),
    "royal-purple": dict(bg1="#150826", bg2="#3b1470", accent="#c084fc", accent2="#f0abfc", text="#faf5ff", pattern="orbs"),
    "retro-wave":   dict(bg1="#12002b", bg2="#3d0066", accent="#ff2975", accent2="#00e5ff", text="#ffffff", pattern="grid"),
    "desert":       dict(bg1="#241203", bg2="#5c3410", accent="#fbbf24", accent2="#f97316", text="#fffbeb", pattern="waves"),
    "mint-fresh":   dict(bg1="#04211c", bg2="#0b4a3f", accent="#2dd4bf", accent2="#bef264", text="#f0fdfa", pattern="orbs"),
}

# ---------------------------------------------------------------- styles
# Each style builds an FFmpeg audio->video filter producing a W x H clip
# on a black background (screen-blended over the themed background).
def _c(hexcol):  # '#ff2e9a' -> '0xff2e9a'
    return "0x" + hexcol.lstrip("#")

STYLES = {
    "bars":        "Frequency bars (classic)",
    "bars-mirror": "Frequency bars mirrored top/bottom",
    "bars-dot":    "Frequency dots",
    "freq-line":   "Frequency line graph",
    "wave-line":   "Waveform line",
    "wave-point":  "Waveform points",
    "wave-p2p":    "Waveform point-to-point",
    "wave-cline":  "Waveform centred line",
    "spectrum":    "Scrolling spectrogram",
    "spectrum-fire": "Spectrogram, fire colours",
    "cqt":         "CQT piano spectrum",
    "cqt-bars":    "CQT bars with axis",
    "lissajous":   "Vectorscope lissajous",
    "polar":       "Vectorscope polar (circular)",
    "histogram":   "Audio histogram",
    "bitscope":    "Bit scope",
    "volume":      "Volume meter",
    "dual":        "Waveform + bars stacked",
    "bars-wave":   "Bars over waveform",
    "spectrum-wave": "Spectrogram + waveform",
}

SIZES = {
    "16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080),
    "4:5": (1080, 1350), "21:9": (2560, 1080),
}

TEMPLATES = {
    "youtube":    dict(size="16:9", style="bars",        theme="neon-night",   viz_h=0.42, viz_y=0.52),
    "shorts":     dict(size="9:16", style="bars-mirror", theme="neon-night",   viz_h=0.34, viz_y=0.55),
    "reels":      dict(size="9:16", style="wave-line",   theme="sunset",       viz_h=0.30, viz_y=0.58),
    "tiktok":     dict(size="9:16", style="cqt",         theme="retro-wave",   viz_h=0.36, viz_y=0.54),
    "facebook":   dict(size="16:9", style="dual",        theme="ocean",        viz_h=0.50, viz_y=0.46),
    "square":     dict(size="1:1",  style="polar",       theme="royal-purple", viz_h=0.55, viz_y=0.42),
    "premium":    dict(size="16:9", style="cqt-bars",    theme="gold-royal",   viz_h=0.40, viz_y=0.54),
    "minimal":    dict(size="16:9", style="wave-cline",  theme="mono",         viz_h=0.26, viz_y=0.60),
    "prime":      dict(size="16:9", style="bars",        theme="prime-blue",   viz_h=0.40, viz_y=0.54),
    "lofi":       dict(size="16:9", style="spectrum",    theme="desert",       viz_h=0.46, viz_y=0.50),
}

def style_filter(style, w, h, fps, t):
    a, a2 = _c(t["accent"]), _c(t["accent2"])
    if style == "bars":
        return f"showfreqs=s={w}x{h}:mode=bar:ascale=log:fscale=log:win_size=2048:colors={a}|{a2}:rate={fps}"
    if style == "bars-dot":
        return f"showfreqs=s={w}x{h}:mode=dot:ascale=log:fscale=log:win_size=2048:colors={a}|{a2}:rate={fps}"
    if style == "freq-line":
        return f"showfreqs=s={w}x{h}:mode=line:ascale=log:fscale=log:win_size=4096:colors={a}|{a2}:rate={fps}"
    if style == "bars-mirror":
        hh = max(2, h // 2)
        return (f"showfreqs=s={w}x{hh}:mode=bar:ascale=log:fscale=log:win_size=2048:"
                f"colors={a}|{a2}:rate={fps},split[bm1][bm2];[bm2]vflip[bm3];[bm1][bm3]vstack")
    if style.startswith("wave-"):
        mode = {"wave-line": "line", "wave-point": "point",
                "wave-p2p": "p2p", "wave-cline": "cline"}[style]
        return f"showwaves=s={w}x{h}:mode={mode}:colors={a}|{a2}:rate={fps}:draw=full"
    if style in ("spectrum", "spectrum-fire"):
        color = "fire" if style == "spectrum-fire" else "intensity"
        return f"showspectrum=s={w}x{h}:mode=combined:color={color}:scale=log:slide=scroll,fps={fps}"
    if style in ("cqt", "cqt-bars"):
        axis = 1 if style == "cqt-bars" else 0
        return (f"showcqt=s={w}x{h}:fps={fps}:count=6:bar_g=2:sono_g=2:"
                f"bar_t=0.6:axis={axis}:axis_h={max(20,h//18)}")
    if style in ("lissajous", "polar"):
        mode = "lissajous_xy" if style == "lissajous" else "polar"
        s = min(w, h)
        return (f"avectorscope=s={s}x{s}:mode={mode}:zoom=3.2:draw=line:"
                f"rc=255:gc=120:bc=200:rf=40:gf=10:bf=30:rate={fps},pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black")
    if style == "histogram":
        return f"ahistogram=s={w}x{h}:rate={fps}:scale=log"
    if style == "bitscope":
        return f"abitscope=s={w}x{h}:rate={fps}:colors={a}|{a2}"
    if style == "volume":
        return f"showvolume=w={w}:h={h}:rate={fps}:b=4:dm=1"
    if style in ("dual", "bars-wave", "spectrum-wave"):
        hh = max(2, h // 2)
        top = (f"showwaves=s={w}x{hh}:mode=cline:colors={a2}:rate={fps}:draw=full"
               if style != "spectrum-wave" else
               f"showspectrum=s={w}x{hh}:mode=combined:color=intensity:scale=log:slide=scroll,fps={fps}")
        bot = f"showfreqs=s={w}x{hh}:mode=bar:ascale=log:fscale=log:win_size=2048:colors={a}:rate={fps}"
        return f"asplit[d1][d2];[d1]{top}[dt];[d2]{bot}[db];[dt][db]vstack"
    raise ValueError(f"unknown style {style}")

# ---------------------------------------------------------------- background
def hex_rgb(hx):
    hx = hx.lstrip("#"); return tuple(int(hx[i:i+2], 16) for i in (0, 2, 4))

def make_background(path, w, h, theme, seed=1):
    from PIL import Image, ImageDraw, ImageFilter
    rng = random.Random(seed)
    c1, c2 = hex_rgb(theme["bg1"]), hex_rgb(theme["bg2"])
    small = Image.new("RGB", (64, 64)); px = small.load()
    for y in range(64):  # diagonal gradient, upscaled smooth
        for x in range(64):
            f = (x / 64 * 0.35 + y / 64 * 0.65)
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * f) for i in range(3))
    img = small.resize((w, h), Image.BICUBIC)
    overlay = Image.new("RGB", (w, h), (0, 0, 0)); d = ImageDraw.Draw(overlay)
    pat = theme.get("pattern", "orbs")
    if pat == "orbs":
        for _ in range(6):
            r = rng.randint(w // 10, w // 4); cx, cy = rng.randint(0, w), rng.randint(0, h)
            col = hex_rgb(rng.choice([theme["accent"], theme["accent2"]]))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(v // 7 for v in col))
        overlay = overlay.resize((w // 4, h // 4)).filter(
            ImageFilter.GaussianBlur(24)).resize((w, h), Image.BICUBIC)
    elif pat == "grid":
        step = max(40, w // 24)
        for x in range(0, w, step): d.line([(x, 0), (x, h)], fill=(18, 18, 18))
        for y in range(0, h, step): d.line([(0, y), (w, y)], fill=(18, 18, 18))
    elif pat == "stars":
        for _ in range(350):
            x, y, r = rng.randint(0, w), rng.randint(0, h), rng.randint(1, 3)
            d.ellipse([x, y, x + r, y + r], fill=(90, 90, 90))
    elif pat == "waves":
        for i in range(6):
            pts = [(x, h * (0.55 + i * 0.08) + math.sin(x / w * 6 + i) * h * 0.03)
                   for x in range(0, w + 20, 20)]
            d.line(pts, fill=(16, 40, 40), width=3)
    from PIL import ImageChops
    img = ImageChops.screen(img, overlay)
    # vignette (built small, upscaled for speed)
    vig = Image.new("L", (256, 256), 0); vd = ImageDraw.Draw(vig)
    vd.ellipse([-64, -64, 320, 320], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(36)).resize((w, h), Image.BICUBIC)
    img = Image.composite(img, Image.new("RGB", (w, h), (0, 0, 0)), vig.point(lambda v: int(v * 0.92 + 20)))
    img.save(path)

def esc(text):
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")

def find_font(bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
              else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p): return p
    return None

# ---------------------------------------------------------------- render
def render(args):
    rng = random.Random(args.seed)
    if args.template:
        tpl = TEMPLATES[args.template]
        args.size = args.size or tpl["size"]; args.style = args.style or tpl["style"]
        args.theme = args.theme or tpl["theme"]
        args.viz_h = args.viz_h if args.viz_h is not None else tpl["viz_h"]
        args.viz_y = args.viz_y if args.viz_y is not None else tpl["viz_y"]
    args.size = args.size or "16:9"; args.style = args.style or "bars"
    args.theme = args.theme or "neon-night"
    args.viz_h = args.viz_h if args.viz_h is not None else 0.42
    args.viz_y = args.viz_y if args.viz_y is not None else 0.52
    if args.style == "random": args.style = rng.choice(list(STYLES))
    if args.theme == "random": args.theme = rng.choice(list(THEMES))
    theme = THEMES[args.theme]
    if args.width and args.height: W, H = args.width, args.height
    else: W, H = SIZES[args.size]
    if args.scale != 1.0: W, H = int(W * args.scale) // 2 * 2, int(H * args.scale) // 2 * 2
    vh = max(60, int(H * args.viz_h)) // 2 * 2
    vy = int(H * args.viz_y)
    out = args.output or (Path(args.input).stem + f"-{args.style}-{args.theme}.mp4")

    with tempfile.TemporaryDirectory() as td:
        bg = args.background
        if not bg:
            bg = os.path.join(td, "bg.png"); make_background(bg, W, H, theme, args.seed)
        inputs = ["-loop", "1", "-i", bg]
        if args.start: inputs += ["-ss", str(args.start)]
        inputs += ["-i", args.input]
        logo_idx = None
        if args.logo:
            inputs += ["-i", args.logo]; logo_idx = 2
        fc = []
        bgf = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        if args.background: bgf += f",eq=brightness={args.bg_darken}:saturation=1.1"
        fc.append(bgf + ",format=rgba[bg]")
        fc.append(f"[1:a]asplit=2[aout][avis]")
        mono = "" if args.style in ("lissajous", "polar") else "pan=mono|c0=0.5*c0+0.5*c1,"
        fc.append(f"[avis]{mono}{style_filter(args.style, W, vh, args.fps, theme)},format=rgba,"
                  f"colorkey=0x000000:0.12:0.08[vis]")
        if args.glow:
            fc.append("[vis]split[vis1][vis2];[vis2]gblur=sigma=16,colorchannelmixer=aa=0.55[visg];"
                      f"[bg][visg]overlay=0:{vy}[bg2];[bg2][vis1]overlay=0:{vy}[comp]")
        else:
            fc.append(f"[bg][vis]overlay=0:{vy}[comp]")
        fc.append("[comp]format=yuv420p[comp2]"); cur = "comp2"
        if logo_idx is not None:
            lw = int(W * args.logo_size)
            pos = {"tl": "40:40", "tr": "W-w-40:40", "bl": "40:H-h-40",
                   "br": "W-w-40:H-h-40", "tc": "(W-w)/2:40"}[args.logo_pos]
            fc.append(f"[{logo_idx}:v]scale={lw}:-1[logo]")
            fc.append(f"[{cur}][logo]overlay={pos}[withlogo]"); cur = "withlogo"
        font = find_font(); font2 = find_font(False)
        if args.title and font:
            ts = args.title_size or max(28, W // 22)
            fc.append(f"[{cur}]drawtext=fontfile={font}:text='{esc(args.title)}':"
                      f"fontsize={ts}:fontcolor={theme['text']}:x=(w-text_w)/2:y={int(H*args.title_y)}:"
                      f"shadowcolor=black@0.6:shadowx=3:shadowy=3[withtitle]"); cur = "withtitle"
        if args.subtitle and font2:
            ss = max(20, W // 42)
            fc.append(f"[{cur}]drawtext=fontfile={font2}:text='{esc(args.subtitle)}':"
                      f"fontsize={ss}:fontcolor={theme['accent2']}:x=(w-text_w)/2:"
                      f"y={int(H*args.title_y)+int((args.title_size or W//22)*1.35)}[withsub]"); cur = "withsub"
        if args.badge and font:
            bs = max(18, W // 52)
            fc.append(f"[{cur}]drawtext=fontfile={font}:text='{esc(args.badge)}':fontsize={bs}:"
                      f"fontcolor=white:box=1:boxcolor={theme['accent']}@0.85:boxborderw=12:"
                      f"x=(w-text_w)/2:y={int(H*0.90)}[withbadge]"); cur = "withbadge"
        af = "[aout]"
        achain = []
        if args.loudnorm: achain.append("loudnorm=I=-14:TP=-1.5:LRA=11")
        if args.fade:
            achain.append(f"afade=t=in:st=0:d={args.fade}")
        if achain:
            fc.append(af + ",".join(achain) + "[afinal]"); af = "[afinal]"
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
               "-filter_complex", ";".join(fc), "-map", f"[{cur}]", "-map", af]
        if args.duration: cmd += ["-t", str(args.duration)]
        cmd += ["-r", str(args.fps), "-c:v", "libx264", "-preset", args.preset,
                "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", out]
        print(f"Style={args.style} Theme={args.theme} Size={W}x{H} -> {out}")
        if args.dry_run:
            print(" ".join(cmd)); return out
        subprocess.run(cmd, check=True)
    print("Done:", out)
    return out

def main():
    p = argparse.ArgumentParser(description="VizMaker: audio visualization video generator")
    p.add_argument("input", nargs="?", help="audio file (mp3/wav/m4a/flac)")
    p.add_argument("-o", "--output")
    p.add_argument("--style", choices=list(STYLES) + ["random"])
    p.add_argument("--theme", choices=list(THEMES) + ["random"])
    p.add_argument("--template", choices=list(TEMPLATES))
    p.add_argument("--size", choices=list(SIZES))
    p.add_argument("--width", type=int); p.add_argument("--height", type=int)
    p.add_argument("--scale", type=float, default=1.0, help="0.5 = half res, faster")
    p.add_argument("--title"); p.add_argument("--subtitle"); p.add_argument("--badge")
    p.add_argument("--title-size", type=int); p.add_argument("--title-y", type=float, default=0.16)
    p.add_argument("--background", help="custom background image")
    p.add_argument("--bg-darken", type=float, default=-0.25)
    p.add_argument("--logo"); p.add_argument("--logo-pos", default="tc",
                   choices=["tl", "tr", "bl", "br", "tc"])
    p.add_argument("--logo-size", type=float, default=0.22)
    p.add_argument("--viz-h", type=float); p.add_argument("--viz-y", type=float)
    p.add_argument("--glow", action="store_true", help="soft glow around visualizer")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--start", type=float, default=0); p.add_argument("--duration", type=float)
    p.add_argument("--fade", type=float, default=0, help="audio fade-in seconds")
    p.add_argument("--loudnorm", action="store_true")
    p.add_argument("--preset", default="veryfast",
                   choices=["ultrafast", "superfast", "veryfast", "faster", "fast", "medium"])
    p.add_argument("--crf", type=int, default=19)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--list-styles", action="store_true")
    p.add_argument("--list-themes", action="store_true")
    p.add_argument("--list-templates", action="store_true")
    args = p.parse_args()
    if args.list_styles:
        for k, v in STYLES.items(): print(f"{k:16s} {v}")
        return
    if args.list_themes:
        for k in THEMES: print(k)
        return
    if args.list_templates:
        for k, v in TEMPLATES.items(): print(f"{k:10s} {v}")
        return
    if not args.input:
        p.error("input audio required (or use --list-styles)")
    render(args)

if __name__ == "__main__":
    main()
