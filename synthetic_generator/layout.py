"""Per-document layout, drawn at random so no two documents need share one.

A layout is a set of interchangeable parts (letterhead, information block,
table, headings, title, signature position, page border, receipt design) plus
continuous settings (font size, margins, line spacing, title size).

Two disjoint pools:
  train   used for training and validation documents; parts combine freely
  test    parts that never occur in the train pool; only held-out test
          documents (variant "c") use them, so the test set is a design the
          models have never seen

`holdout` drops some train-pool parts, for the layout check in notebook 03b:
train on documents without them, validate on documents that have them.
"""

from components import esc

POOLS = {
    "letterhead": {"train": ["centered", "left", "banner", "right", "stacked"], "test": ["split"]},
    "info": {"train": ["twocol", "boxes", "inline", "grid3"], "test": ["ruled"]},
    "table": {"train": ["a", "b", "d", "e"], "test": ["c"]},
    "heading": {"train": ["caps", "underline", "bar"], "test": ["titlerule"]},
    "title": {"train": ["plain", "boxed", "reverse", "spaced"], "test": ["double"]},
    "sig_pos": {"train": ["left", "right", "center"], "test": ["left", "right"]},
    "border": {"train": ["none", "none", "thin", "double"], "test": ["none"]},
    "receipt": {"train": ["booklet", "pos", "slipbox", "carbon"], "test": ["table"]},
    "slip": {"train": ["a", "b", "d"], "test": ["c"]},
}

# Parts held out of training for the layout check (all from the train pool).
CHECK_HOLDOUT = {"letterhead": ["right", "stacked"], "info": ["inline", "grid3"], "table": ["d", "e"],
                 "heading": ["bar"], "title": ["reverse", "spaced"], "receipt": ["slipbox", "carbon"],
                 "slip": ["d"]}


def draw(rng, variant):
    pool = "test" if variant == "c" else "train"
    st = {k: rng.choice(v[pool]) for k, v in POOLS.items()}
    st.update(pool=pool, font_size=round(rng.uniform(11, 14), 1), pad_x=rng.randint(24, 60),
              pad_y=rng.randint(22, 48), line_height=round(rng.uniform(1.25, 1.6), 2),
              title_size=rng.randint(14, 20), title_align=rng.choice(["center", "center", "left", "right"]),
              gap=rng.randint(6, 18))
    return st


# The structural parts each kind of document actually shows. The layout check
# groups documents by these only; table, title and heading styles vary freely.
def _structural(family):
    if family == "receipt":
        return ["receipt"]
    if family == "slip":
        return ["slip"]
    if family.startswith("letter_") or family.startswith("none_"):
        return ["letterhead"]
    return ["letterhead", "info"]


def check_group(family, st):
    """'seen', 'unseen' or 'mixed', for the layout check in notebook 03b.

    seen: every structural part is one the check trains on. unseen: every
    structural part is held out. mixed: some of each, left out of the check.
    """
    held = [st[k] in CHECK_HOLDOUT.get(k, []) for k in _structural(family)]
    return "unseen" if all(held) else ("seen" if not any(held) else "mixed")


def info_block(rows, st):
    """Patient and document details, in one of five arrangements."""
    kind = st["info"]
    if kind == "boxes":
        cells = "".join(f"<td><span class='k'>{esc(k)}</span><br>{esc(v)}</td>" for k, v in rows)
        return f"<table class='ib-boxes'><tr>{cells}</tr></table>"
    if kind == "inline":
        return "<div class='ib-inline'>" + " &nbsp;&nbsp; ".join(
            f"<span><b>{esc(k)}:</b> {esc(v)}</span>" for k, v in rows) + "</div>"
    if kind == "grid3":
        cells = "".join(f"<div><span class='k'>{esc(k)}</span><div class='v'>{esc(v)}</div></div>" for k, v in rows)
        return f"<div class='ib-grid3'>{cells}</div>"
    if kind == "ruled":
        return "<div class='ib-ruled'>" + "".join(
            f"<div class='r'><span class='k'>{esc(k)}</span><span class='v'>{esc(v)}</span></div>" for k, v in rows) + "</div>"
    half = (len(rows) + 1) // 2
    col = lambda rs: "".join(f"<tr><td class='k'>{esc(k)}:</td><td>{esc(v)}</td></tr>" for k, v in rs)
    return (f"<table class='ib-twocol'><tr><td><table>{col(rows[:half])}</table></td>"
            f"<td><table>{col(rows[half:])}</table></td></tr></table>")


def title(text, st):
    return f"<div class='doctitle t-{st['title']}'>{esc(text)}</div>"


def heading_class(st):
    return f"h-{st['heading']}"


def css(st, accent):
    border = {"none": "none", "thin": "1px solid #999", "double": f"4px double {accent}"}[st["border"]]
    sig = {"left": "flex-start", "right": "flex-end", "center": "center"}[st["sig_pos"]]
    return f"""
.page {{ font-size: {st['font_size']}px; line-height: {st['line_height']}; padding: {st['pad_y']}px {st['pad_x']}px;
         outline: {border}; outline-offset: -10px; }}
.lh-b {{ margin: -{st['pad_y']}px -{st['pad_x']}px 16px !important; }}
.doctitle {{ font-size: {st['title_size']}px; text-align: {st['title_align']}; margin: {st['gap']}px 0; }}
.t-boxed {{ border: 2px solid #333; display: inline-block; padding: 3px 14px; }}
.t-reverse {{ background: var(--accent); color: white; padding: 4px 10px; }}
.t-spaced {{ letter-spacing: 5px; font-weight: normal; }}
.t-double {{ border-top: 3px double #333; border-bottom: 3px double #333; padding: 3px 0; }}
.sigarea, .signoff {{ display: flex !important; justify-content: {sig}; gap: 40px; align-items: center; }}
.ib-twocol {{ width: 100%; margin: 6px 0 {st['gap']}px; }} .ib-twocol td {{ padding: 1px 6px 1px 0; vertical-align: top; }}
.ib-twocol .k {{ font-weight: bold; white-space: nowrap; }} .ib-twocol > tbody > tr > td {{ width: 50%; }}
.ib-boxes {{ width: 100%; margin: 6px 0 {st['gap']}px; font-size: 0.92em; }}
.ib-boxes td {{ border: 1px solid #888; padding: 4px 6px; vertical-align: top; }}
.ib-boxes .k {{ font-size: 0.8em; color: #444; text-transform: uppercase; }}
.ib-inline {{ margin: 6px 0 {st['gap']}px; line-height: 1.8; }}
.ib-grid3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px 14px; margin: 6px 0 {st['gap']}px; }}
.ib-grid3 .k {{ font-size: 0.78em; color: #555; text-transform: uppercase; }} .ib-grid3 .v {{ border-bottom: 1px solid #bbb; }}
.ib-ruled {{ margin: 6px 0 {st['gap']}px; }} .ib-ruled .r {{ display: flex; border-bottom: 1px dotted #777; padding: 2px 0; }}
.ib-ruled .k {{ width: 38%; font-style: italic; }} .ib-ruled .v {{ font-weight: bold; }}
.h-caps {{ font-weight: bold; text-transform: uppercase; margin-top: 9px; }}
.h-underline {{ font-weight: bold; text-decoration: underline; margin-top: 9px; }}
.h-bar {{ font-weight: bold; background: #e6e6e6; padding: 2px 6px; margin-top: 10px; }}
.h-titlerule {{ font-weight: bold; border-left: 4px solid var(--accent); padding-left: 6px; margin-top: 10px; }}
.it-d th {{ text-align: left; border-bottom: 1px solid #333; }} .it-d tr:nth-child(even) td {{ background: #f2f2f2; }}
.it-e {{ border: 1px solid #555; }} .it-e th {{ background: #d9d9d9; border: 1px solid #555; }} .it-e td {{ border-left: 1px solid #555; border-right: 1px solid #555; }}
"""
