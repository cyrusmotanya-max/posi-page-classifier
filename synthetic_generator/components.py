"""Page pieces shared by every document type: letterhead, logo, stamps, signature.

Each returns an HTML string. Variation comes from the facility's house style
(accent colour, font, logo) plus random choices drawn from the rng, so two
documents from one hospital look related and two hospitals look different.
"""

import html
import math
import os

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
HANDS = ["Caveat", "HomemadeApple", "DancingScript", "MrsSaintDelafield", "LaBelleAurore",
         "ReenieBeanie"]


_FACES = None


def font_faces():
    # Embedded as data URIs: pages are loaded with set_content, whose blank
    # origin is not allowed to read local font files.
    global _FACES
    if _FACES is None:
        import base64
        _FACES = "\n".join(
            f"@font-face {{ font-family: '{h}'; src: url(data:font/ttf;base64,"
            f"{base64.b64encode(open(os.path.join(FONT_DIR, h + '.ttf'), 'rb').read()).decode()}); }}"
            for h in HANDS)
    return _FACES


def esc(s):
    return html.escape(str(s))


# ---------------------------------------------------------------- logo

def logo_svg(kind, color, size=54):
    s = size
    shapes = {
        "cross": f'<rect x="{s*.38}" y="{s*.12}" width="{s*.24}" height="{s*.76}" fill="{color}"/>'
                 f'<rect x="{s*.12}" y="{s*.38}" width="{s*.76}" height="{s*.24}" fill="{color}"/>',
        "caduceus": f'<line x1="{s/2}" y1="{s*.08}" x2="{s/2}" y2="{s*.92}" stroke="{color}" stroke-width="{s*.06}"/>'
                    f'<path d="M{s*.3},{s*.3} C{s*.7},{s*.4} {s*.3},{s*.55} {s*.7},{s*.65} M{s*.7},{s*.3} '
                    f'C{s*.3},{s*.4} {s*.7},{s*.55} {s*.3},{s*.65}" stroke="{color}" fill="none" stroke-width="{s*.05}"/>'
                    f'<path d="M{s*.5},{s*.15} L{s*.15},{s*.1} L{s*.5},{s*.22} L{s*.85},{s*.1} Z" fill="{color}"/>',
        "heart": f'<path d="M{s/2},{s*.85} C{s*.05},{s*.55} {s*.1},{s*.12} {s/2},{s*.32} '
                 f'C{s*.9},{s*.12} {s*.95},{s*.55} {s/2},{s*.85} Z" fill="{color}"/>'
                 f'<polyline points="{s*.2},{s*.52} {s*.38},{s*.52} {s*.45},{s*.4} {s*.55},{s*.65} '
                 f'{s*.62},{s*.52} {s*.8},{s*.52}" stroke="white" fill="none" stroke-width="{s*.04}"/>',
        "circle": f'<circle cx="{s/2}" cy="{s/2}" r="{s*.44}" fill="none" stroke="{color}" stroke-width="{s*.07}"/>'
                  f'<rect x="{s*.43}" y="{s*.24}" width="{s*.14}" height="{s*.52}" fill="{color}"/>'
                  f'<rect x="{s*.24}" y="{s*.43}" width="{s*.52}" height="{s*.14}" fill="{color}"/>',
        "shield": f'<path d="M{s/2},{s*.06} L{s*.88},{s*.2} L{s*.82},{s*.62} L{s/2},{s*.94} L{s*.18},{s*.62} '
                  f'L{s*.12},{s*.2} Z" fill="{color}"/><rect x="{s*.44}" y="{s*.28}" width="{s*.12}" '
                  f'height="{s*.42}" fill="white"/><rect x="{s*.29}" y="{s*.43}" width="{s*.42}" height="{s*.12}" fill="white"/>',
        "leaf": f'<path d="M{s*.15},{s*.85} C{s*.1},{s*.35} {s*.45},{s*.1} {s*.9},{s*.1} '
                f'C{s*.9},{s*.55} {s*.6},{s*.9} {s*.15},{s*.85} Z" fill="{color}"/>'
                f'<line x1="{s*.15}" y1="{s*.85}" x2="{s*.7}" y2="{s*.3}" stroke="white" stroke-width="{s*.04}"/>',
    }
    if kind == "none" or kind not in shapes:
        return ""
    return f'<svg width="{s}" height="{s}" viewBox="0 0 {s} {s}">{shapes[kind]}</svg>'


# ---------------------------------------------------------------- letterhead

def letterhead(f, rng, variant=None):
    """Six letterhead layouts. Returns (html, layout name)."""
    v = variant or rng.choice(["centered", "left", "banner", "split", "right", "stacked"])
    a = f.address
    addr = f"{esc(a['line'])}, {esc(a['area'])}, {esc(a['city'])}"
    contact = f"Tel: {esc(f.phone)} &nbsp;&bull;&nbsp; {esc(f.email)}"
    logo = logo_svg(f.logo, f.accent if v != "banner" else "white")
    reg = f"<div class='reg'>Reg. No: {esc(f.reg_no)}</div>" if rng.random() < 0.6 else ""
    if v == "centered":
        body = (f"<div class='lh lh-c'>{logo}<div class='fname'>{esc(f.name).upper()}</div>"
                f"<div class='faddr'>{addr}</div><div class='faddr'>{contact}</div>{reg}</div>")
    elif v == "left":
        body = (f"<div class='lh lh-l'><div class='lh-logo'>{logo}</div><div><div class='fname'>{esc(f.name)}</div>"
                f"<div class='faddr'>{addr}</div><div class='faddr'>{contact}</div>{reg}</div></div>")
    elif v == "banner":
        body = (f"<div class='lh lh-b' style='background:{f.accent}'>{logo}<div><div class='fname'>{esc(f.name)}</div>"
                f"<div class='faddr'>{addr} &nbsp;&bull;&nbsp; {contact}</div></div></div>")
    elif v == "right":
        body = (f"<div class='lh lh-rt'><div><div class='fname'>{esc(f.name)}</div><div class='faddr'>{addr}</div>"
                f"<div class='faddr'>{contact}</div>{reg}</div><div>{logo}</div></div>")
    elif v == "stacked":
        body = (f"<div class='lh lh-st'><div class='fname'>{esc(f.name).upper()}</div>{logo}"
                f"<div class='faddr'>{addr} &nbsp;|&nbsp; {contact}</div>{reg}</div>")
    else:
        body = (f"<div class='lh lh-s'><div class='lh-l2'>{logo}<div class='fname'>{esc(f.name)}</div></div>"
                f"<div class='lh-r2'>{addr.replace(', ', '<br>')}<br>{contact.replace(' &nbsp;&bull;&nbsp; ', '<br>')}</div></div>")
    return body, v


# ---------------------------------------------------------------- stamps

def round_stamp(f, date_text, rng, label=None):
    """Circular rubber stamp: facility name round the rim, date in the middle."""
    r = rng.randint(58, 70)
    rot = rng.uniform(-25, 25)
    op = rng.uniform(0.55, 0.85)
    uid = rng.randint(0, 10 ** 9)
    rim = esc(f.name.upper())
    mid = esc(label or rng.choice(["RECEIVED", "PAID", "ACCOUNTS", "RECORDS", "CASHIER"]))
    return f"""<svg class='stamp' width='{2*r+8}' height='{2*r+8}' style='transform:rotate({rot:.0f}deg);opacity:{op:.2f}'>
      <defs><path id='rim{uid}' d='M {r+4},{r+4} m -{r-12},0 a {r-12},{r-12} 0 1,1 {2*(r-12)},0 a {r-12},{r-12} 0 1,1 -{2*(r-12)},0'/></defs>
      <circle cx='{r+4}' cy='{r+4}' r='{r}' fill='none' stroke='{f.stamp_color}' stroke-width='3'/>
      <circle cx='{r+4}' cy='{r+4}' r='{r-22}' fill='none' stroke='{f.stamp_color}' stroke-width='1.5'/>
      <text font-family='Arial' font-size='{max(8, 13 - len(rim)//6)}' font-weight='bold' fill='{f.stamp_color}' letter-spacing='1'>
        <textPath href='#rim{uid}'>{rim} &#9733;</textPath></text>
      <text x='{r+4}' y='{r-2}' text-anchor='middle' font-family='Arial' font-size='11' font-weight='bold' fill='{f.stamp_color}'>{mid}</text>
      <text x='{r+4}' y='{r+14}' text-anchor='middle' font-family='Courier New' font-size='11' fill='{f.stamp_color}'>{esc(date_text)}</text>
    </svg>"""


def box_stamp(text, color, rng):
    """Rectangular stamp such as PAID or CASH RECEIVED."""
    rot = rng.uniform(-18, 12)
    op = rng.uniform(0.5, 0.85)
    return (f"<div class='boxstamp' style='color:{color};border-color:{color};"
            f"transform:rotate({rot:.0f}deg);opacity:{op:.2f}'>{esc(text)}</div>")


# ---------------------------------------------------------------- signature

def signature(name, rng, with_line=True, caption=None):
    """A handwritten-looking signature over a line and printed name."""
    hand = rng.choice(HANDS)
    parts = name.replace("Dr. ", "").split()
    text = rng.choice([parts[-1], f"{parts[0][0]}. {parts[-1]}", parts[0], " ".join(parts)])
    size = rng.randint(22, 34)
    rot = rng.uniform(-8, 4)
    ink = rng.choice(["#1a2a6c", "#111111", "#0b3d91", "#222244"])
    sig = (f"<div class='sig' style=\"font-family:'{hand}';font-size:{size}px;color:{ink};"
           f"transform:rotate({rot:.0f}deg)\">{esc(text)}</div>")
    if not with_line:
        return sig
    cap = f"<div class='sigcap'>{esc(caption)}</div>" if caption else ""
    return f"<div class='sigblock'>{sig}<div class='sigline'></div><div class='signame'>{esc(name)}</div>{cap}</div>"


# ---------------------------------------------------------------- page shell

BASE_CSS = """
body { margin:0; background:white; }
.page { width: 780px; min-height: 1010px; padding: 34px 38px; box-sizing: border-box; position: relative;
        color: #1a1a1a; font-size: 12.5px; line-height: 1.4; }
.lh { margin-bottom: 14px; }
.lh .fname { font-weight: bold; font-size: 20px; }
.lh .faddr { font-size: 11px; color: #333; }
.lh .reg { font-size: 10px; color: #555; }
.lh-c { text-align: center; border-bottom: 2px solid var(--accent); padding-bottom: 8px; }
.lh-c .fname { color: var(--accent); letter-spacing: 1px; }
.lh-l { display: flex; gap: 14px; align-items: center; border-bottom: 1px solid #999; padding-bottom: 8px; }
.lh-l .fname { color: var(--accent); font-size: 22px; }
.lh-b { display: flex; gap: 14px; align-items: center; color: white; padding: 12px 16px; margin: -34px -38px 16px; }
.lh-b .faddr { color: #eef; }
.lh-s { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 3px double var(--accent); padding-bottom: 8px; }
.lh-l2 { display: flex; gap: 10px; align-items: center; } .lh-l2 .fname { color: var(--accent); font-size: 21px; }
.lh-r2 { text-align: right; font-size: 11px; color: #333; }
.lh-rt { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #333; padding-bottom: 8px; text-align: left; }
.lh-rt .fname { color: var(--accent); font-size: 22px; }
.lh-st { text-align: center; border-top: 4px solid var(--accent); border-bottom: 1px solid var(--accent); padding: 6px 0; }
.lh-st .fname { font-size: 19px; letter-spacing: 3px; }
.doctitle { text-align: center; font-weight: bold; font-size: 16px; letter-spacing: 2px; margin: 12px 0 10px; }
table { border-collapse: collapse; width: 100%; }
.stamp { position: absolute; }
.boxstamp { position: absolute; border: 3px solid; padding: 4px 12px; font: bold 22px Arial; letter-spacing: 3px; }
.sigblock { display: inline-block; min-width: 200px; text-align: center; }
.sig { height: 38px; line-height: 38px; white-space: nowrap; }
.sigline { border-top: 1px solid #333; margin-top: 2px; }
.signame { font-size: 11px; } .sigcap { font-size: 10px; color: #555; }
"""


def page(f, body, extra_css="", st=None):
    """Wrap a document body. `st` is its drawn layout (synth/layout.py), applied last."""
    if st is not None:
        import layout
        extra_css = extra_css + layout.css(st, f.accent)
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>
{font_faces()}
:root {{ --accent: {f.accent}; }}
{BASE_CSS}
.page {{ font-family: {f.font}; }}
{extra_css}
</style></head><body><div class='page'>{body}</div></body></html>"""
