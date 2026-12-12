"""Regenerate the README artwork (SVG, no external fonts or scripts):  python docs/assets/make_assets.py"""
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "Segoe UI, Inter, Helvetica Neue, Arial, sans-serif"
MONO = "Cascadia Code, SFMono-Regular, Consolas, Menlo, monospace"

THEMES = {
    "light": dict(bg1="#FBFAF7", bg2="#EFEBE3", ink="#16181D", mute="#5E6470", line="#DAD5CB", panel="#FFFFFF",
                  speech="#16A34A", speech2="#0EA5E9", take="#EA580C", sound="#7C3AED", face="#0284C7",
                  pause="#CA8A04", accent="#EA580C", glow="#FDE7D8"),
    "dark": dict(bg1="#0D1117", bg2="#161B22", ink="#F0F3F6", mute="#9AA4B2", line="#2D333B", panel="#11161D",
                 speech="#4ADE80", speech2="#38BDF8", take="#FB923C", sound="#A78BFA", face="#38BDF8",
                 pause="#FACC15", accent="#FB923C", glow="#2A1A10"),
}


def wave(x0, y_mid, width, n, amp, seed, gaps):
    rnd = random.Random(seed)
    w = width / n
    out = []
    for i in range(n):
        t = i / n
        if any(a <= t <= b for a, b in gaps):
            h = 1.5
        else:
            env = 0.35 + 0.65 * abs(math.sin(t * 9.3 + seed)) * (0.6 + 0.4 * rnd.random())
            h = max(2, amp * env)
        out.append((x0 + i * w, y_mid - h / 2, max(1.2, w * 0.62), h))
    return out


def banner(name, c):
    W, H = 1280, 400
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="AI Video Edit Kit - understand first, edit second">',
         '<defs>',
         f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c["bg1"]}"/>'
         f'<stop offset="1" stop-color="{c["bg2"]}"/></linearGradient>',
         f'<radialGradient id="gl" cx="0.78" cy="0.45" r="0.5"><stop offset="0" stop-color="{c["glow"]}"/>'
         f'<stop offset="1" stop-color="{c["bg2"]}" stop-opacity="0"/></radialGradient>',
         '</defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#gl)"/>']
    # left: title block
    s += [f'<text x="64" y="112" font-family="{MONO}" font-size="15" letter-spacing="3" fill="{c["accent"]}">'
          f'FOR CLAUDE CODE  ·  ANY VIDEO  ·  ANY BRAND</text>',
          f'<text x="62" y="182" font-family="{FONT}" font-size="64" font-weight="800" fill="{c["ink"]}">AI Video Edit Kit</text>',
          f'<text x="64" y="232" font-family="{FONT}" font-size="27" font-weight="600" fill="{c["ink"]}">'
          f'Understand first. <tspan fill="{c["accent"]}">Edit second.</tspan></text>',
          f'<text x="64" y="274" font-family="{FONT}" font-size="17" fill="{c["mute"]}">Raw footage in → transcript, bad takes,</text>',
          f'<text x="64" y="298" font-family="{FONT}" font-size="17" fill="{c["mute"]}">bad sound and bad faces found → a cut plan you approve.</text>']
    chips = [("Stage-1 analysis", c["take"]), ("cut + QA gates", c["sound"]), ("skills", c["face"]), ("offline AI voice", c["speech"])]
    x = 64
    for label, col in chips:
        w = 16 + len(label) * 8.2
        s.append(f'<rect x="{x}" y="326" width="{w:.0f}" height="30" rx="15" fill="none" stroke="{col}" stroke-width="1.5"/>')
        s.append(f'<text x="{x + w / 2:.0f}" y="346" text-anchor="middle" font-family="{FONT}" font-size="13.5" fill="{c["ink"]}">{label}</text>')
        x += w + 10
    # right: timeline panel
    px, py, pw, ph = 700, 64, 516, 272
    s.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{c["panel"]}" stroke="{c["line"]}"/>')
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        s.append(f'<circle cx="{px + 22 + i * 16}" cy="{py + 20}" r="5" fill="{col}"/>')
    s.append(f'<text x="{px + pw - 18}" y="{py + 25}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{c["mute"]}">report.html</text>')
    lanes = [("HOST", "speech"), ("GUEST", "speech2"), ("Takes", "take"), ("Sound", "sound"), ("Face", "face"), ("Pause", "pause")]
    lx, lw = px + 78, pw - 100
    for k, (lab, key) in enumerate(lanes):
        y = py + 58 + k * 34
        s.append(f'<text x="{px + 18}" y="{y + 5}" font-family="{MONO}" font-size="11.5" fill="{c["mute"]}">{lab}</text>')
        s.append(f'<line x1="{lx}" y1="{y}" x2="{lx + lw}" y2="{y}" stroke="{c["line"]}" stroke-width="1"/>')
        if key in ("speech", "speech2"):
            gaps = [(0.28, 0.42), (0.7, 0.86)] if key == "speech" else [(0.0, 0.27), (0.43, 0.69), (0.87, 1.0)]
            for (bx, by, bw, bh) in wave(lx, y, lw, 92, 24, 3 if key == "speech" else 7, gaps):
                s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="0.8" fill="{c[key]}" opacity="0.85"/>')
        else:
            marks = {"take": [(0.12, 0.05), (0.52, 0.09)], "sound": [(0.63, 0.012), (0.9, 0.012)],
                     "face": [(0.33, 0.07)], "pause": [(0.28, 0.13), (0.7, 0.15)]}[key]
            for a, d in marks:
                s.append(f'<rect x="{lx + a * lw:.1f}" y="{y - 8}" width="{max(5, d * lw):.1f}" height="16" rx="4" fill="{c[key]}"/>')
    hx = lx + 0.58 * lw
    s.append(f'<line x1="{hx:.1f}" y1="{py + 40}" x2="{hx:.1f}" y2="{py + ph - 18}" stroke="{c["ink"]}" stroke-width="1.5" opacity="0.7"/>')
    s.append(f'<path d="M{hx - 6:.1f} {py + 38} h12 l-6 8 z" fill="{c["ink"]}" opacity="0.7"/>')
    s.append('</svg>')
    open(os.path.join(HERE, f"banner-{name}.svg"), "w", encoding="utf-8").write("\n".join(s))


def selftest(name, c):
    rows = ["transcript", "retake cue found", "repeated phrase found", "long pause found",
            "recording hole found   at 12.67 s (true 12.66)", "clipping found         at 15.11 s (true 15.11)",
            "question found", "no fake repeats in transcript", "report.html written",
            "bleed removed / speakers right", "question -> other speaker's answer", "mid-word cut FAILS",
            "cut in a pause PASSES", "QA rejects an unmixed clip", "QA loudness = independent meter (-24.4 LUFS)"]
    W, H = 760, 120 + len(rows) * 21
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="selftest: 15 of 15 checks pass">',
         f'<rect width="{W}" height="{H}" rx="14" fill="{c["panel"]}" stroke="{c["line"]}"/>']
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        s.append(f'<circle cx="{22 + i * 16}" cy="22" r="5" fill="{col}"/>')
    s.append(f'<text x="24" y="58" font-family="{MONO}" font-size="13.5" fill="{c["mute"]}">$ python tools/selftest.py</text>')
    for i, r in enumerate(rows):
        y = 86 + i * 21
        s.append(f'<text x="24" y="{y}" font-family="{MONO}" font-size="13.5" fill="{c["ink"]}">'
                 f'<tspan fill="{c["speech"]}" font-weight="700">[PASS]</tspan>  {r}</text>')
    s.append(f'<text x="24" y="{H - 18}" font-family="{MONO}" font-size="14.5" font-weight="700" fill="{c["speech"]}">SELFTEST PASS: 15/15 checks</text>')
    s.append('</svg>')
    open(os.path.join(HERE, f"selftest-{name}.svg"), "w", encoding="utf-8").write("\n".join(s))


for n, c in THEMES.items():
    banner(n, c)
    selftest(n, c)
print("written:", sorted(f for f in os.listdir(HERE) if f.endswith(".svg")))
