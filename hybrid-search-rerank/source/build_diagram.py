"""Builds ../docs/hybrid-rerank-flow.svg: animated data-flow diagram (same style as the
Agent Bricks architecture diagram). Run: python3 build_diagram.py"""
import pathlib

W, H = 1200, 740
C = {"blue": "#60a5fa", "gold": "#f2b53c", "cyan": "#38bdf8", "green": "#34d399",
     "purple": "#a78bfa", "orange": "#fb923c", "pink": "#f472b6"}
o = []                                           # SVG pieces

# ---------- defs: gradients, glow, arrow heads (same palette as the architecture diagram) ----------
d = ['<defs>']
for n, c in C.items():
    d.append(f'<linearGradient id="g-{n}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c}" stop-opacity=".20"/><stop offset="1" stop-color="{c}" stop-opacity=".04"/></linearGradient>')
    d.append(f'<marker id="ar-{n}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1,1 L9,5 L1,9 z" fill="{c}"/></marker>')
d.append('<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070d1f"/><stop offset=".55" stop-color="#0c1634"/><stop offset="1" stop-color="#0a0f26"/></linearGradient>')
d.append('<linearGradient id="title" x1="0" x2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#f7d27a"/></linearGradient>')
d.append('<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
d.append('<radialGradient id="orbA" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#3878ff" stop-opacity=".30"/><stop offset="1" stop-color="#3878ff" stop-opacity="0"/></radialGradient>')
d.append('<radialGradient id="orbB" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f2b53c" stop-opacity=".20"/><stop offset="1" stop-color="#f2b53c" stop-opacity="0"/></radialGradient>')
d.append('<filter id="shadow" x="-10%" y="-10%" width="125%" height="135%"><feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="#000" flood-opacity=".35"/></filter>')
d.append('</defs>')
o += d
o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
o.append('<ellipse cx="170" cy="60" rx="420" ry="230" fill="url(#orbA)"><animate attributeName="opacity" values=".7;1;.7" dur="7s" repeatCount="indefinite"/></ellipse>')
o.append(f'<ellipse cx="1040" cy="690" rx="420" ry="240" fill="url(#orbB)"><animate attributeName="opacity" values="1;.6;1" dur="8s" repeatCount="indefinite"/></ellipse>')
grid = "".join(f'<path d="M{x},0V{H}"/>' for x in range(0, W, 40)) + "".join(f'<path d="M0,{y}H{W}"/>' for y in range(0, H, 40))
o.append(f'<g stroke="#ffffff" stroke-opacity=".022">{grid}</g>')

def text(x, y, s, size=12, weight=400, fill="#b9c5e6", anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def pill(x, y, w, label, color):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="20" rx="10" fill="{color}" fill-opacity=".14" stroke="{color}" stroke-opacity=".45"/>'
            + text(x + w / 2, y + 14, label, 10, 600, color, "middle"))

def card(x, y, w, h, color, title, sub, tag, tagw, delay):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#g-{color})" stroke="{C[color]}" stroke-opacity=".55" stroke-width="1.1" filter="url(#shadow)"><animate attributeName="stroke-opacity" values=".35;.85;.35" dur="4s" begin="{delay}s" repeatCount="indefinite"/></rect>'
    s += f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="17.5" fill="none" stroke="#ffffff" stroke-opacity=".05"/>'
    s += text(x + 20, y + 30, title, 15.5, 600, "#ffffff", "start", 'letter-spacing="-0.1"')
    s += text(x + 20, y + 49, sub, 11.5, 400, "#a9b6dc")
    if tag: s += pill(x + w - tagw - 14, y + 14, tagw, tag, C[color])
    return s

def step(x, y, n):                                # numbered badge
    return (f'<circle cx="{x}" cy="{y}" r="11" fill="#0b1330" stroke="#f2b53c" stroke-opacity=".9" stroke-width="1.3"/>'
            + text(x, y + 4, n, 11.5, 700, "#f2b53c", "middle"))

def row(x, y, w, rank, cid, label, color, extra=""):   # one chunk line inside a card
    return (f'<g {extra}><rect x="{x}" y="{y}" width="{w}" height="24" rx="9" fill="#0a122b" fill-opacity=".55" stroke="{color}" stroke-opacity=".28"/>'
            + f'<circle cx="{x + 13}" cy="{y + 12}" r="8" fill="{color}" fill-opacity=".22"/>'
            + text(x + 13, y + 16, rank, 10, 800, "#ffffff", "middle")
            + text(x + 29, y + 16, cid, 11, 700, color)
            + text(x + 58, y + 16, label, 10.8, 400, "#dbe3fa") + '</g>')

def flow(path, color, dur, begin, label=None, lx=0, ly=0):
    s = f'<path d="{path}" fill="none" stroke="{C[color]}" stroke-opacity=".20" stroke-width="4.4"/>'
    s += f'<path d="{path}" fill="none" stroke="{C[color]}" stroke-width="1.8" stroke-dasharray="6 9" marker-end="url(#ar-{color})"><animate attributeName="stroke-dashoffset" from="0" to="-48" dur="1.6s" repeatCount="indefinite"/></path>'
    s += f'<circle r="5.5" fill="#fff" filter="url(#glow)"><animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/></circle>'
    s += f'<circle r="3.2" fill="{C[color]}"><animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/></circle>'
    if label: s += text(lx, ly, label, 10.5, 600, C[color], "middle")
    return s

# ---------- title ----------
o.append(text(600, 44, "Hybrid Search + Re-ranking", 28, 700, "url(#title)", "middle"))
o.append(text(600, 70, "HOW A QUESTION BECOMES AN ANSWER  ·  SIMILARITY + KEYWORD  ·  RRF  ·  LLM RE-RANKER", 11.5, 600, "#f2b53c", "middle", 'letter-spacing="2.2"'))

# ---------- dashed lane: Vector Search hybrid ----------
o.append('<rect x="222" y="96" width="480" height="440" rx="24" fill="#0d1733" fill-opacity=".45" stroke="#f2b53c" stroke-opacity=".4" stroke-dasharray="2 8" stroke-width="1.2"><animate attributeName="stroke-dashoffset" from="0" to="-40" dur="4s" repeatCount="indefinite"/></rect>')
o.append(text(244, 122, 'VECTOR SEARCH  ·  query_type="HYBRID"', 11.5, 700, "#f2b53c", "start", 'letter-spacing="1.3"'))

# 1 Question
o.append(card(20, 262, 180, 150, "blue", "Question", "typed by the user", "INPUT", 54, 0))
o.append(text(40, 322, "“Can I send back a", 12.5, 600, "#ffffff"))
o.append(text(40, 340, "laptop that I already", 12.5, 600, "#ffffff"))
o.append(text(40, 358, "opened?”", 12.5, 600, "#ffffff"))
o.append(step(26, 268, "1"))

# 2a Keyword search (BM25)
o.append(card(240, 140, 200, 178, "orange", "Keyword search", "BM25 · matches exact words", "", 0, 0.4))
kw = [("1", "c02", "Opened items: 14 days"), ("2", "c03", "Final Sale: no returns"), ("3", "c06", "Error ERR-4021 timeout")]
for i, (r, cid, lab) in enumerate(kw):
    o.append(row(256, 196 + i * 30, 170, r, cid, lab, C["orange"]))
o.append(text(256, 300, "finds “opened”, “returned”", 10.5, 500, C["orange"]))
o.append(step(246, 146, "2"))

# 2b Similarity search (ANN)
o.append(card(240, 340, 200, 178, "green", "Similarity search", "ANN · matches meaning", "", 0, 0.8))
sim = [("1", "c01", "Unopened: 30-day refund"), ("2", "c02", "Opened items: 14 days"), ("3", "c03", "Final Sale: no returns")]
for i, (r, cid, lab) in enumerate(sim):
    o.append(row(256, 396 + i * 30, 170, r, cid, lab, C["green"]))
o.append(text(256, 500, "“send back” ≈ “return”", 10.5, 500, C["green"]))
o.append(step(246, 346, "2"))

# 3 RRF merge
o.append(card(474, 200, 214, 262, "purple", "Merge with RRF", "Reciprocal Rank Fusion", "HYBRID", 56, 1.2))
o.append(text(494, 218 + 52, "score = 1/(60+rank) from", 11, 500, "#d7def5"))
o.append(text(494, 218 + 67, "each list, then added", 11, 500, "#d7def5"))
mg = [("1", "c02", "high in both lists"), ("2", "c03", "keyword + weak meaning"), ("3", "c01", "meaning only"), ("4", "c06", "keyword noise")]
for i, (r, cid, lab) in enumerate(mg):
    o.append(row(490, 306 + i * 30, 184, r, cid, lab, C["purple"]))
o.append(text(581, 440, "best results go to re-rank", 10.5, 600, C["purple"], "middle"))
o.append(step(480, 206, "3"))

# 4 Re-ranker
o.append(card(732, 150, 232, 340, "pink", "LLM re-ranker", "reads question + each chunk", "SMARTER", 66, 1.6))
o.append(text(752, 228, "BEFORE", 10.5, 700, "#8793b8", "start", 'letter-spacing="1.4"'))
o.append(text(906, 228, "AFTER", 10.5, 700, C["pink"], "start", 'letter-spacing="1.4"'))
before = [("c02", 0), ("c03", 1), ("c01", 2), ("c06", 3)]
after = [("c02", 0), ("c01", 1), ("c03", 2)]
bx, ax, rw = 748, 886, 76
for cid, i in before:
    y = 238 + i * 44
    col = "#8793b8" if cid != "c06" else "#f87171"
    o.append(f'<rect x="{bx}" y="{y}" width="{rw}" height="32" rx="9" fill="#0d1733" fill-opacity=".75" stroke="{col}" stroke-opacity=".55"/>' + text(bx + rw / 2, y + 21, cid, 12, 700, "#d7def5", "middle"))
for cid, i in after:
    y = 238 + i * 44
    o.append(f'<rect x="{ax}" y="{y}" width="{rw}" height="32" rx="9" fill="{C["pink"]}" fill-opacity=".16" stroke="{C["pink"]}" stroke-opacity=".8"/>' + text(ax + rw / 2, y + 21, cid, 12, 700, "#ffffff", "middle"))
# connectors before -> after (c03 and c01 swap, c06 dropped)
def link(i_from, i_to, color):
    y1, y2 = 238 + i_from * 44 + 16, 238 + i_to * 44 + 16
    p = f"M{bx + rw},{y1} C{bx + rw + 30},{y1} {ax - 30},{y2} {ax},{y2}"
    return f'<path d="{p}" fill="none" stroke="{color}" stroke-width="2" stroke-dasharray="6 6" marker-end="url(#ar-pink)"><animate attributeName="stroke-dashoffset" from="0" to="-48" dur="1.6s" repeatCount="indefinite"/></path>'
o.append(link(0, 0, C["pink"])); o.append(link(1, 2, C["pink"])); o.append(link(2, 1, C["pink"]))
o.append(f'<text x="{ax + rw / 2}" y="{238 + 3 * 44 + 21}" font-size="11" font-weight="700" fill="#f87171" text-anchor="middle">dropped<animate attributeName="opacity" values=".35;1;.35" dur="2.4s" repeatCount="indefinite"/></text>')
o.append(text(848, 440, "c01 moves up: it answers", 10.5, 600, C["pink"], "middle"))
o.append(text(848, 455, "the question, c03 does not", 10.5, 600, C["pink"], "middle"))
o.append(text(848, 476, "keep the best 3", 10.5, 600, "#ffffff", "middle"))
o.append(step(738, 156, "4"))

# 5 Answer
o.append(card(1000, 232, 180, 176, "gold", "Answer", "grounded in top 3", "OUTPUT", 58, 2.0))
for i, t in enumerate(["LLM answers using", "only c02, c01, c03", "and cites the chunk", "id, e.g. [c02]"]):
    o.append(text(1020, 298 + i * 18, t, 11.5, 400, "#b9c5e6"))
o.append(step(1006, 238, "5"))

# ---------- flows ----------
o.append(flow("M200,337 C222,337 224,229 240,229", "blue", 2.6, 0))
o.append(flow("M200,337 C222,337 224,429 240,429", "blue", 2.6, 0.2))
o.append(flow("M440,229 C458,229 456,310 474,310", "orange", 2.2, 0.8))
o.append(flow("M440,429 C458,429 456,352 474,352", "green", 2.2, 1.0))
o.append(flow("M688,331 L732,331", "purple", 1.4, 1.6, "top results", 706, 314))
o.append(flow("M964,320 C976,320 986,320 1000,320", "pink", 1.2, 2.2))

# ---------- explanation strip ----------
def note(x, color, title, lines):
    s = f'<rect x="{x}" y="568" width="560" height="110" rx="18" fill="url(#g-{color})" stroke="{C[color]}" stroke-opacity=".45" stroke-width="1.1" filter="url(#shadow)"/>'
    s += f'<circle cx="{x + 24}" cy="594" r="4" fill="{C[color]}"/>'
    s += text(x + 38, 599, title, 15, 600, "#ffffff", "start", 'letter-spacing="-0.1"')
    for i, t in enumerate(lines):
        s += text(x + 24, 624 + i * 18, t, 12, 400, "#aab7de")
    return s
o.append(note(20, "purple", "Hybrid search = two searches, one list", [
    "Similarity finds chunks with the same meaning, keywords find the exact words.",
    "RRF merges the two ranked lists: a chunk high in BOTH lists wins.",
    "One parameter in Databricks Vector Search: query_type=\"HYBRID\"."]))
o.append(note(620, "pink", "Re-ranking = read question and chunk together", [
    "Search compares question and chunk separately (fast, rough).",
    "The re-ranker reads them together (slower, sharper) and sorts the short list again.",
    "Run it only on the top few results: one LLM call per question."]))
o.append(text(20, 714, "Chunk ids and ranks are illustrative. Built-in Vector Search re-ranker is not enabled on this Free Edition workspace, so an LLM re-ranks.", 10.5, 600, "#6b7aa6"))
o.append(text(1180, 714, "Data Architect Studio", 10.5, 600, "#6b7aa6", "end"))

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="-apple-system, BlinkMacSystemFont, \'SF Pro Text\', \'SF Pro Display\', \'Helvetica Neue\', Helvetica, Arial, sans-serif" role="img" '
       f'aria-label="Animated data flow: a question goes to keyword search and similarity search, the two lists are merged with RRF, an LLM re-ranker sorts the top results, and the best three chunks produce the answer">'
       f'<title>Hybrid search and re-ranking data flow</title>' + "".join(o) + '</svg>')
out = pathlib.Path(__file__).resolve().parent.parent / "docs" / "hybrid-rerank-flow.svg"
out.write_text(svg)
print("wrote", out, len(svg), "bytes")
