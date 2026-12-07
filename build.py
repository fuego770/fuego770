#!/usr/bin/env python3
"""Generate terminal-card.svg (+ nav/*.svg): a full-page TUI/terminal profile for
the GitHub profile README (fuego770/fuego770).

    python3 build.py        # fetches live stats via `gh api`, writes the SVGs

Look: Tokyo Night, box-drawing panels, wiremix-style bars, animated (typing
banner, blinking cursor, bars fill on load). Stats are a live snapshot baked in
at build time — re-run to refresh. Edit the DATA block or palette below.
"""
import json
import os
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

STATIC = bool(os.environ.get("STATIC"))   # STATIC=1 → no animation (for local preview)

# ---- palette (Tokyo Night) --------------------------------------------------
BG     = "#1a1b26"; BAR = "#232433"; FG = "#c0caf5"; DIM = "#565f89"
BORDER = "#3b4261"; GREEN = "#9ece6a"; CYAN = "#7dcfff"; BLUE = "#7aa2f7"
MAGENTA= "#bb9af7"; YELLOW = "#e0af68"; RED = "#f7768e"; ORANGE = "#ff9e64"

# ---- DATA: edit me ----------------------------------------------------------
HANDLE = "fuego770"
NAME   = "fuego770"
ABOUT  = ["SOC analyst in training · blue-team · systems",
          "Python · Rust · ESP32 · Arch Linux + niri"]
SKILLS = [("Python", 85, BLUE), ("Rust", 45, ORANGE), ("C/ESP32", 65, YELLOW),
          ("Linux", 90, CYAN), ("Security", 82, RED)]
WIP    = [("fraud-kit", 60), ("crypto-fw", 90)]          # writeups live in `lab`
PINS   = [("soc-prep", "SOC analyst reference dossiers"),
          ("Track", "PC usage tracker + graphs (py)"),
          ("duinfosecpractical", "infosec practicals (py)")]
NAV    = [("repos", f"https://github.com/{HANDLE}?tab=repositories", BLUE),
          ("lab",   f"https://github.com/{HANDLE}/lab",              MAGENTA),
          ("soc-prep", f"https://github.com/{HANDLE}/soc-prep",      CYAN)]
# Fallback stats used if `gh` is offline (last known good: 2026-12-08)
FALLBACK = {"contrib": 102, "commits": 16, "private": 81, "repos": 16, "stars": 1,
            "cur": 1, "longest": 3,
            "langs": [("HTML", 52.1, "#e34c26"), ("Python", 23.3, "#3572A5"),
                      ("TeX", 16.9, "#3D6117"), ("JavaScript", 1.9, "#f1e05a"),
                      ("Rust", 1.9, "#dea584")]}
# -----------------------------------------------------------------------------

def compute_streaks(days):
    """days: list of (date, count) sorted ascending. -> (current, longest)."""
    cur = 0
    for dt, c in reversed(days):
        if c > 0:
            cur += 1
        elif cur == 0 and days and dt == days[-1][0]:
            continue                      # today not committed yet doesn't break
        else:
            break
    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    return cur, longest

def _check():
    assert compute_streaks([("d1", 1), ("d2", 1), ("d3", 0), ("d4", 1)]) == (1, 2)
    assert compute_streaks([("d1", 0), ("d2", 1), ("d3", 1)]) == (2, 2)
_check()

def fetch_stats():
    q = """query($login:String!){user(login:$login){
      repositories(first:100,ownerAffiliations:OWNER,isFork:false){totalCount
        nodes{stargazerCount languages(first:6,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}"""
    try:
        out = subprocess.run(["gh", "api", "graphql", "-F", f"login={HANDLE}",
                              "-f", f"query={q}"], capture_output=True, text=True,
                             timeout=30, check=True).stdout
        u = json.loads(out)["data"]["user"]
        repos = u["repositories"]["nodes"]
        langs = {}
        for r in repos:
            for e in r["languages"]["edges"]:
                n = e["node"]["name"]
                langs.setdefault(n, [0, e["node"]["color"] or DIM])
                langs[n][0] += e["size"]
        tot = sum(v[0] for v in langs.values()) or 1
        toplangs = [(n, round(v[0] / tot * 100, 1), v[1])
                    for n, v in sorted(langs.items(), key=lambda x: -x[1][0])[:5]]
        cc = u["contributionsCollection"]; cal = cc["contributionCalendar"]
        days = sorted((d["date"], d["contributionCount"])
                      for w in cal["weeks"] for d in w["contributionDays"])
        cur, longest = compute_streaks(days)
        return {"contrib": cal["totalContributions"],
                "commits": cc["totalCommitContributions"],
                "private": cc["restrictedContributionsCount"],
                "repos": u["repositories"]["totalCount"],
                "stars": sum(r["stargazerCount"] for r in repos),
                "cur": cur, "longest": longest, "langs": toplangs}
    except Exception as e:                # offline / gh missing → last known good
        print(f"  ! gh fetch failed ({e}); using fallback stats")
        return FALLBACK

S = fetch_stats()

# ---- geometry ---------------------------------------------------------------
FS, LH, X0, TOP = 15.5, 27, 24, 36
CELL = FS * 0.60                 # monospace advance (approx, for positioning)
Y0 = TOP + 34
W = 760
BAR_X = X0 + 11 * CELL          # where bar rows' bars start
BAR_W = 300                     # bar pixel width
FONT = ("ui-monospace,'SF Mono','JetBrains Mono','Cascadia Code',Menlo,"
        "Consolas,'DejaVu Sans Mono',monospace")

def esc(t): return escape(str(t))

# A line is a callable(y)->svg, built by these helpers; blanks are None.
def txt(*segs):
    def r(y):
        inner = "".join(f'<tspan fill="{c}">{esc(t)}</tspan>' for t, c in segs)
        return (f'<text x="{X0}" y="{y}" xml:space="preserve" font-size="{FS}">'
                f'{inner}</text>')
    return r

def prompt(cmd, cmd_color=CYAN):
    return txt((HANDLE, GREEN), ("@arch", BLUE), (" ~ $ ", DIM), (cmd, cmd_color))

def typed_prompt(cmd):
    """First line: prompt, command typed out under a clip, blinking cursor."""
    prefix = len(f"{HANDLE}@arch ~ $ ")
    cx = X0 + prefix * CELL
    cw = len(cmd) * CELL
    steps = ";".join(str(round(cw * i / len(cmd), 1)) for i in range(len(cmd) + 1))
    if STATIC:
        return prompt(cmd)
    def r(y):
        return (
            f'<text x="{X0}" y="{y}" xml:space="preserve" font-size="{FS}">'
            f'<tspan fill="{GREEN}">{HANDLE}</tspan><tspan fill="{BLUE}">@arch</tspan>'
            f'<tspan fill="{DIM}"> ~ $ </tspan></text>'
            f'<clipPath id="type"><rect x="{cx:.1f}" y="{y-FS}" height="{FS+4}" width="0">'
            f'<animate attributeName="width" values="0;{steps}" keyTimes="'
            + ";".join(f"{i/(len(cmd)+1):.3f}" for i in range(len(cmd) + 2))
            + f'" dur="1.3s" calcMode="discrete" fill="freeze"/></rect></clipPath>'
            f'<text x="{cx:.1f}" y="{y}" font-size="{FS}" fill="{CYAN}" '
            f'clip-path="url(#type)">{esc(cmd)}</text>'
            f'<rect x="{cx + cw:.1f}" y="{y-FS+1:.1f}" width="9" height="{FS+2}" '
            f'fill="{FG}"><animate attributeName="opacity" values="1;1;0;0" '
            f'keyTimes="0;0.5;0.5;1" dur="1.06s" repeatCount="indefinite"/></rect>')
    return r

def bar(label, pct, color, value, suffix=None, i=0):
    w = round(BAR_W * pct / 100)
    def r(y):
        s = (f'<text x="{X0}" y="{y}" font-size="{FS}" fill="{DIM}">{esc(label)}</text>'
             f'<rect x="{BAR_X:.1f}" y="{y-13}" width="{BAR_W}" height="15" rx="3" '
             f'fill="{BORDER}" opacity="0.4"/>'
             f'<rect x="{BAR_X:.1f}" y="{y-13}" width="{w if STATIC else 0}" height="15" rx="3" fill="{color}">'
             + ("" if STATIC else
                f'<animate attributeName="width" values="0;{w}" dur="1s" '
                f'begin="{0.3 + i*0.12:.2f}s" calcMode="spline" keyTimes="0;1" '
                f'keySplines="0.2 0.8 0.2 1" fill="freeze"/>') + '</rect>'
             f'<text x="{BAR_X + BAR_W + 12:.1f}" y="{y}" font-size="{FS}" '
             f'fill="{YELLOW}">{esc(value)}</text>')
        if suffix:
            s += (f'<text x="{BAR_X + BAR_W + 70:.1f}" y="{y}" font-size="{FS}" '
                  f'fill="{CYAN}">{esc(suffix)}</text>')
        return s
    return r

def box(lines_in):
    CW = 56
    out = [txt(("┌" + "─" * CW + "┐", BORDER))]
    for segs in lines_in:
        used = sum(len(t) for t, _ in segs)
        pad = CW - 2 - used
        out.append(txt(("│  ", BORDER), *segs, (" " * pad + " │", BORDER)))
    out.append(txt(("└" + "─" * CW + "┘", BORDER)))
    return out

# ---- compose the page -------------------------------------------------------
L = [None, typed_prompt("whoami"), None]
L += box([[(NAME, BLUE)]] + [[(a, FG)] for a in ABOUT])
L += [None, prompt("skills --mixer")]
L += [bar(lab, p, c, f"{p}%", i=i) for i, (lab, p, c) in enumerate(SKILLS)]
L += [None, prompt("wip --status")]
L += [bar(lab, p, MAGENTA, f"{p}%", "writeup →", i=i) for i, (lab, p) in enumerate(WIP)]
L += [None, prompt("stats --year")]
L += [txt(("  contributions ", DIM), (S["contrib"], GREEN), ("   commits ", DIM),
          (S["commits"], FG), ("   private ", DIM), (S["private"], MAGENTA),
          ("   repos ", DIM), (S["repos"], FG)),
      txt(("  streak  current ", DIM), (f"{S['cur']}d", ORANGE), ("   longest ", DIM),
          (f"{S['longest']}d", ORANGE), ("   stars ", DIM), (S["stars"], YELLOW))]
L += [None, prompt("languages --top")]
L += [bar(n, p, col, f"{p}%", i=i) for i, (n, p, col) in enumerate(S["langs"])]
L += [None, prompt("ls projects/")]
namew = max(len(r) for r, _ in PINS)
L += [txt(("  → ", CYAN), (r.ljust(namew + 3), FG), (d, DIM)) for r, d in PINS]
L += [None, txt(("github.com/" + HANDLE, MAGENTA), ("   [ repos · lab · soc-prep ↓ ]", DIM))]

H = int(Y0 + LH * (len(L) - 1) + 20 + 38)

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
    f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
    f'<rect width="{W}" height="{TOP}" fill="{BAR}"/>',
    f'<rect y="{TOP-10}" width="{W}" height="10" fill="{BAR}"/>',
    f'<circle cx="22" cy="18" r="6" fill="{RED}"/>',
    f'<circle cx="42" cy="18" r="6" fill="{YELLOW}"/>',
    f'<circle cx="62" cy="18" r="6" fill="{GREEN}"/>',
    f'<text x="{W/2}" y="23" text-anchor="middle" fill="{DIM}" font-size="13">'
    f'{HANDLE}@arch — ~/profile</text>',
]
for i, ln in enumerate(L):
    if ln:
        parts.append(ln(Y0 + i * LH))
sy = H - 22
parts.append(f'<rect y="{sy-15}" width="{W}" height="37" fill="{BAR}"/>')
parts.append(f'<text x="{X0}" y="{sy+5}" xml:space="preserve" font-size="13">'
             f'<tspan fill="{GREEN}"> q </tspan><tspan fill="{DIM}"> quit   </tspan>'
             f'<tspan fill="{GREEN}"> ↑↓ </tspan><tspan fill="{DIM}"> nav   </tspan>'
             f'<tspan fill="{GREEN}"> ⏎ </tspan><tspan fill="{DIM}"> open</tspan></text>')
parts.append('</svg>')

out = Path(__file__).with_name("terminal-card.svg")
out.write_text("\n".join(parts), encoding="utf-8")

# ---- nav buttons (small, clickable via markdown links in the README) --------
navdir = out.with_name("nav"); navdir.mkdir(exist_ok=True)
for label, _url, color in NAV:
    bw = int(len(label) * FS * 0.62 + 44)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{bw}" height="34" '
           f'viewBox="0 0 {bw} 34" font-family="{FONT}">'
           f'<rect x="0.5" y="0.5" width="{bw-1}" height="33" rx="7" fill="{BAR}" '
           f'stroke="{color}" stroke-opacity="0.6"/>'
           f'<text x="{bw/2}" y="22" text-anchor="middle" font-size="14" '
           f'fill="{color}">{esc(label)}</text></svg>')
    (navdir / f"{label}.svg").write_text(svg, encoding="utf-8")

print(f"wrote {out} ({H}px, {len(L)} lines) + {len(NAV)} nav buttons | "
      f"stats: {S['contrib']} contrib, {S['repos']} repos")
