"""
Generates brewing.affairs PDF — real broadsheet newspaper layout (350×500mm,
Newspaper Club digital broadsheet, 6 text columns).
Sections: Front Page · Canada · Toronto · United States · India · Hyderabad ·
          Markets · AI & Tech · Global Business · Sports & Entertainment ·
          Opinion & Leisure · Puzzles · Journal Tearout (back page)
Inputs: .tmp/news_data.json
Outputs: .tmp/brewing_affairs.pdf
Usage: python tools/generate_pdf.py
"""
import hashlib
import json
import random
import re
import requests
from datetime import datetime
from io import BytesIO
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, Frame, FrameBreak, HRFlowable, KeepInFrame, KeepTogether,
    NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table,
    TableStyle, Image as RLImage,
)
from reportlab.platypus.doctemplate import ActionFlowable

TMP_DIR   = Path(".tmp")
IMG_DIR   = TMP_DIR / "images"

# ── BROADSHEET GEOMETRY ──────────────────────────────────────────────────────
# 350×500mm = Newspaper Club "digital broadsheet" — the short-run newsprint
# sheet; flat duplex printing, so any even page count works.
PAGE_W, PAGE_H = 350 * mm, 500 * mm
M_SIDE = 15 * mm
M_TOP  = 14 * mm
M_BOT  = 16 * mm
N_COLS = 6
GUTTER = 5 * mm
CONTENT_W = PAGE_W - 2 * M_SIDE                       # 320mm
COL_W  = (CONTENT_W - (N_COLS - 1) * GUTTER) / N_COLS # ~49.2mm classic news column
BODY_H = PAGE_H - M_TOP - M_BOT                       # 470mm
MAST_H = 44 * mm    # front page masthead band
HERO_H = 118 * mm   # front page hero story band

# ── EDITOR REVIEW HOOK ────────────────────────────────────────────────────────
# Set to True when the editor approval workflow is built (5-10 consumer milestone).
# When enabled, replace this stub with a call to the editor review pipeline.
EDITOR_REVIEW_ENABLED = False

def editor_review_hook(news: dict) -> dict:
    """
    Placeholder for future editor approval workflow.
    At 5-10 consumers: aggregate top stories across all issues, present to editor,
    return approved/modified news dict before PDF generation.
    """
    if not EDITOR_REVIEW_ENABLED:
        return news
    # TODO: POST news summary to editor dashboard; await approval; return edited news
    raise NotImplementedError("Editor review pipeline not yet implemented.")

BLACK = colors.HexColor("#0A0A0A")
GRAY  = colors.HexColor("#555555")
LGRAY = colors.HexColor("#BBBBBB")
DGRAY = colors.HexColor("#333333")
WHITE = colors.white
GREEN = colors.HexColor("#1a6b1a")
RED   = colors.HexColor("#8b1a1a")

DEFAULT_CUSTOMER = {
    "name": "Shashank",
    "when": "morning",
    "countries": ["canada", "united_states", "india"],
    "cities": ["toronto", "hyderabad"],
    "topics": ["ai_tech", "markets", "global_business"],
    "fun": ["sports_entertainment"],
    "tone": "analytical",
    "keep_out": [],
}

SECTION_LABELS = {
    "canada":               "CANADA",
    "toronto":              "TORONTO & ONTARIO",
    "united_states":        "UNITED STATES",
    "india":                "INDIA",
    "hyderabad":            "HYDERABAD & TELANGANA",
    "markets":              "MARKETS & INVESTMENTS",
    "ai_tech":              "ARTIFICIAL INTELLIGENCE & TECHNOLOGY",
    "global_business":      "GLOBAL BUSINESS",
    "sports_entertainment": "SPORTS & ENTERTAINMENT",
    "following":            "PEOPLE & COMPANIES YOU FOLLOW",
}

MAX_ARTICLES = 14  # per section (fetch_news caps at 14)

QUOTES = [
    ("The man who does not read has no advantage over the man who cannot read.", "Mark Twain"),
    ("Reading is to the mind what exercise is to the body.", "Joseph Addison"),
    ("A newspaper is a mirror reflecting the world.", "Anonymous"),
    ("Attention is the rarest and purest form of generosity.", "Simone Weil"),
    ("You are what you pay attention to.", "Epictetus (paraphrase)"),
]


# ── STYLES ────────────────────────────────────────────────────────────────────

def make_styles(depth: str = "mix") -> dict:
    """Headlines readers get bigger, airier type — the paper reads at a glance.
    Detailed/mix keep the classic dense broadsheet setting."""
    big = depth == "headlines"
    body_fs,  body_ld  = (11, 13.5) if big else (9, 10.5)
    bsm_fs,   bsm_ld   = (10, 12)   if big else (8, 9.5)
    hl_fs,    hl_ld    = (20, 22)   if big else (16, 17)
    hsm_fs,   hsm_ld   = (13, 15)   if big else (11, 12)
    return {
        "masthead": ParagraphStyle(
            "masthead", fontName="Times-Bold", fontSize=64,
            textColor=BLACK, alignment=TA_CENTER, leading=66,
        ),
        "masthead_sub": ParagraphStyle(
            "masthead_sub", fontName="Times-Roman", fontSize=9,
            textColor=GRAY, alignment=TA_CENTER, leading=11, spaceAfter=1*mm,
        ),
        "greeting": ParagraphStyle(
            "greeting", fontName="Times-Italic", fontSize=10,
            textColor=GRAY, alignment=TA_CENTER, leading=13, spaceAfter=1*mm,
        ),
        "hero_headline": ParagraphStyle(
            "hero_headline", fontName="Times-Bold", fontSize=30,
            textColor=BLACK, alignment=TA_LEFT, leading=32, spaceAfter=2*mm,
        ),
        "section_flag": ParagraphStyle(
            "section_flag", fontName="Times-Bold", fontSize=10,
            textColor=BLACK, alignment=TA_LEFT, leading=12,
            spaceBefore=1*mm, spaceAfter=0.5*mm, letterSpacing=3,
        ),
        "headline": ParagraphStyle(
            "headline", fontName="Times-Bold", fontSize=hl_fs,
            textColor=BLACK, alignment=TA_LEFT, leading=hl_ld,
            spaceBefore=1*mm, spaceAfter=1*mm,
        ),
        "headline_sm": ParagraphStyle(
            "headline_sm", fontName="Times-Bold", fontSize=hsm_fs,
            textColor=BLACK, alignment=TA_LEFT, leading=hsm_ld,
            spaceBefore=0.5*mm, spaceAfter=0.5*mm,
        ),
        "byline": ParagraphStyle(
            "byline", fontName="Times-Roman", fontSize=7,
            textColor=GRAY, alignment=TA_LEFT, leading=8.5, spaceAfter=1*mm,
        ),
        "body": ParagraphStyle(
            "body", fontName="Times-Roman", fontSize=body_fs,
            textColor=BLACK, alignment=TA_JUSTIFY, leading=body_ld, spaceAfter=1.5*mm,
        ),
        "body_sm": ParagraphStyle(
            "body_sm", fontName="Times-Roman", fontSize=bsm_fs,
            textColor=DGRAY, alignment=TA_JUSTIFY, leading=bsm_ld, spaceAfter=0,
        ),
        "caption": ParagraphStyle(
            "caption", fontName="Times-Italic", fontSize=7.5,
            textColor=GRAY, alignment=TA_LEFT, leading=9, spaceAfter=1.5*mm,
        ),
        "index_head": ParagraphStyle(
            "index_head", fontName="Times-Bold", fontSize=9,
            textColor=BLACK, alignment=TA_LEFT, leading=11, letterSpacing=1,
        ),
        "index_item": ParagraphStyle(
            "index_item", fontName="Times-Roman", fontSize=8,
            textColor=DGRAY, alignment=TA_LEFT, leading=11,
        ),
        "opinion_label": ParagraphStyle(
            "opinion_label", fontName="Times-Bold", fontSize=9,
            textColor=WHITE, alignment=TA_CENTER, leading=11,
        ),
        "opinion_source": ParagraphStyle(
            "opinion_source", fontName="Times-Roman", fontSize=8.5,
            textColor=GRAY, alignment=TA_LEFT, leading=10, spaceAfter=1*mm,
        ),
        "opinion_headline": ParagraphStyle(
            "opinion_headline", fontName="Times-Bold", fontSize=12,
            textColor=BLACK, alignment=TA_LEFT, leading=14, spaceAfter=1.5*mm,
        ),
        "opinion_body": ParagraphStyle(
            "opinion_body", fontName="Times-Roman", fontSize=9.5,
            textColor=BLACK, alignment=TA_JUSTIFY, leading=12, spaceAfter=0,
        ),
        "games_header": ParagraphStyle(
            "games_header", fontName="Times-Bold", fontSize=12,
            textColor=BLACK, alignment=TA_LEFT, leading=14,
            spaceBefore=2*mm, spaceAfter=1*mm,
        ),
        "games_instruction": ParagraphStyle(
            "games_instruction", fontName="Times-Italic", fontSize=9,
            textColor=GRAY, alignment=TA_LEFT, leading=11.5, spaceAfter=1.5*mm,
        ),
        "scramble_word": ParagraphStyle(
            "scramble_word", fontName="Times-Bold", fontSize=12,
            textColor=BLACK, alignment=TA_LEFT, leading=15,
        ),
        "scramble_hint": ParagraphStyle(
            "scramble_hint", fontName="Times-Italic", fontSize=9,
            textColor=GRAY, alignment=TA_LEFT, leading=11.5, spaceAfter=2*mm,
        ),
        "journal_header": ParagraphStyle(
            "journal_header", fontName="Times-Bold", fontSize=20,
            textColor=BLACK, alignment=TA_LEFT, leading=24, spaceAfter=1*mm,
        ),
        "journal_date": ParagraphStyle(
            "journal_date", fontName="Times-Roman", fontSize=10,
            textColor=GRAY, alignment=TA_LEFT, leading=13, spaceAfter=4*mm,
        ),
        "tear_line": ParagraphStyle(
            "tear_line", fontName="Times-Roman", fontSize=8,
            textColor=LGRAY, alignment=TA_CENTER, leading=10,
        ),
        "quote_text": ParagraphStyle(
            "quote_text", fontName="Times-Italic", fontSize=10,
            textColor=DGRAY, alignment=TA_CENTER, leading=13, spaceAfter=1*mm,
        ),
        "quote_attr": ParagraphStyle(
            "quote_attr", fontName="Times-Roman", fontSize=8,
            textColor=GRAY, alignment=TA_CENTER, leading=10,
        ),
    }


# ── IMAGES ────────────────────────────────────────────────────────────────────

def _cached_image_path(image_url: str):
    """Download & cache an article image. Returns Path or None."""
    if not image_url:
        return None
    try:
        IMG_DIR.mkdir(parents=True, exist_ok=True)
        fname = IMG_DIR / (hashlib.md5(image_url.encode()).hexdigest()[:16] + ".jpg")
        if not fname.exists():
            resp = requests.get(image_url, timeout=6,
                                headers={"User-Agent": "Mozilla/5.0"}, stream=True)
            if resp.status_code != 200:
                return None
            raw = BytesIO(resp.content)
            img = PILImage.open(raw).convert("RGB")
            img.save(str(fname), "JPEG", quality=85)
        return fname
    except Exception:
        return None


def col_image(image_url: str, cols: int = 1, max_h_mm: float = None):
    """Column-spanning image flowable sized to `cols` columns. None on failure."""
    fname = _cached_image_path(image_url)
    if not fname:
        return None
    try:
        with PILImage.open(str(fname)) as img:
            iw, ih = img.size
        if iw < 300:  # too small to print at column width
            return None
        target_w = cols * COL_W + (cols - 1) * GUTTER
        disp_w = target_w
        disp_h = ih * (target_w / iw)
        cap_h  = (max_h_mm * mm) if max_h_mm else 1.2 * target_w
        if disp_h > cap_h:  # very tall image: fit by height instead
            disp_h = cap_h
            disp_w = iw * (cap_h / ih)
        rl_img = RLImage(str(fname), width=disp_w, height=disp_h)
        rl_img.hAlign = "LEFT"
        return rl_img
    except Exception:
        return None


def rule(width=None, thickness=0.75, color=BLACK):
    return HRFlowable(width=width or "100%", thickness=thickness,
                      color=color, spaceAfter=1*mm, spaceBefore=0)


def thin_rule():
    return HRFlowable(width="100%", thickness=0.3, color=LGRAY,
                      spaceAfter=1*mm, spaceBefore=0.5*mm)


def _desc(article: dict, limit: int) -> str:
    """Prefer the Claude-expanded digest; fall back to the RSS description.
    Truncate at a sentence boundary so no paragraph ends mid-word."""
    text = (article.get("description_long") or article.get("description") or "")
    if len(text) <= limit:
        return text
    cut = text[:limit]
    dot = cut.rfind(". ")
    if dot > limit * 0.5:
        return cut[:dot + 1]
    sp = cut.rfind(" ")            # never end mid-word
    return (cut[:sp] if sp > 0 else cut).rstrip(",;:—- ") + "…"


def _plain(text: str) -> str:
    """Strip stray markdown that AI summaries occasionally leak."""
    text = re.sub(r"^#+\s*", "", text.strip())
    return text.replace("**", "").replace("*", "")


def _byline(article: dict) -> str:
    src  = article.get("source", "")
    date = (article.get("published_at") or "")[:10]
    return f"{src}  ·  {date}" if date else src


# ── SECTION BUILDER (column flow) ─────────────────────────────────────────────

def build_section(story: list, articles: list, title: str, styles: dict,
                  max_articles: int = MAX_ARTICLES, max_images: int = 3,
                  lead_cap: int = 1400, sec_cap: int = 900):
    """Newspaper section flowing through the 6-column frames: flag + lead
    (with column image) + secondaries. Sections start mid-column like a real paper.
    Image count and text caps follow the reader's brew style."""
    if not articles:
        return

    lead = articles[0]
    story.append(KeepTogether([
        rule(thickness=1.2),
        Paragraph(title, styles["section_flag"]),
        rule(thickness=0.4),
        Paragraph(lead["title"], styles["headline"]),
        Paragraph(_byline(lead), styles["byline"]),
    ]))
    img = col_image(lead.get("image_url", "")) if max_images > 0 else None
    if img:
        story.append(img)
        story.append(Paragraph(lead.get("source", ""), styles["caption"]))
    d = _desc(lead, lead_cap)
    if d:
        story.append(Paragraph(d, styles["body"]))

    images_used = 1 if img else 0
    for a in articles[1:max_articles]:
        story.append(KeepTogether([
            thin_rule(),
            Paragraph(a["title"], styles["headline_sm"]),
            Paragraph(_byline(a), styles["byline"]),
        ]))
        if images_used < max_images and a.get("image_url"):
            a_img = col_image(a["image_url"], cols=1, max_h_mm=45)
            if a_img:
                story.append(a_img)
                story.append(Paragraph(a.get("source", ""), styles["caption"]))
                images_used += 1
        d = _desc(a, sec_cap)
        if d:
            story.append(Paragraph(d, styles["body"]))
    story.append(Spacer(1, 2*mm))


# ── FRONT PAGE ────────────────────────────────────────────────────────────────

def _pick_hero(arts: dict, ordered_keys: list) -> tuple:
    """Pick the first section whose lead has a usable image; pop that article.
    Returns (article, section_key) — article is removed from its section."""
    for key in ordered_keys:
        section = arts.get(key) or []
        for i, a in enumerate(section[:3]):
            if a.get("image_url") and _cached_image_path(a["image_url"]):
                return section.pop(i), key
    for key in ordered_keys:
        if arts.get(key):
            return arts[key].pop(0), key
    return None, None


def build_front_page(story: list, arts: dict, styles: dict, greeting: str,
                     hero_keys: list, title_fn, hero_cap: int = 1800):
    """Masthead band → hero band (30pt story + 3-col image) → news flow begins
    in the 6 columns below and continues onto inner pages."""
    date_str = datetime.now().strftime("%A, %B %d, %Y").upper()

    # Masthead band
    story.append(rule(thickness=2))
    story.append(Paragraph("BREWING.AFFAIRS", styles["masthead"]))
    story.append(Paragraph(date_str, styles["masthead_sub"]))
    story.append(rule(thickness=2))
    story.append(Paragraph(greeting, styles["greeting"]))
    story.append(FrameBreak())

    # Hero band
    hero, hero_key = _pick_hero(arts, hero_keys)
    hero_content = []
    if hero:
        img = col_image(hero.get("image_url", ""), cols=3, max_h_mm=100)
        text_col = [
            Paragraph(title_fn(hero_key), styles["section_flag"]),
            Paragraph(hero["title"], styles["hero_headline"]),
            Paragraph(_byline(hero), styles["byline"]),
            Paragraph(_desc(hero, hero_cap), styles["body"]),
        ]
        if img:
            img_w = 3 * COL_W + 2 * GUTTER
            img_cell = [img, Paragraph(hero.get("source", ""), styles["caption"])]
            hero_tbl = Table([[text_col, img_cell]],
                             colWidths=[CONTENT_W - img_w - GUTTER, img_w + GUTTER])
            hero_tbl.setStyle(TableStyle([
                ("VALIGN",        (0, 0), (-1, -1), "TOP"),
                ("RIGHTPADDING",  (0, 0), (0, -1),  GUTTER),
                ("LEFTPADDING",   (0, 0), (-1, -1), 0),
                ("RIGHTPADDING",  (1, 0), (1, -1),  0),
                ("TOPPADDING",    (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            hero_content = [hero_tbl]
        else:
            hero_content = text_col
        hero_content.append(rule(thickness=0.75))
    story.append(KeepInFrame(CONTENT_W, HERO_H - 3 * mm, hero_content, mode="shrink"))
    story.append(FrameBreak())


def build_index_box(story: list, section_keys: list, title_fn, styles: dict):
    """'Inside this issue' box — first block of the front page column flow."""
    items = [Paragraph("INSIDE THIS ISSUE", styles["index_head"]),
             HRFlowable(width="100%", thickness=0.5, color=BLACK, spaceAfter=1*mm)]
    for k in section_keys:
        items.append(Paragraph(title_fn(k), styles["index_item"]))
    items += [Paragraph("OPINION · LEFT / CENTER / RIGHT", styles["index_item"]),
              Paragraph("PUZZLES & GAMES", styles["index_item"]),
              Paragraph("YOUR JOURNAL · BACK PAGE", styles["index_item"])]
    box = Table([[items]], colWidths=[COL_W])
    box.setStyle(TableStyle([
        ("BOX",           (0, 0), (-1, -1), 1, BLACK),
        ("TOPPADDING",    (0, 0), (-1, -1), 2*mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2*mm),
        ("LEFTPADDING",   (0, 0), (-1, -1), 2*mm),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 2*mm),
    ]))
    story.append(box)
    story.append(Spacer(1, 2*mm))


# ── MARKETS ───────────────────────────────────────────────────────────────────

def build_markets_data(story: list, market_data: dict, styles: dict,
                       extended: bool = True):
    """Market data as column-width blocks inside the news flow — a narrow
    markets data column like a real paper. No page break needed.
    `extended=False` (text-first readers) keeps only the indices table."""
    md = market_data or {}
    if not md:
        return

    lbl = ParagraphStyle("mlbl", fontName="Times-Bold", fontSize=7.5,
                         textColor=WHITE, leading=9)
    val = ParagraphStyle("mval", fontName="Times-Roman", fontSize=8.5,
                         textColor=BLACK, leading=10.5, alignment=TA_RIGHT)
    tkr = ParagraphStyle("mtkr", fontName="Times-Bold", fontSize=8.5,
                         textColor=BLACK, leading=10.5, alignment=TA_LEFT)
    val_name = ParagraphStyle("mvalname", fontName="Times-Roman", fontSize=8.5,
                              textColor=BLACK, leading=10.5, alignment=TA_LEFT)
    band_head = ParagraphStyle("bandhead", fontName="Times-Bold", fontSize=9,
                               textColor=BLACK, leading=11, spaceBefore=1.5*mm,
                               spaceAfter=1*mm, letterSpacing=1)

    tbl_style_base = TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), DGRAY),
        ("GRID",          (0, 0), (-1, -1), 0.3, LGRAY),
        ("BOX",           (0, 0), (-1, -1), 0.5, BLACK),
        ("TOPPADDING",    (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING",   (0, 0), (-1, -1), 2),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 2),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ])

    # Live indices — one column-width table
    indices = md.get("indices", [])
    if indices:
        as_of = md.get("as_of", datetime.now().strftime("%Y-%m-%d"))
        rows = [[Paragraph("INDEX", lbl), Paragraph("PRICE", lbl), Paragraph("TODAY", lbl)]]
        for idx in indices:
            chg     = idx["change_pct"]
            sign    = "+" if chg >= 0 else ""
            chg_hex = "#1a6b1a" if chg >= 0 else "#8b1a1a"
            rows.append([
                Paragraph(idx["name"], val_name),
                Paragraph(f"{idx['price']:,.2f}", val),
                Paragraph(f'<font color="{chg_hex}">{sign}{chg:.2f}%</font>', val),
            ])
        tbl = Table(rows, colWidths=[COL_W * 0.46, COL_W * 0.30, COL_W * 0.24])
        tbl.setStyle(tbl_style_base)
        story.append(KeepTogether([
            Paragraph(f"LIVE MARKETS · {as_of}", band_head), tbl]))

    # Top gainers — one column-width table
    gainers = md.get("top_gainers", []) if extended else []
    if gainers:
        month = md.get("month", datetime.now().strftime("%B %Y"))
        rows = [[Paragraph("TICKER", lbl), Paragraph("MTD", lbl), Paragraph("QTD", lbl)]]
        for g in gainers:
            qpct  = g["qtr_pct"]
            qsign = "+" if qpct >= 0 else ""
            qhex  = "#1a6b1a" if qpct >= 0 else "#8b1a1a"
            rows.append([
                Paragraph(g["ticker"], tkr),
                Paragraph(f'<font color="#1a6b1a">+{g["month_pct"]:.1f}%</font>', val),
                Paragraph(f'<font color="{qhex}">{qsign}{qpct:.1f}%</font>', val),
            ])
        tbl = Table(rows, colWidths=[COL_W * 0.40, COL_W * 0.30, COL_W * 0.30])
        tbl.setStyle(tbl_style_base)
        story.append(KeepTogether([
            Paragraph(f"TOP GAINERS · {month.upper()}", band_head), tbl]))

    # Small-cap movers — stacked entries (price journey + why)
    small_movers = md.get("small_cap_movers", []) if extended else []
    if small_movers:
        story.append(Paragraph("SMALL-CAP WATCH · 30%+ MONTHLY GAIN", band_head))
        for m_ in small_movers:
            story.append(KeepTogether([
                Paragraph(
                    f"{m_['ticker']}  ·  ${m_['start_price']:.2f} → "
                    f"${m_['current_price']:.2f}  ·  "
                    f'<font color="#1a6b1a">+{m_["month_pct"]:.1f}%</font>',
                    tkr),
                Paragraph(m_.get("explanation", "")[:220], styles["body_sm"]),
                Spacer(1, 1*mm),
            ]))
    story.append(Spacer(1, 1.5*mm))


# ── MARKET CHARTS (matplotlib, ink-on-paper) ─────────────────────────────────

def _plt():
    """Lazy matplotlib import — charts degrade to tables when unavailable."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams.update({
            "font.family": "serif", "font.size": 7,
            "axes.edgecolor": "#0A0A0A", "axes.linewidth": 0.6,
            "xtick.color": "#555555", "ytick.color": "#555555",
            "text.color": "#0A0A0A", "axes.labelcolor": "#0A0A0A",
        })
        return plt
    except Exception:
        return None


def _chart_image(fig, plt, cols: int = 1):
    """Render a matplotlib figure to a column-spanning RLImage."""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    buf.seek(0)
    with PILImage.open(buf) as im:
        iw, ih = im.size
    buf.seek(0)
    w = cols * COL_W + (cols - 1) * GUTTER
    img = RLImage(buf, width=w, height=ih * (w / iw))
    img.hAlign = "LEFT"
    return img


_MONO_LINES = ["-", "--", ":", "-."]  # line styles carry the legend in mono print


def _line_chart(plt, series: dict, title: str, pct: bool):
    """One column-width line chart. series = {label: [[date, value], ...]}."""
    fig, ax = plt.subplots(figsize=(2.4, 1.5))
    for i, (label, pts) in enumerate(list(series.items())[:4]):
        if not pts or len(pts) < 2:
            continue
        ys = [p[1] for p in pts]
        if pct:
            base = ys[0] or 1
            ys = [(y / base - 1) * 100 for y in ys]
        ax.plot(range(len(ys)), ys, _MONO_LINES[i % 4],
                color="#0A0A0A", linewidth=0.9, label=label)
    if not ax.lines:
        plt.close(fig)
        return None
    ax.set_title(title, fontsize=7.5, fontweight="bold", loc="left")
    ax.grid(True, linewidth=0.3, color="#BBBBBB", linestyle=":")
    ax.set_xticks([])
    if pct:
        ax.axhline(0, color="#555555", linewidth=0.4)
        ax.set_ylabel("% (30 days)", fontsize=6)
    ax.legend(fontsize=5.5, frameon=False, handlelength=1.6)
    return fig


def build_market_charts(story: list, market_data: dict, extras: dict,
                        styles: dict, visuals: str = "balanced"):
    """Real charts from 30-day history: one composite indices chart for every
    reader (except text-first); 'More charts & figures' adds FX charts."""
    if visuals == "text_first":
        return
    plt = _plt()
    if not plt:
        return
    history = (market_data or {}).get("history") or {}
    if history:
        fig = _line_chart(plt, history, "30 DAYS · MAJOR INDICES", pct=True)
        if fig:
            story.append(KeepTogether([_chart_image(fig, plt)]))
            story.append(Spacer(1, 1.5*mm))
    if visuals == "more":
        for fx in (extras or {}).get("fx_history", [])[:2]:
            pts = fx.get("series") or []
            if len(pts) < 2:
                continue
            fig = _line_chart(plt, {fx.get("pair", "FX"): pts},
                              f"30 DAYS · {fx.get('pair', 'FX').upper()}", pct=False)
            if fig:
                story.append(KeepTogether([_chart_image(fig, plt)]))
                story.append(Spacer(1, 1.5*mm))


# ── ALMANAC (weather + exchange rates, front-page panel) ─────────────────────

def build_almanac_box(story: list, extras: dict, styles: dict):
    """Boxed weather + currency panel under the index box — the practical
    numbers an immigrant reader checks daily."""
    weather = (extras or {}).get("weather") or []
    fx      = (extras or {}).get("fx") or []
    if not weather and not fx:
        return
    items = [Paragraph("THE ALMANAC", styles["index_head"]),
             HRFlowable(width="100%", thickness=0.5, color=BLACK, spaceAfter=1*mm)]
    for w in weather[:4]:
        items.append(Paragraph(
            f"<b>{w['city']}</b> — {w['temp_c']:.0f}°C, {w['desc'].lower()} "
            f"({w['lo']:.0f}–{w['hi']:.0f}°)", styles["index_item"]))
    if weather and fx:
        items.append(Spacer(1, 1*mm))
    for r in fx[:4]:
        items.append(Paragraph(
            f"<b>{r['pair']}</b>  ·  {r['rate']:,.2f}", styles["index_item"]))
    box = Table([[items]], colWidths=[COL_W])
    box.setStyle(TableStyle([
        ("BOX",           (0, 0), (-1, -1), 1, BLACK),
        ("TOPPADDING",    (0, 0), (-1, -1), 2*mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2*mm),
        ("LEFTPADDING",   (0, 0), (-1, -1), 2*mm),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 2*mm),
    ]))
    story.append(box)
    story.append(Spacer(1, 2*mm))


# ── SCOREBOARD (real results in the sports section) ──────────────────────────

def build_scores_table(story: list, scores: dict, styles: dict):
    """Latest results as a compact scoreboard at the top of the sports section."""
    band_head = ParagraphStyle("scorehead", fontName="Times-Bold", fontSize=9,
                               textColor=BLACK, leading=11, spaceBefore=1.5*mm,
                               spaceAfter=1*mm, letterSpacing=1)
    for sport, results in scores.items():
        if not results:
            continue
        block = [Paragraph(f"{sport.upper()} · LATEST RESULTS", band_head)]
        for r_ in results[:5]:
            block.append(Paragraph(r_.get("match", ""), styles["headline_sm"]))
            sub = "  ·  ".join(x for x in (r_.get("league"), r_.get("status")) if x)
            if sub:
                block.append(Paragraph(sub, styles["byline"]))
        story.append(KeepTogether(block))
        story.append(Spacer(1, 1.5*mm))


# ── OPINION (column flow) ─────────────────────────────────────────────────────

def build_opinion_flow(story: list, opinion: dict, styles: dict):
    """Left / Center / Right perspectives as column-width blocks in the flow."""
    story.append(KeepTogether([
        rule(thickness=1.2),
        Paragraph("OPINION · LEFT / CENTER / RIGHT", styles["section_flag"]),
        rule(thickness=0.4),
        Paragraph("Three sources. One story. You decide.",
                  ParagraphStyle("op_intro", parent=styles["greeting"],
                                 alignment=TA_LEFT)),
    ]))

    lean_labels = {"left": "LEFT", "center": "CENTER", "right": "RIGHT"}
    lean_colors = {
        "left":   colors.HexColor("#1a4a8a"),
        "center": colors.HexColor("#2a6e2a"),
        "right":  colors.HexColor("#8a1a1a"),
    }

    for lean in ("left", "center", "right"):
        art = opinion.get(lean)
        if not art:
            continue
        lbl_tbl = Table([[Paragraph(lean_labels[lean], styles["opinion_label"])]],
                        colWidths=[COL_W])
        lbl_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), lean_colors[lean]),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(KeepTogether([
            lbl_tbl,
            Spacer(1, 1.5*mm),
            Paragraph(art.get("source", ""), styles["opinion_source"]),
            Paragraph(art["title"][:160], styles["opinion_headline"]),
        ]))
        story.append(Paragraph(
            _plain(art.get("ai_summary", art.get("description", "")))[:900],
            styles["opinion_body"]))
        story.append(Spacer(1, 2*mm))


# ── SUDOKU ────────────────────────────────────────────────────────────────────

def _valid(board, r, c, n):
    if n in board[r]:
        return False
    if n in [board[i][c] for i in range(9)]:
        return False
    br, bc = 3 * (r // 3), 3 * (c // 3)
    for i in range(br, br + 3):
        for j in range(bc, bc + 3):
            if board[i][j] == n:
                return False
    return True


def _fill(board):
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                nums = list(range(1, 10))
                random.shuffle(nums)
                for n in nums:
                    if _valid(board, r, c, n):
                        board[r][c] = n
                        if _fill(board):
                            return True
                        board[r][c] = 0
                return False
    return True


def generate_sudoku(difficulty: str = "medium") -> list:
    """Return a 9x9 puzzle with 0s for blanks."""
    solution = [[0] * 9 for _ in range(9)]
    _fill(solution)
    puzzle = [row[:] for row in solution]
    remove = {"easy": 35, "medium": 45, "hard": 55}[difficulty]
    cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(cells)
    for r, c in cells[:remove]:
        puzzle[r][c] = 0
    return puzzle


def build_sudoku_table(puzzle: list, styles: dict) -> Table:
    cell_size = 10 * mm
    cell_style = ParagraphStyle(
        "sudoku_cell", fontName="Times-Bold", fontSize=13,
        textColor=BLACK, alignment=TA_CENTER, leading=15,
    )
    data = [
        [Paragraph(str(puzzle[r][c]) if puzzle[r][c] else "", cell_style) for c in range(9)]
        for r in range(9)
    ]
    tbl = Table(data, colWidths=[cell_size] * 9, rowHeights=[cell_size] * 9)
    tbl.setStyle(TableStyle([
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("GRID",          (0, 0), (-1, -1), 0.3, LGRAY),
        ("BOX",           (0, 0), (-1, -1), 1.5, BLACK),
        ("LINEAFTER",     (2, 0), (2, -1),  1.5, BLACK),
        ("LINEAFTER",     (5, 0), (5, -1),  1.5, BLACK),
        ("LINEBELOW",     (0, 2), (-1, 2),  1.5, BLACK),
        ("LINEBELOW",     (0, 5), (-1, 5),  1.5, BLACK),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
    ]))
    tbl.hAlign = "LEFT"
    return tbl


# ── WORD SCRAMBLE ─────────────────────────────────────────────────────────────

def make_word_scramble(articles: dict) -> list[dict]:
    sections = [
        ("canada",        "Canada"),
        ("toronto",       "Toronto"),
        ("united_states", "United States"),
        ("india",         "India"),
        ("hyderabad",     "Hyderabad"),
        ("ai_tech",       "AI & Tech"),
        ("markets",       "Markets"),
        ("global_business", "Global Business"),
        ("sports_entertainment", "Sports"),
    ]
    result = []
    used: set[str] = set()
    for key, label in sections:
        arts = articles.get(key, [])
        if not arts:
            continue
        title = arts[0]["title"]
        candidates = [
            w.strip(".,!?\"'()-:;").upper()
            for w in title.split()
            if len(w.strip(".,!?\"'()-:;")) >= 6
            and w.strip(".,!?\"'()-:;").isalpha()
            and w.strip(".,!?\"'()-:;").upper() not in used
        ]
        if not candidates:
            continue
        word = max(candidates, key=len)
        used.add(word)
        chars = list(word.lower())
        for _ in range(10):
            random.shuffle(chars)
            if "".join(chars).upper() != word:
                break
        result.append({"original": word, "scrambled": "".join(chars).upper(), "section": label})
    return result


GAMES_H = 190 * mm  # puzzles zone at the top of the back page


# ── GAME LIBRARY (each builder returns a column-width block) ─────────────────

def _headline_words(articles: dict, n: int, min_len: int = 5, max_len: int = 10) -> list[str]:
    """Distinct words from today's headlines, for word-based games."""
    words, used = [], set()
    for arts in articles.values():
        if not isinstance(arts, list):
            continue
        for a in arts:
            for w in a.get("title", "").split():
                w = w.strip(".,!?\"'()-:;").upper()
                if min_len <= len(w) <= max_len and w.isalpha() and w not in used:
                    used.add(w)
                    words.append(w)
                    if len(words) >= n:
                        return words
    return words


def make_word_search(articles: dict, size: int = 12, n_words: int = 8):
    """Grid + hidden headline words (across / down / diagonal)."""
    words = sorted(_headline_words(articles, n_words * 2), key=len, reverse=True)[:n_words]
    grid = [["" for _ in range(size)] for _ in range(size)]
    placed = []
    dirs = [(0, 1), (1, 0), (1, 1)]
    for word in words:
        for _ in range(60):
            dr, dc = random.choice(dirs)
            r = random.randrange(size - (len(word) - 1) * dr)
            c = random.randrange(size - (len(word) - 1) * dc)
            cells = [(r + i * dr, c + i * dc) for i in range(len(word))]
            if all(grid[x][y] in ("", word[i]) for i, (x, y) in enumerate(cells)):
                for i, (x, y) in enumerate(cells):
                    grid[x][y] = word[i]
                placed.append(word)
                break
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for r in range(size):
        for c in range(size):
            if not grid[r][c]:
                grid[r][c] = random.choice(letters)
    return grid, placed


def make_cryptogram():
    """A QUOTES entry under a shuffled substitution cipher."""
    quote, author = random.choice(QUOTES)
    alphabet = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    while True:
        shuffled = alphabet[:]
        random.shuffle(shuffled)
        if all(a != b for a, b in zip(alphabet, shuffled)):
            break
    cipher = dict(zip(alphabet, shuffled))
    text = "".join(cipher.get(ch, ch) for ch in quote.upper())
    # reveal the most frequent letter as the starter hint
    freq = {}
    for ch in quote.upper():
        if ch.isalpha():
            freq[ch] = freq.get(ch, 0) + 1
    common = max(freq, key=freq.get)
    return text, author, cipher[common], common


def make_number_target():
    """Countdown-style: 6 numbers, one target — solvable by construction."""
    numbers = random.sample([25, 50, 75, 100], 2) + [random.randint(1, 10) for _ in range(4)]
    a, b, c, d = random.sample(numbers, 4)
    target = a * b + c - d
    if not 100 <= target <= 999:
        target = a * b + c + d
    return numbers, max(101, min(target, 999))


def _game_sudoku_easy(articles, gc, styles):
    return [Paragraph("SUDOKU  ·  EASY", styles["games_header"]),
            Paragraph("Fill the grid so every row, column, and 3×3 box has digits 1–9.",
                      styles["games_instruction"]),
            build_sudoku_table(generate_sudoku("easy"), styles)]


def _game_sudoku_hard(articles, gc, styles):
    return [Paragraph("SUDOKU  ·  HARD", styles["games_header"]),
            Paragraph("Fill the grid so every row, column, and 3×3 box has digits 1–9.",
                      styles["games_instruction"]),
            build_sudoku_table(generate_sudoku("hard"), styles)]


def _game_word_scramble(articles, gc, styles):
    block = [Paragraph("WORD SCRAMBLE", styles["games_header"]),
             Paragraph("Unscramble these words from today's headlines:",
                       styles["games_instruction"])]
    for item in make_word_scramble(articles):
        block.append(Paragraph(item["scrambled"], styles["scramble_word"]))
        block.append(Paragraph(f"from: {item['section']}", styles["scramble_hint"]))
    return block


def _game_word_search(articles, gc, styles):
    grid, words = make_word_search(articles)
    if not words:
        return _game_word_scramble(articles, gc, styles)
    cell = ParagraphStyle("ws_cell", fontName="Courier-Bold", fontSize=8.5,
                          textColor=BLACK, alignment=TA_CENTER, leading=9)
    size = 7.4 * mm
    tbl = Table([[Paragraph(ch, cell) for ch in row] for row in grid],
                colWidths=[size] * len(grid), rowHeights=[size] * len(grid))
    tbl.setStyle(TableStyle([
        ("GRID",   (0, 0), (-1, -1), 0.25, LGRAY),
        ("BOX",    (0, 0), (-1, -1), 1.2, BLACK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    tbl.hAlign = "LEFT"
    return [Paragraph("WORD SEARCH", styles["games_header"]),
            Paragraph("Today's news words hide across, down, and diagonally:",
                      styles["games_instruction"]),
            tbl, Spacer(1, 1.5*mm),
            Paragraph("  ·  ".join(words), styles["scramble_hint"])]


def _game_cryptogram(articles, gc, styles):
    text, author, hint_c, hint_p = make_cryptogram()
    mono = ParagraphStyle("crypto", fontName="Courier-Bold", fontSize=10,
                          textColor=BLACK, leading=16, spaceAfter=1*mm)
    return [Paragraph("CRYPTOQUOTE", styles["games_header"]),
            Paragraph("Each letter stands for another — crack the cipher, reveal the quote. "
                      f"Hint: {hint_c} = {hint_p}.", styles["games_instruction"]),
            Paragraph(text, mono),
            Paragraph(f"— {author}", styles["scramble_hint"])]


def _game_number_target(articles, gc, styles):
    numbers, target = make_number_target()
    big = ParagraphStyle("nt_big", fontName="Times-Bold", fontSize=22,
                         textColor=BLACK, leading=26, spaceAfter=2*mm)
    return [Paragraph("NUMBER TARGET", styles["games_header"]),
            Paragraph("Reach the target using each number at most once, with + − × ÷.",
                      styles["games_instruction"]),
            Paragraph(f"TARGET · {target}", big),
            Paragraph("  ·  ".join(str(n) for n in numbers), styles["scramble_word"])]


def _game_news_quiz(articles, gc, styles):
    quiz = (gc or {}).get("news_quiz") or []
    if not quiz:
        return _game_word_scramble(articles, gc, styles)
    block = [Paragraph("THE NEWS QUIZ", styles["games_header"]),
             Paragraph("Five questions from today's paper — no peeking back:",
                       styles["games_instruction"])]
    answers = []
    for i, q in enumerate(quiz[:5], 1):
        block.append(Paragraph(f"{i}. {q.get('question', '')}", styles["games_instruction"]))
        opts = q.get("options") or []
        if opts:
            block.append(Paragraph("   " + "   ".join(
                f"{'abcd'[j]}) {o}" for j, o in enumerate(opts[:4])), styles["scramble_hint"]))
        answers.append(f"{i}:{q.get('answer', '')}")
    block.append(Spacer(1, 1.5*mm))
    block.append(Paragraph("Answers (no peeking): " + "  ".join(answers), styles["scramble_hint"]))
    return block


def _game_connections(articles, gc, styles):
    conn = (gc or {}).get("connections") or {}
    words = conn.get("words") or []
    if len(words) != 16:
        return _game_cryptogram(articles, gc, styles)
    cell = ParagraphStyle("conn_cell", fontName="Times-Bold", fontSize=8.5,
                          textColor=BLACK, alignment=TA_CENTER, leading=10)
    rows = [words[i:i + 4] for i in range(0, 16, 4)]
    tbl = Table([[Paragraph(w.upper(), cell) for w in row] for row in rows],
                colWidths=[COL_W / 4 - 1] * 4, rowHeights=[9 * mm] * 4)
    tbl.setStyle(TableStyle([
        ("GRID",   (0, 0), (-1, -1), 0.5, BLACK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 1),
    ]))
    tbl.hAlign = "LEFT"
    groups = "  ·  ".join(g.get("theme", "") for g in (conn.get("groups") or [])[:4])
    return [Paragraph("COMMON THREADS", styles["games_header"]),
            Paragraph("Sort the 16 words into four groups of four — pencil ready.",
                      styles["games_instruction"]),
            tbl, Spacer(1, 1.5*mm),
            Paragraph(f"The four themes (no peeking): {groups}", styles["scramble_hint"])]


def _game_riddles(articles, gc, styles):
    riddles = (gc or {}).get("riddles") or []
    if not riddles:
        return _game_number_target(articles, gc, styles)
    block = [Paragraph("THREE RIDDLES", styles["games_header"]),
             Paragraph("Best enjoyed with the first sip:", styles["games_instruction"])]
    answers = []
    for i, r in enumerate(riddles[:3], 1):
        block.append(Paragraph(f"{i}. {r.get('riddle', '')}", styles["games_instruction"]))
        answers.append(f"{i}:{r.get('answer', '')}")
    block.append(Spacer(1, 1.5*mm))
    block.append(Paragraph("Answers (no peeking): " + "  ".join(answers), styles["scramble_hint"]))
    return block


GAME_BUILDERS = {
    "sudoku_easy":   _game_sudoku_easy,
    "sudoku_hard":   _game_sudoku_hard,
    "word_scramble": _game_word_scramble,
    "word_search":   _game_word_search,
    "cryptogram":    _game_cryptogram,
    "number_target": _game_number_target,
    "news_quiz":     _game_news_quiz,
    "connections":   _game_connections,
    "riddles":       _game_riddles,
}
DEFAULT_GAMES = ["sudoku_easy", "sudoku_hard", "word_scramble"]


def build_games_block(story: list, articles: dict, styles: dict,
                      customer: dict = None, games_content: dict = None):
    """Three games across the broadsheet width, rotating daily through the
    reader's Games Desk picks; capped at GAMES_H so the journal tearout
    below fills deterministically."""
    chosen = [g for g in (customer or {}).get("games", []) if g in GAME_BUILDERS]
    if not chosen:
        chosen = DEFAULT_GAMES
    seed = f"{datetime.now():%Y-%m-%d}:{(customer or {}).get('name', '')}"
    rng = random.Random(seed)
    if len(chosen) > 3:
        todays = rng.sample(chosen, 3)
    else:
        todays = chosen + [g for g in DEFAULT_GAMES if g not in chosen][:3 - len(chosen)]

    # An AI game whose content is missing gets swapped for an unused
    # deterministic game — never two of the same puzzle on one page.
    _det = ["sudoku_easy", "sudoku_hard", "word_scramble",
            "word_search", "cryptogram", "number_target"]
    gc = games_content or {}
    _ok = {"news_quiz":   bool(gc.get("news_quiz")),
           "connections": len((gc.get("connections") or {}).get("words", [])) == 16,
           "riddles":     bool(gc.get("riddles"))}
    fixed = []
    for g in todays:
        if not _ok.get(g, True):
            g = next((d for d in _det if d not in todays and d not in fixed),
                     "word_scramble")
        fixed.append(g)
    todays = fixed

    content = []
    content.append(rule(thickness=1.5))
    content.append(Paragraph("PUZZLES & GAMES", styles["section_flag"]))
    content.append(rule(thickness=0.4))
    content.append(Paragraph(
        "Daily puzzles — strengthening the neural pathways that screens erode. "
        "Today's mix rotates through your Games Desk picks.",
        styles["games_instruction"]
    ))
    content.append(Spacer(1, 2*mm))

    blocks = [GAME_BUILDERS[g](articles, games_content, styles) for g in todays]
    col = CONTENT_W / 3
    layout = Table([blocks], colWidths=[col, col, col], hAlign="LEFT")
    layout.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEAFTER",     (0, 0), (1, -1),  0.3, LGRAY),
        ("RIGHTPADDING",  (0, 0), (1, -1),  5*mm),
        ("LEFTPADDING",   (1, 0), (2, -1),  5*mm),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    content.append(layout)
    story.append(KeepInFrame(CONTENT_W, GAMES_H, content, mode="shrink"))


# ── SECTION BREAKS (each section owns its own column-space) ──────────────────

class SectionBreak(ActionFlowable):
    """Start the next section at the top of a fresh column — unless the flow
    is already at a column top. Keeps every category in its own space."""
    def __init__(self):
        ActionFlowable.__init__(self, ("sectionBreak",))


class NewsDoc(BaseDocTemplate):
    def handle_sectionBreak(self):
        if not self.frame._atTop:
            self.handle_frameEnd()


def _boxed(flowables: list, width: float) -> Table:
    box = Table([[flowables]], colWidths=[width])
    box.setStyle(TableStyle([
        ("BOX",           (0, 0), (-1, -1), 0.75, BLACK),
        ("TOPPADDING",    (0, 0), (-1, -1), 2.5*mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5*mm),
        ("LEFTPADDING",   (0, 0), (-1, -1), 3*mm),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 3*mm),
    ]))
    return box


def quote_box(styles: dict, width: float = None) -> Table:
    q, attr = random.choice(QUOTES)
    return _boxed([
        Paragraph(f"“{q}”", styles["quote_text"]),
        Paragraph(f"— {attr}", styles["quote_attr"]),
    ], width or COL_W)


# ── FROM YOUR CIRCLE (friends' published thoughts & classifieds) ─────────────

def build_community_page(story: list, community: list, styles: dict):
    """The community wire: thoughts print as letters with author bylines,
    classifieds in a boxed column — the paper is the first place a published
    piece appears (paper-first), the day after it was written."""
    story.append(NextPageTemplate("feature"))
    story.append(PageBreak())

    letter_body = ParagraphStyle(
        "circle_body", parent=styles["body"], fontSize=10.5, leading=14,
        spaceAfter=1.5*mm)
    letter_by = ParagraphStyle(
        "circle_by", parent=styles["byline"], fontSize=9, spaceBefore=0.5*mm,
        spaceAfter=4*mm, alignment=TA_RIGHT)
    ad_head = ParagraphStyle(
        "circle_ad_head", fontName="Times-Bold", fontSize=10, leading=12,
        textColor=BLACK, spaceAfter=1*mm)
    ad_body = ParagraphStyle(
        "circle_ad_body", parent=styles["body_sm"], spaceAfter=3*mm)

    def _byline(p):
        loc = f", {p['location']}" if p.get("location") else ""
        return f"— {p['author']}{loc}"

    thoughts    = [p for p in community if p["kind"] != "classified"]
    classifieds = [p for p in community if p["kind"] == "classified"]

    letters = []
    for p in thoughts:
        if p.get("title"):
            letters.append(Paragraph(p["title"].upper(), styles["headline_sm"]))
        letters.append(Paragraph(p["body"], letter_body))
        letters.append(Paragraph(_byline(p), letter_by))
    if not letters:
        letters = [Paragraph("No letters today — the wire waits for your circle.",
                             styles["games_instruction"])]

    ads = [Paragraph("THE CLASSIFIEDS", styles["games_header"]),
           Paragraph("From your circle — enquire directly.",
                     styles["games_instruction"]),
           Spacer(1, 1.5*mm)]
    for p in classifieds:
        head = p.get("title") or p["body"].split(".")[0]
        if p.get("price"):
            head = f"{head}  ·  {p['price']}"
        ads.append(Paragraph(head.upper(), ad_head))
        ads.append(Paragraph(f"{p['body']} {_byline(p)}", ad_body))
    if not classifieds:
        ads.append(Paragraph("Nothing for sale today.", styles["games_instruction"]))

    story.append(rule(thickness=1.5))
    story.append(Paragraph("FROM YOUR CIRCLE", styles["section_flag"]))
    story.append(rule(thickness=0.4))
    story.append(Paragraph(
        "Published by your friends — written yesterday, printed this morning.",
        styles["games_instruction"]))
    story.append(Spacer(1, 3*mm))

    left_w  = CONTENT_W * 2 / 3
    right_w = CONTENT_W - left_w
    layout = Table([[letters, _boxed(ads, right_w - 6*mm)]],
                   colWidths=[left_w, right_w], hAlign="LEFT")
    layout.setStyle(TableStyle([
        ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ("RIGHTPADDING", (0, 0), (0, -1),  8*mm),
        ("TOPPADDING",   (0, 0), (-1, -1), 0),
    ]))
    story.append(layout)


# ── BACK PAGE (puzzles above the journal tearout) ────────────────────────────

def build_back_page(story: list, articles: dict, styles: dict,
                    customer: dict = None, games_content: dict = None):
    """Back page: puzzles zone on top, journal tearout filling the rest —
    tear along one dotted line, keep the day."""
    story.append(NextPageTemplate("feature"))
    story.append(PageBreak())
    build_games_block(story, articles, styles, customer, games_content)
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph(
        "· · · · · · · · · · · · · · · · · ·  TEAR HERE  · · · · · · · · · · · · · · · · · ·",
        styles["tear_line"]
    ))
    story.append(Spacer(1, 3*mm))
    story.append(rule(thickness=2))
    story.append(Paragraph("BREWING.AFFAIRS", styles["journal_header"]))
    story.append(rule(thickness=2))
    story.append(Paragraph(
        datetime.now().strftime("%A, %B %d, %Y"), styles["journal_date"]
    ))
    # Dotted writing lines fill the remaining page exactly.
    header_used = 48 * mm   # tear line + rules + header + date + spacers
    line_h      = 9 * mm    # journal ruling
    n_lines = int((BODY_H - GAMES_H - header_used) // line_h)
    lines_tbl = Table([[""]] * n_lines, colWidths=[CONTENT_W],
                      rowHeights=[line_h] * n_lines)
    line_cmds = [
        ("LINEBELOW", (0, r), (-1, r), 0.5, LGRAY, None, (1, 2))
        for r in range(n_lines)
    ]
    lines_tbl.setStyle(TableStyle(line_cmds + [
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(lines_tbl)


# ── RECREATION (leisure page) ────────────────────────────────────────────────

def _rec_card(item: dict, styles: dict, kind: str) -> list:
    """Build a single recommendation card for movies/series or podcasts."""
    if kind == "media":
        return [
            Paragraph(item.get("title", ""), styles["headline_sm"]),
            Paragraph(
                f"{item.get('type','')}  ·  {item.get('genre','')}  ·  {item.get('rating','')}",
                styles["byline"]
            ),
            Paragraph(item.get("why_watch", ""), styles["body"]),
            Paragraph(
                f"Watch on: {item.get('where','')}", styles["body_sm"]
            ),
        ]
    else:  # podcast
        return [
            Paragraph(item.get("name", ""), styles["headline_sm"]),
            Paragraph(item.get("topic", ""), styles["byline"]),
            Paragraph(item.get("why_listen", ""), styles["body"]),
            Paragraph(
                f"Recent ep: {item.get('episode','')}", styles["body_sm"]
            ),
        ]


def build_recreation_flow(story: list, recs: list, title: str, styles: dict, kind: str = "media"):
    """Recommendation cards as column-width blocks in the flow."""
    if not recs:
        return
    story.append(KeepTogether([
        rule(thickness=1.2),
        Paragraph(title, styles["section_flag"]),
        rule(thickness=0.4),
    ] + _rec_card(recs[0], styles, kind)))
    for r in recs[1:]:
        story.append(KeepTogether([thin_rule()] + _rec_card(r, styles, kind)))
    story.append(Spacer(1, 2*mm))


# ── SPECIAL OCCASION PAGE ────────────────────────────────────────────────────

def build_occasion_section(story: list, occasion: dict, styles: dict):
    """Special occasion feature page: header + gifts + things to do in city."""
    occ_type = occasion.get("type", "Special Day").upper()
    city     = occasion.get("city", "your city")

    story.append(rule(thickness=2))
    story.append(Paragraph(f"HAPPY {occ_type}", styles["masthead"]))
    story.append(rule(thickness=2))
    story.append(Paragraph(occasion.get("opener", ""), styles["greeting"]))
    story.append(Spacer(1, 4 * mm))

    gifts      = occasion.get("gifts", [])
    activities = occasion.get("activities", [])
    col_w      = (CONTENT_W - 8 * mm) / 2

    gift_col = [Paragraph("GIFT IDEAS", styles["section_flag"]), Spacer(1, 1 * mm)]
    for g in gifts:
        gift_col.append(Paragraph(g.get("idea", ""), styles["headline_sm"]))
        gift_col.append(Paragraph(g.get("price", ""), styles["byline"]))
        gift_col.append(Spacer(1, 1.5 * mm))

    activity_col = [Paragraph(f"THINGS TO DO IN {city.upper()}", styles["section_flag"]), Spacer(1, 1 * mm)]
    for a in activities:
        activity_col.append(Paragraph(a.get("name", ""), styles["headline_sm"]))
        activity_col.append(Paragraph(a.get("description", ""), styles["body"]))
        activity_col.append(Spacer(1, 1.5 * mm))

    tbl = Table([[gift_col, activity_col]], colWidths=[col_w, col_w], hAlign="LEFT")
    tbl.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEAFTER",     (0, 0), (0, -1),  0.5, BLACK),
        ("RIGHTPADDING",  (0, 0), (0, -1),  4 * mm),
        ("LEFTPADDING",   (1, 0), (1, -1),  4 * mm),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 4 * mm))
    story.append(quote_box(styles, width=CONTENT_W / 2))


# ── MAIN STORY BUILDER ────────────────────────────────────────────────────────

def _sections_for_customer(customer: dict, arts: dict) -> set:
    """Return set of section keys to include based on customer selections.
    Any selected country whose articles were actually fetched counts — not
    just the curated canada/us/india trio."""
    sections = set()
    for c in customer.get("countries", []):
        if arts.get(c):
            sections.add(c)
    _city_sections = {"toronto", "hyderabad"}
    for c in customer.get("cities", []):
        if c in _city_sections:
            sections.add(c)
    _topic_map = {"ai_tech": "ai_tech", "global_business": "global_business", "markets": "markets"}
    for t in customer.get("topics", []):
        if t in _topic_map:
            sections.add(_topic_map[t])
    _sports_fun = {"cricket", "football", "nba", "tennis", "f1", "sports_entertainment", "fifa"}
    for f in customer.get("fun", []):
        if f.lower() in _sports_fun:
            sections.add("sports_entertainment")
    if arts.get("following"):
        sections.add("following")
    return sections


def build_story(news: dict, styles: dict, customer: dict = None) -> list:
    customer    = customer or DEFAULT_CUSTOMER
    # Copy the section lists: the hero pick pops an article, and the story is
    # built more than once (probe pass + final pass).
    arts        = {k: list(v) for k, v in news.get("articles", {}).items()}
    opinion     = news.get("opinion",     {})
    market_data = news.get("market_data", {})
    recreation  = news.get("recreation",  {})
    occasion    = news.get("occasion",    None)
    extras      = news.get("extras",      {}) or {}

    # Dynamic section titles from intersection queries (fall back to defaults)
    dyn_titles = news.get("section_titles", {})
    def _title(key: str) -> str:
        return dyn_titles.get(key) or SECTION_LABELS.get(key, key.replace("_", " ").upper())

    included = _sections_for_customer(customer, arts)

    time_of_day = "evening" if customer.get("when", "morning").lower() == "evening" else "morning"
    name     = customer.get("name", "Reader")
    greeting = f"Good {time_of_day}, {name}. Here is your world today."

    # Standard running order: curated geos, then the customer's extra
    # countries, markets, topics, follows, opinion, recreation.
    curated    = [k for k in ["canada", "toronto", "united_states", "india", "hyderabad"]
                  if k in included]
    topic_keys = [k for k in ["ai_tech", "global_business", "sports_entertainment"]
                  if k in included]
    special    = set(curated) | set(topic_keys) | {"markets", "following", "opinion", "recreation"}
    extra      = sorted(k for k in included if k not in special)
    standard   = (curated + extra + ["markets"] + topic_keys +
                  (["following"] if "following" in included else []) +
                  ["opinion"] + (["recreation"] if recreation else []))

    # Composing Room blueprint: pages of sections. A legacy flat section_order
    # (or none) becomes a single continuous page group.
    plan = [[k for k in page if k in standard]
            for page in (customer.get("page_plan") or [])]
    plan = [p for p in plan if p]
    if plan:
        placed  = {k for p in plan for k in p}
        missing = [k for k in standard if k not in placed]
        if missing:
            plan.append(missing)  # unplaced sections close the paper
        flow = [k for p in plan for k in p]
    else:
        requested = [k for k in (customer.get("section_order") or []) if k in standard]
        flow = requested + [k for k in standard if k not in requested] if requested else standard
        plan = [flow]

    # How You Like It Brewed — image density, chart density, text caps.
    # Headlines mode: super-brief text, images everywhere. A per-section
    # Brief/Detailed override from the blueprint cubes wins over the global dial.
    depth    = customer.get("depth", "mix")
    length_f = {"more": 1.25, "balanced": 1.0, "fewer": 0.75}.get(
        customer.get("length", "balanced"), 1.0)
    photos_images = {"more": 5, "standard": 3, "minimal": 1}.get(
        customer.get("photos", "standard"), 3)
    extended_markets = customer.get("visuals", "balanced") != "text_first"
    section_depth = customer.get("section_depth") or {}

    def _sec_style(key: str) -> tuple:
        """(lead_cap, sec_cap, max_images) for a section, honoring overrides."""
        d = section_depth.get(key, depth)
        if d in ("brief", "headlines"):
            return 450, 220, 5
        f = {"detailed": 1.5, "mix": 1.0}.get(d, 1.0)
        return int(1400 * f * length_f), int(900 * f * length_f), photos_images

    story = []

    # FRONT PAGE — masthead band, hero band, then the news flow begins in the
    # columns below and continues seamlessly onto inner pages. The hero comes
    # from the FIRST section in the running order that has an image.
    hero_keys = [k for k in flow if k not in ("markets", "opinion", "recreation")]
    build_front_page(story, arts, styles, greeting,
                     hero_keys=hero_keys, title_fn=_title,
                     hero_cap=700 if depth == "headlines" else 1800)
    story.append(NextPageTemplate("inner"))
    build_index_box(story, [k for k in flow if k not in ("opinion", "recreation")],
                    _title, styles)
    build_almanac_box(story, extras, styles)

    first_section = True
    for pi, page in enumerate(plan):
        if pi > 0:
            story.append(PageBreak())  # the blueprint says: next page
        for key in page:
            if not first_section:
                story.append(SectionBreak())  # every section owns its column-space
            first_section = False
            lead_cap, sec_cap, max_images = _sec_style(key)
            if key == "markets":
                # Data tables and charts run as a narrow markets column inside
                # the flow, followed by market news.
                story.append(KeepTogether([
                    rule(thickness=1.2),
                    Paragraph(_title("markets"), styles["section_flag"]),
                    rule(thickness=0.4),
                ]))
                build_markets_data(story, market_data, styles,
                                   extended=extended_markets)
                build_market_charts(story, market_data, extras, styles,
                                    visuals=customer.get("visuals", "balanced"))
                build_section(story, arts.get("markets", []), "MARKET NEWS", styles,
                              max_images=max_images,
                              lead_cap=lead_cap, sec_cap=sec_cap)
            elif key == "opinion":
                build_opinion_flow(story, opinion, styles)
            elif key == "recreation":
                if recreation.get("movies_series"):
                    build_recreation_flow(story, recreation["movies_series"], "MOVIES & SERIES", styles, kind="media")
                if recreation.get("podcasts"):
                    build_recreation_flow(story, recreation["podcasts"], "PODCASTS", styles, kind="podcast")
            elif key == "sports_entertainment" and extras.get("scores"):
                story.append(KeepTogether([
                    rule(thickness=1.2),
                    Paragraph(_title(key), styles["section_flag"]),
                    rule(thickness=0.4),
                ]))
                build_scores_table(story, extras["scores"], styles)
                build_section(story, arts.get(key, []), "THE PLAY-BY-PLAY", styles,
                              max_images=max_images,
                              lead_cap=lead_cap, sec_cap=sec_cap)
            else:
                build_section(story, arts.get(key, []), _title(key), styles,
                              max_images=max_images,
                              lead_cap=lead_cap, sec_cap=sec_cap)

    # OCCASION — celebration feature page when a special date matches.
    if occasion:
        story.append(NextPageTemplate("feature"))
        story.append(PageBreak())
        build_occasion_section(story, occasion, styles)

    # FROM YOUR CIRCLE — friends' published thoughts & classifieds, the last
    # content page before Games/Journal. Absent when nobody published.
    if customer.get("community"):
        build_community_page(story, customer["community"], styles)

    # BACK PAGE — puzzles on top, journal tearout fills the rest.
    build_back_page(story, arts, styles, customer, news.get("games_content") or {})

    return story


# ── PAGE TEMPLATES ────────────────────────────────────────────────────────────

def _column_frames(y: float, h: float, prefix: str) -> list:
    return [
        Frame(M_SIDE + i * (COL_W + GUTTER), y, COL_W, h,
              id=f"{prefix}{i}", leftPadding=0, rightPadding=0,
              topPadding=0, bottomPadding=0)
        for i in range(N_COLS)
    ]


def _full_frame(y: float, h: float, fid: str) -> Frame:
    return Frame(M_SIDE, y, CONTENT_W, h, id=fid,
                 leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)


def _folio(canvas, doc):
    """Inner-page running header: brand · date · page number."""
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(BLACK)
    canvas.setLineWidth(0.5)
    y = PAGE_H - M_TOP + 4 * mm
    canvas.line(M_SIDE, y - 1.5 * mm, PAGE_W - M_SIDE, y - 1.5 * mm)
    canvas.setFont("Times-Bold", 8)
    canvas.drawString(M_SIDE, y, "BREWING.AFFAIRS")
    canvas.setFont("Times-Roman", 8)
    canvas.drawCentredString(PAGE_W / 2, y, datetime.now().strftime("%A, %B %d, %Y").upper())
    canvas.drawRightString(PAGE_W - M_SIDE, y, f"PAGE {doc.page}")
    canvas.restoreState()


def make_page_templates() -> list:
    body_top = M_BOT + BODY_H  # top y of the content area

    front = PageTemplate(
        id="front",
        frames=(
            [_full_frame(body_top - MAST_H, MAST_H, "mast")] +
            [_full_frame(body_top - MAST_H - HERO_H, HERO_H, "hero")] +
            _column_frames(M_BOT, BODY_H - MAST_H - HERO_H, "fcol")
        ),
    )
    inner = PageTemplate(
        id="inner",
        frames=_column_frames(M_BOT, BODY_H, "col"),
        onPage=_folio,
    )
    feature = PageTemplate(
        id="feature",
        frames=[_full_frame(M_BOT, BODY_H, "feat")],
        onPage=_folio,
    )
    return [front, inner, feature]


# ── ENTRY POINT ───────────────────────────────────────────────────────────────

def main(customer=None):
    if customer is None:
        import sys as _sys
        customer = (
            json.loads(Path(_sys.argv[1]).read_text())
            if len(_sys.argv) > 1 else DEFAULT_CUSTOMER
        )

    news_path = TMP_DIR / "news_data.json"
    if not news_path.exists():
        print("ERROR: Run tools/fetch_news.py first.")
        return

    news   = json.loads(news_path.read_text())
    news   = editor_review_hook(news)
    styles = make_styles(depth=customer.get("depth", "mix"))

    story = build_story(news, styles, customer=customer)

    out_path = TMP_DIR / "brewing_affairs.pdf"
    doc = NewsDoc(
        str(out_path), pagesize=(PAGE_W, PAGE_H),
        pageTemplates=make_page_templates(),
        leftMargin=M_SIDE, rightMargin=M_SIDE,
        topMargin=M_TOP, bottomMargin=M_BOT,
    )
    doc.build(story)
    print(f"PDF saved → {out_path}")


if __name__ == "__main__":
    main()
