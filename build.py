#!/usr/bin/env python3
"""Generate terminal-card.svg: a TUI/terminal-style profile card for the GitHub
profile README (fuego770/fuego770). Edit the DATA block below, re-run, commit.

    python3 build.py        # writes terminal-card.svg next to this file

Look: Tokyo Night palette, box-drawing panels, wiremix-style channel bars.
"""
from pathlib import Path
from xml.sax.saxutils import escape

# ---- palette (Tokyo Night) --------------------------------------------------
BG      = "#1a1b26"   # terminal background
BAR     = "#232433"   # title/status bar bg
FG      = "#c0caf5"   # default text
DIM     = "#565f89"   # muted / prompt punctuation
BORDER  = "#3b4261"   # box-drawing + empty bar segments
GREEN   = "#9ece6a"
CYAN    = "#7dcfff"
BLUE    = "#7aa2f7"
MAGENTA = "#bb9af7"
YELLOW  = "#e0af68"
RED     = "#f7768e"
ORANGE  = "#ff9e64"

# ---- DATA: edit me ----------------------------------------------------------
NAME   = "fuego770"
ABOUT  = ["SOC analyst in training · blue-team · systems",
          "Python · Rust · ESP32 · Arch Linux + niri"]
SKILLS = [  # (label, percent, bar-color)   label is truncated/padded to 8 cols
    ("Python",   85, BLUE),
    ("Rust",     45, ORANGE),
    ("C/ESP32",  65, YELLOW),
    ("Linux",    90, CYAN),
    ("Security", 82, RED),
]
WIP = [  # (label, percent) — public writeups live in the `lab` repo; see README link
    ("fraud-kit", 60),
    ("crypto-fw", 90),
]
PINS = [  # (repo, description)
    ("soc-prep",           "SOC analyst reference dossiers"),
    ("Track",              "PC usage tracker + graphs (py)"),
    ("duinfosecpractical", "infosec practicals (py)"),
]
HANDLE = "fuego770"
# -----------------------------------------------------------------------------

LABEL_W = 8     # skill label column width
BAR_W   = 24    # mixer bar width in cells
BOX_W   = 54    # inner width of the about box (between the │ │)

def seg(text, color):
    return (text, color)

def prompt(cmd):
    return [seg(HANDLE, GREEN), seg("@arch", BLUE), seg(" ~ $ ", DIM), seg(cmd, CYAN)]

# Build the list of lines; each line is a list of (text, color) segments.
lines = []
lines.append(prompt("cat about.txt"))
lines.append([seg("┌" + "─" * BOX_W + "┐", BORDER)])
def boxline(segs):
    used = sum(len(t) for t, _ in segs)
    pad = BOX_W - 2 - used            # 2 = leading "  "
    assert pad >= 0, f"box content too wide: {segs}"
    return [seg("│  ", BORDER)] + segs + [seg(" " * pad + " │", BORDER)]
lines.append(boxline([seg(NAME, BLUE)]))
for a in ABOUT:
    lines.append(boxline([seg(a, FG)]))
lines.append([seg("└" + "─" * BOX_W + "┘", BORDER)])
lines.append([])
lines.append(prompt("skills --mixer"))
for label, pct, col in SKILLS:
    assert 0 <= pct <= 100
    lab = (label[:LABEL_W]).ljust(LABEL_W)
    fill = round(pct / 100 * BAR_W)
    lines.append([seg(lab + " ", DIM),
                  seg("█" * fill, col),
                  seg("░" * (BAR_W - fill), BORDER),
                  seg(f"  {pct:>3}%", YELLOW)])
lines.append([])
lines.append(prompt("wip --status"))
WIP_BAR = 16
wlabw = max(len(l) for l, _ in WIP)
for label, pct in WIP:
    assert 0 <= pct <= 100
    fill = round(pct / 100 * WIP_BAR)
    lines.append([seg(label.ljust(wlabw) + "  ", DIM),
                  seg("█" * fill, MAGENTA),
                  seg("░" * (WIP_BAR - fill), BORDER),
                  seg(f"  {pct:>3}%   ", YELLOW),
                  seg("writeup →", CYAN)])
lines.append([])
lines.append(prompt("projects --pinned"))
namew = max(len(r) for r, _ in PINS)
for repo, desc in PINS:
    lines.append([seg("  → ", CYAN),
                  seg(repo.ljust(namew + 3), FG),
                  seg(desc, DIM)])
lines.append([])
lines.append([seg("github.com/" + HANDLE, MAGENTA)])

# ---- render -----------------------------------------------------------------
FS   = 15.5          # font size
LH   = 25            # line height
X0   = 24            # left margin
TOP  = 36            # title bar height
Y0   = TOP + 32      # first baseline
W    = 720
H    = Y0 + LH * (len(lines) - 1) + 24 + 34   # + bottom status strip
FONT = ("ui-monospace,'SF Mono','JetBrains Mono','Cascadia Code',"
        "Menlo,Consolas,'DejaVu Sans Mono',monospace")

def text_el(x, y, segs):
    inner = "".join(
        f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in segs
    )
    return (f'<text x="{x}" y="{y}" xml:space="preserve" '
            f'font-family="{FONT}" font-size="{FS}">{inner}</text>')

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
    f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
    f'<rect width="{W}" height="{TOP}" rx="10" fill="{BAR}"/>',
    f'<rect y="{TOP-10}" width="{W}" height="10" fill="{BAR}"/>',  # square off bar bottom
    f'<circle cx="22" cy="18" r="6" fill="{RED}"/>',
    f'<circle cx="42" cy="18" r="6" fill="{YELLOW}"/>',
    f'<circle cx="62" cy="18" r="6" fill="{GREEN}"/>',
    f'<text x="{W/2}" y="23" text-anchor="middle" fill="{DIM}" '
    f'font-family="{FONT}" font-size="13">{escape(HANDLE)}@arch — ~/profile</text>',
]
for i, segs in enumerate(lines):
    if segs:
        parts.append(text_el(X0, Y0 + i * LH, segs))

# bottom status strip (TUI keybind hints)
sy = H - 24
parts.append(f'<rect y="{sy-14}" width="{W}" height="38" fill="{BAR}"/>')
status = [seg(" q ", BG), seg(" quit   ", DIM), seg(" ↑↓ ", BG), seg(" nav   ", DIM),
          seg(" ⏎ ", BG), seg(" open   ", DIM)]
# render keys with highlighted background pills
sx = X0
sparts = []
for t, c in status:
    sparts.append(f'<tspan fill="{c if c!=BG else GREEN}">{escape(t)}</tspan>')
parts.append(f'<text x="{X0}" y="{sy+6}" xml:space="preserve" '
             f'font-family="{FONT}" font-size="13">{"".join(sparts)}</text>')
parts.append('</svg>')

out = Path(__file__).with_name("terminal-card.svg")
out.write_text("\n".join(parts), encoding="utf-8")
print(f"wrote {out} ({H}px tall, {len(lines)} lines)")
