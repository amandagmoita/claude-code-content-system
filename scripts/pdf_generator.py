#!/usr/bin/env python3
"""
Editorial PDF generator — cream / teal / coral design system.

Typography:
    - Syne (headings, section numbers, labels)
    - Urbanist (body, bullets, tables)

Signature look:
    - Warm cream page background (#F3EFE6)
    - Hard offset drop-shadow behind every card (no blur, solid ink block)
    - Teal + coral accents, peach callout fills
    - Measured-height cards so shadows never clip and text never overlaps

Usage:
    python3 pdf_generator.py --content-file content.json --output output.pdf

JSON content format:
{
    "type": "setup-guide|cheatsheet|quick-reference|how-to-guide|checklist",
    "title": "Document Title",
    "subtitle": "Optional subtitle text",
    "subtitle_bullets": ["Bullet 1", "Bullet 2"],
    "category": "HAND RAISER / ARQUITETURA + IA",
    "footer_text": "BUILT WITH CLAUDE CODE | 2026",
    "sections": [
        {"type": "section_title", "number": "01", "title": "Section Name"},
        {"type": "body", "text": "Paragraph text."},
        {"type": "heading", "text": "Heading text"},
        {"type": "bullets", "items": ["Item 1", "Item 2"]},
        {"type": "code_block", "code": "code here"},
        {"type": "tip_box", "title": "Pro Tip", "text": "Tip text."},
        {"type": "table", "headers": ["Col 1", "Col 2"], "rows": [["A", "B"]]},
        {"type": "checklist", "items": ["Check item 1"]},
        {"type": "numbered_steps", "steps": [{"title": "Step 1", "description": "Do this"}]},
        {"type": "two_column", "items": [["Label", "Value"]]},
        {"type": "callout_box", "title": "Important", "items": ["Item 1"]},
        {"type": "resources", "items": ["Resource 1"]},
        {"type": "page_break"}
    ]
}
"""

import argparse
import datetime as _dt
import json
import re
import shutil
import sys
from pathlib import Path

from fpdf import FPDF


MAX_PAGES = 6

# ── Locked hand-raiser defaults ──────────────────────────────
DEFAULT_CATEGORY = "PASSO A PASSO"
DEFAULT_FOOTER = f"@amandamoita_ | {_dt.date.today().year}"
DEFAULT_CTA_TITLE = "Quer aprender mais?"
DEFAULT_CTA_BODY = [
    "Siga @amandamoita_ no Instagram pra mais conteúdo atualizado",
    "IA descomplicada pra profissionais e empresários sem background técnico",
    "Novos prompts, templates e fluxos práticos toda semana",
]


# ── Font management ─────────────────────────────────────────────

FONT_CACHE = Path.home() / ".claude" / "fonts"

# Static weights we need — prefer pre-built statics if available
FONT_FILES = {
    "Urbanist-Regular.ttf": ("Urbanist", 400),
    "Urbanist-Medium.ttf":  ("Urbanist", 500),
    "Urbanist-Bold.ttf":    ("Urbanist", 700),
    "Poppins-Bold.ttf":     ("Poppins", 700),
}

# Possible source locations (user's downloaded font packs — try both)
_DOWNLOADS_OLD = Path.home() / "Downloads" / "Aboreto,Syne,Urbanist,Work_Sans"
_DOWNLOADS_NEW = Path.home() / "Downloads" / "Aboreto,Poppins,Syne,Urbanist,Work_Sans"
SOURCE_STATIC_DIRS = {
    "Urbanist": [_DOWNLOADS_NEW / "Urbanist" / "static", _DOWNLOADS_OLD / "Urbanist" / "static"],
    "Poppins":  [_DOWNLOADS_NEW / "Poppins", _DOWNLOADS_OLD / "Poppins"],
}
SOURCE_VF = {
    "Urbanist": [_DOWNLOADS_NEW / "Urbanist" / "Urbanist-VariableFont_wght.ttf",
                 _DOWNLOADS_OLD / "Urbanist" / "Urbanist-VariableFont_wght.ttf"],
}


def ensure_fonts() -> Path:
    """Guarantee all needed font files exist in FONT_CACHE. Idempotent."""
    FONT_CACHE.mkdir(parents=True, exist_ok=True)

    for target_name, (family, weight) in FONT_FILES.items():
        target = FONT_CACHE / target_name
        if target.exists():
            continue

        # 1) Try pre-built static TTF from any of the user's font packs
        copied = False
        for src_dir in SOURCE_STATIC_DIRS.get(family, []):
            candidate = src_dir / target_name
            if candidate.exists():
                shutil.copy(candidate, target)
                copied = True
                break
        if copied:
            continue

        # 2) Fall back to instancing the variable font via fontTools
        for vf in SOURCE_VF.get(family, []):
            if not vf.exists():
                continue
            try:
                from fontTools.ttLib import TTFont
                from fontTools.varLib.instancer import instantiateVariableFont
                font = TTFont(str(vf))
                inst = instantiateVariableFont(font, {"wght": weight})
                inst.save(str(target))
                copied = True
                break
            except Exception as e:
                print(f"WARNING: VF instance failed for {target_name}: {e}", file=sys.stderr)
                shutil.copy(vf, target)
                copied = True
                break
        if not copied:
            print(f"WARNING: Could not provide font {target_name}", file=sys.stderr)

    return FONT_CACHE


# ── Text cleaning ────────────────────────────────────────────────

_EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001F9FF\U00002702-\U000027B0\U0000FE00-\U0000FE0F"
    r"\U0000200D\U00002600-\U000026FF\U00002B50]+"
)


def _clean(text):
    if text is None:
        return ""
    text = str(text)
    text = text.replace("\u2192", "→")
    text = _EMOJI_RE.sub("", text)
    return text.strip()


# ── PDF document ─────────────────────────────────────────────────


class EditorialDoc(FPDF):
    """Editorial cream/teal/coral PDF with hard offset shadow cards."""

    # ── Colors ──
    CREAM      = (243, 239, 230)   # #F3EFE6 page background
    INK        = (28, 28, 28)      # #1C1C1C primary ink + shadow block
    INK_SOFT   = (60, 60, 60)
    TEAL       = (15, 92, 92)      # #0F5C5C primary accent
    TEAL_DARK  = (10, 66, 66)
    CORAL      = (217, 122, 94)    # #D97A5E secondary accent
    PEACH      = (251, 237, 230)   # #FBEDE6 callout fill
    TABLE_STRIPE = (240, 240, 238) # #F0F0EE light gray for table row striping
    BODY       = (74, 74, 74)      # body text gray
    MUTED      = (140, 140, 140)   # subtle labels
    DIVIDER    = (217, 212, 200)   # #D9D4C8 hairlines
    WHITE      = (255, 255, 255)
    CODE_BG    = (28, 28, 28)
    CODE_FG    = (243, 239, 230)

    # ── Layout ──
    MARGIN         = 18
    TOP_MARGIN     = 14    # tighter top margin for space optimization
    SHADOW_OFFSET  = 3     # hard offset — the signature look
    CARD_PAD_X     = 9
    CARD_PAD_Y     = 6
    SECTION_GAP    = 5
    FOOTER_H       = 12

    def __init__(self):
        super().__init__(format="A4")
        self.set_margins(self.MARGIN, self.TOP_MARGIN, self.MARGIN)
        # Reserve room for footer + shadow offset so cards never clip off-page
        self.set_auto_page_break(
            auto=True,
            margin=self.MARGIN + self.FOOTER_H + self.SHADOW_OFFSET + 2,
        )
        self._footer_text = DEFAULT_FOOTER
        self._is_cover_page = True
        self._doc_title = ""
        self._register_fonts()

    # ── Font registration ──

    def _register_fonts(self):
        ensure_fonts()
        fc = FONT_CACHE
        self.add_font("Urbanist",    "",  str(fc / "Urbanist-Regular.ttf"))
        self.add_font("Urbanist",    "B", str(fc / "Urbanist-Bold.ttf"))
        self.add_font("UrbanistMed", "",  str(fc / "Urbanist-Medium.ttf"))
        # Poppins Bold is the single heading / title face across the document
        self.add_font("Poppins",     "",  str(fc / "Poppins-Bold.ttf"))
        self.add_font("Poppins",     "B", str(fc / "Poppins-Bold.ttf"))

    # ── Low-level helpers ──

    def _fill(self, rgb): self.set_fill_color(*rgb)
    def _text(self, rgb): self.set_text_color(*rgb)
    def _stroke(self, rgb): self.set_draw_color(*rgb)

    def _paint_page_bg(self):
        with self.local_context():
            self._fill(self.CREAM)
            self.rect(0, 0, self.w, self.h, style="F")

    def _check_page_limit(self):
        return self.page > MAX_PAGES

    def _ensure_space(self, needed_h):
        """Force a new page if `needed_h` (incl. shadow offset) won't fit."""
        bottom = self.h - (self.MARGIN + self.FOOTER_H + self.SHADOW_OFFSET + 2)
        if self.get_y() + needed_h > bottom:
            self.add_page()

    def _measure_lines(self, text, width, family, style, size):
        """Return the number of wrapped lines `text` takes at `width`."""
        text = _clean(text)
        if not text:
            return 0
        with self.local_context():
            self.set_font(family, style, size)
            try:
                lines = self.multi_cell(
                    width, size * 0.45, text, dry_run=True, output="LINES"
                )
                return max(1, len(lines))
            except TypeError:
                # Older fpdf2 — estimate by average char width
                avg = self.get_string_width("Mgm") / 3 or 2
                chars_per_line = max(1, int(width / avg))
                return max(1, len(text) // chars_per_line + 1)

    # ── Primitive drawings ──

    def _hard_shadow(self, x, y, w, h):
        """Signature solid INK offset block behind a card."""
        with self.local_context():
            self._fill(self.INK)
            self.rect(
                x + self.SHADOW_OFFSET,
                y + self.SHADOW_OFFSET,
                w, h, style="F",
            )

    def _card(self, x, y, w, h, fill=None, border=None, border_w=0.8):
        """Hard-shadow card. Always draws shadow first, then the card fill,
        and optionally a solid border stroke on top."""
        fill = fill or self.WHITE
        self._hard_shadow(x, y, w, h)
        with self.local_context():
            self._fill(fill)
            if border is not None:
                self._stroke(border)
                self.set_line_width(border_w)
                self.rect(x, y, w, h, style="FD")
            else:
                self.rect(x, y, w, h, style="F")

    def _accent_bar(self, x, y, h, color=None, width=4):
        with self.local_context():
            self._fill(color or self.TEAL)
            self.rect(x, y, width, h, style="F")

    def _h_line(self, y, color=None, width=0.5):
        color = color or self.DIVIDER
        with self.local_context():
            self._stroke(color)
            self.set_line_width(width)
            self.line(self.l_margin, y, self.w - self.r_margin, y)

    # ── Header / footer ──

    def header(self):
        # Paint page background on every page (including cover)
        self._paint_page_bg()
        if self._is_cover_page:
            return
        # Small running title top-center
        self.set_y(self.MARGIN - 12)
        self.set_font("Urbanist", "B", 7)
        self._text(self.MUTED)
        self.cell(0, 4, self._doc_title.upper()[:72], align="C")
        self.set_y(self.MARGIN)

    def footer(self):
        y = self.h - self.FOOTER_H
        self._h_line(y, color=self.DIVIDER, width=0.5)
        self.set_y(y + 4)
        self.set_font("Urbanist", "", 7)
        self._text(self.MUTED)
        self.cell(0, 4, self._footer_text.upper(), align="L")
        self.set_xy(-self.MARGIN, y + 4)
        self.set_font("Poppins", "B", 8)
        self._text(self.TEAL)
        self.cell(0, 4, f"{self.page_no():02d}", align="R")

    # ── Cover page ──

    def render_cover(self, title, subtitle=None, subtitle_bullets=None, category=None):
        self._is_cover_page = True
        self.add_page()

        self._doc_title = title

        y = self.TOP_MARGIN + 4

        # Category pill (coral) — defaults to "PASSO A PASSO" for hand raisers
        if category is None:
            category = DEFAULT_CATEGORY
        if category:
            cat = _clean(category).upper()
            self.set_font("Urbanist", "B", 8)
            tw = self.get_string_width(cat)
            pad_x = 6
            pill_w = tw + pad_x * 2
            pill_h = 7.5
            self._card(self.l_margin, y, pill_w, pill_h, fill=self.CORAL)
            self._text(self.WHITE)
            self.set_xy(self.l_margin + pad_x, y + 1.6)
            self.cell(tw + 0.6, pill_h - 3, cat)
            y += pill_h + self.SHADOW_OFFSET + 6

        # Title — Poppins Bold, sized to fit longest word
        title_clean = _clean(title).upper().replace("-", "\u2011")
        title_size = self._fit_title_size(title_clean, self.epw, start=38, min_=22)
        line_h = title_size * 0.42
        self.set_xy(self.l_margin, y)
        self.set_font("Poppins", "B", title_size)
        self._text(self.INK)
        self.multi_cell(self.epw, line_h, title_clean, align="L")
        y = self.get_y() + 2

        # Teal accent bar under title
        with self.local_context():
            self._fill(self.TEAL)
            self.rect(self.l_margin, y, 38, 1.8, style="F")
        y += 6

        # Subtitle
        if subtitle:
            self.set_xy(self.l_margin, y)
            self.set_font("Urbanist", "", 11)
            self._text(self.BODY)
            self.multi_cell(self.epw * 0.85, 5.8, _clean(subtitle), align="L")
            y = self.get_y() + 6

        # "What you'll learn" card
        if subtitle_bullets:
            self.set_y(y)
            self._render_learn_card([_clean(b) for b in subtitle_bullets])

        self._is_cover_page = False

    def _fit_title_size(self, text, max_w, start=42, min_=22):
        """Pick the largest Poppins Bold size at which the longest word fits."""
        size = start
        while size > min_:
            self.set_font("Poppins", "B", size)
            longest = max((self.get_string_width(w) for w in text.split()), default=0)
            if longest <= max_w:
                return size
            size -= 2
        return min_

    def _render_learn_card(self, items):
        card_x = self.l_margin
        card_w = self.epw
        text_w = card_w - self.CARD_PAD_X * 2 - 10

        # Measure every bullet's real wrapped height
        item_line_h = 5.4
        item_heights = []
        total_items_h = 0
        for item in items:
            n = self._measure_lines(item, text_w, "Urbanist", "", 10)
            h = max(7, n * item_line_h + 2.5)
            item_heights.append(h)
            total_items_h += h

        header_h = 14
        card_h = header_h + total_items_h + self.CARD_PAD_Y

        self._ensure_space(card_h + self.SHADOW_OFFSET + 6)
        y_top = self.get_y()

        self._card(card_x, y_top, card_w, card_h, fill=self.WHITE)
        self._accent_bar(card_x, y_top, card_h, self.TEAL)

        # Label
        self.set_xy(card_x + self.CARD_PAD_X + 4, y_top + self.CARD_PAD_Y)
        self.set_font("Urbanist", "B", 7.5)
        self._text(self.MUTED)
        self.cell(0, 4, "O QUE VOCÊ VAI APRENDER")

        cursor_y = y_top + header_h
        for item, ih in zip(items, item_heights):
            cb_x = card_x + self.CARD_PAD_X + 4
            cb_y = cursor_y + 0.8
            with self.local_context():
                self._fill(self.TEAL)
                self.rect(cb_x, cb_y, 4.5, 4.5, style="F")
            with self.local_context():
                self._stroke(self.WHITE)
                self.set_line_width(0.7)
                self.line(cb_x + 0.9, cb_y + 2.4, cb_x + 1.9, cb_y + 3.4)
                self.line(cb_x + 1.9, cb_y + 3.4, cb_x + 3.7, cb_y + 1.2)

            self.set_xy(cb_x + 8, cursor_y)
            self.set_font("Urbanist", "", 10)
            self._text(self.INK)
            self.multi_cell(text_w, item_line_h, item)
            cursor_y += ih

        self.set_y(y_top + card_h + self.SHADOW_OFFSET + 6)

    # ── Section title ──

    def render_section_title(self, num, title, min_next_block_h=45):
        """Render a section title, ensuring it stays with its next block."""
        if self._check_page_limit():
            return
        self._ensure_space(26 + min_next_block_h)
        self.ln(self.SECTION_GAP)
        y = self.get_y()

        num_str = str(num).zfill(2) if num not in (None, "") else ""

        num_w = 0
        if num_str:
            self.set_font("Poppins", "B", 22)
            self._text(self.TEAL)
            num_w = self.get_string_width(num_str) + 5
            self.set_xy(self.l_margin, y - 1)
            self.cell(num_w, 12, num_str)

        # Title — Poppins Bold, aligned to the number baseline
        self.set_font("Poppins", "B", 13)
        self._text(self.INK)
        self.set_xy(self.l_margin + num_w + 2, y + 2)
        self.cell(0, 8, _clean(title).upper())

        # Divider below
        div_y = y + 14
        with self.local_context():
            self._stroke(self.INK)
            self.set_line_width(0.7)
            self.line(self.l_margin, div_y, self.w - self.r_margin, div_y)

        self.set_y(div_y + 4)

    # ── Body / heading ──

    def render_body(self, txt):
        if self._check_page_limit():
            return
        self.set_font("Urbanist", "", 10)
        self._text(self.BODY)
        self.multi_cell(0, 5.6, _clean(txt))
        self.ln(3)

    def render_heading(self, txt):
        if self._check_page_limit():
            return
        self._ensure_space(14)
        self.ln(3)
        self.set_font("Poppins", "B", 11)
        self._text(self.INK)
        self.cell(0, 6, _clean(txt).upper(), new_x="LMARGIN", new_y="NEXT")
        with self.local_context():
            self._fill(self.TEAL)
            self.rect(self.l_margin, self.get_y() + 0.5, 22, 1.2, style="F")
        self.ln(4)

    # ── Bullets ──

    def render_bullets(self, items, indent=6):
        if self._check_page_limit():
            return
        for item in items:
            n = self._measure_lines(item, self.epw - indent - 6, "Urbanist", "", 10)
            self._ensure_space(n * 5.6 + 2)
            x = self.l_margin + indent
            y = self.get_y()
            with self.local_context():
                self._fill(self.TEAL)
                self.rect(x, y + 2, 2.5, 2.5, style="F")
            self.set_xy(x + 6, y)
            self.set_font("Urbanist", "", 10)
            self._text(self.BODY)
            self.multi_cell(self.epw - indent - 6, 5.6, _clean(item))
            self.ln(0.6)
        self.ln(2)

    # ── Code block ──

    def render_code_block(self, code):
        if self._check_page_limit():
            return
        code = code.strip("\n")
        raw_lines = code.split("\n")

        pad = 8
        accent_w = 4
        body_w = self.epw - pad * 2 - accent_w - 2
        font_size = 8.5
        line_h = 4.6

        # Wrap any line longer than the inner width so nothing overflows
        self.set_font("Courier", "", font_size)
        char_w = self.get_string_width("M") or 2
        max_chars = max(20, int(body_w / char_w))

        wrapped = []
        for line in raw_lines:
            if not line:
                wrapped.append("")
                continue
            # Preserve leading whitespace when wrapping continuations
            indent = len(line) - len(line.lstrip())
            indent_str = " " * (indent + 4)
            if len(line) <= max_chars:
                wrapped.append(line)
                continue
            # Break on word boundaries where possible
            current = ""
            first = True
            for word in line.split(" "):
                prefix = "" if first else " "
                if len(current) + len(prefix) + len(word) <= max_chars:
                    current += prefix + word
                    first = False
                else:
                    if current:
                        wrapped.append(current)
                    current = indent_str + word
                    first = False
            if current:
                wrapped.append(current)

        block_h = len(wrapped) * line_h + pad * 2

        self._ensure_space(block_h + self.SHADOW_OFFSET + 6)
        self.ln(2)
        x = self.l_margin
        y = self.get_y()
        w = self.epw

        self._card(x, y, w, block_h, fill=self.CODE_BG)
        self._accent_bar(x, y, block_h, self.TEAL, width=accent_w)

        self.set_font("Courier", "", font_size)
        self._text(self.CODE_FG)
        cursor_y = y + pad
        for line in wrapped:
            self.set_xy(x + accent_w + pad, cursor_y)
            self.cell(body_w, line_h, line)
            cursor_y += line_h

        self.set_y(y + block_h + self.SHADOW_OFFSET + 6)

    # ── Tip box (coral badge, peach fill) ──

    def render_tip_box(self, title, txt):
        if self._check_page_limit():
            return
        txt_clean = _clean(txt)
        title_clean = _clean(title).upper()
        pad = 8

        self.set_font("Urbanist", "B", 7.5)
        badge_tw = self.get_string_width(title_clean)
        badge_pad = 5
        badge_w = badge_tw + badge_pad * 2
        badge_h = 6

        body_w = self.epw - pad * 2 - 4
        n_lines = self._measure_lines(txt_clean, body_w, "Urbanist", "", 10)
        body_h = max(1, n_lines) * 5.4
        box_h = pad + badge_h + 5 + body_h + pad

        self._ensure_space(box_h + self.SHADOW_OFFSET + 6)
        self.ln(2)
        x = self.l_margin
        y = self.get_y()
        w = self.epw

        self._card(x, y, w, box_h, fill=self.PEACH)
        self._accent_bar(x, y, box_h, self.CORAL)

        # Coral badge
        badge_x = x + pad + 4
        badge_y = y + pad
        with self.local_context():
            self._fill(self.CORAL)
            self.rect(badge_x, badge_y, badge_w, badge_h, style="F")
        self.set_xy(badge_x + badge_pad, badge_y + 0.5)
        self._text(self.WHITE)
        self.set_font("Urbanist", "B", 7.5)
        self.cell(badge_tw + 0.6, badge_h - 1, title_clean)

        # Body
        self.set_xy(x + pad + 4, badge_y + badge_h + 4)
        self.set_font("Urbanist", "", 10)
        self._text(self.INK)
        self.multi_cell(body_w, 5.4, txt_clean)

        self.set_y(y + box_h + self.SHADOW_OFFSET + 6)

    # ── Table ──

    def render_table(self, headers, rows):
        if self._check_page_limit():
            return
        headers = [_clean(h) for h in headers]
        rows = [[_clean(v) for v in r] for r in rows]

        n_cols = len(headers)
        x = self.l_margin
        w = self.epw
        # First column narrower (label), rest share the remainder
        if n_cols >= 2:
            col_widths = [w * 0.28] + [(w * 0.72) / (n_cols - 1)] * (n_cols - 1)
        else:
            col_widths = [w]

        header_h = 9
        min_row_h = 8

        # Pre-calculate each row's wrapped height
        row_heights = []
        for row in rows:
            max_lines = 1
            for j, val in enumerate(row):
                family = "Poppins" if j == 0 else "Urbanist"
                style = "B" if j == 0 else ""
                size = 8.5 if j == 0 else 9
                n = self._measure_lines(val, col_widths[j] - 8, family, style, size)
                max_lines = max(max_lines, n)
            row_heights.append(max(min_row_h, max_lines * 5 + 3))

        table_h = header_h + sum(row_heights)

        self._ensure_space(table_h + self.SHADOW_OFFSET + 6)
        self.ln(2)
        y = self.get_y()

        # Card + shadow
        self._card(x, y, w, table_h, fill=self.WHITE)

        # Header — teal for brand consistency
        with self.local_context():
            self._fill(self.TEAL)
            self.rect(x, y, w, header_h, style="F")
        self._text(self.WHITE)
        col_x = x
        for j, h in enumerate(headers):
            self.set_font("Poppins", "B", 8)
            self.set_xy(col_x + 4, y + 1.8)
            self.cell(col_widths[j] - 8, header_h - 3, h.upper())
            col_x += col_widths[j]

        # Rows — alternating light gray / white striping
        cursor_y = y + header_h
        for i, row in enumerate(rows):
            rh = row_heights[i]
            bg = self.TABLE_STRIPE if i % 2 == 0 else self.WHITE
            with self.local_context():
                self._fill(bg)
                self.rect(x, cursor_y, w, rh, style="F")
            col_x = x
            for j, val in enumerate(row):
                if j == 0:
                    self.set_font("Poppins", "B", 8.5)
                    self._text(self.TEAL)
                else:
                    self.set_font("Urbanist", "", 9)
                    self._text(self.BODY)
                self.set_xy(col_x + 4, cursor_y + 2)
                self.multi_cell(col_widths[j] - 8, 5, val)
                col_x += col_widths[j]
            cursor_y += rh

        self.set_y(y + table_h + self.SHADOW_OFFSET + 6)

    # ── Checklist ──

    def render_checklist(self, items):
        if self._check_page_limit():
            return
        for item in items:
            n = self._measure_lines(item, self.epw - 15, "Urbanist", "", 10)
            self._ensure_space(n * 5.6 + 2)
            x = self.l_margin + 4
            y = self.get_y()
            with self.local_context():
                self._stroke(self.TEAL)
                self.set_line_width(0.8)
                self.rect(x, y + 0.7, 4, 4, style="D")
            self.set_xy(x + 7, y)
            self._text(self.INK)
            self.set_font("Urbanist", "", 10)
            self.multi_cell(self.epw - 15, 5.6, _clean(item))
            self.ln(0.8)

    # ── Numbered steps ──

    def render_numbered_steps(self, steps):
        if self._check_page_limit():
            return
        sq_size = 9
        gap = 6
        for i, step in enumerate(steps, 1):
            title = _clean(step.get("title", "")).upper()
            desc = _clean(step.get("description", ""))

            text_x = self.l_margin + sq_size + 8
            text_w = self.epw - (text_x - self.l_margin)

            n_desc = self._measure_lines(desc, text_w, "Urbanist", "", 9.5)
            desc_h = max(1, n_desc) * 5
            step_h = max(sq_size + 4, 7 + desc_h + 4)

            self._ensure_space(step_h + 6)
            x = self.l_margin
            y = self.get_y()

            # Teal square
            with self.local_context():
                self._fill(self.TEAL)
                self.rect(x, y, sq_size, sq_size, style="F")
            self.set_font("Poppins", "B", 9)
            self._text(self.WHITE)
            num_str = str(i).zfill(2)
            nw = self.get_string_width(num_str)
            self.set_xy(x + (sq_size - nw) / 2, y + 1.3)
            self.cell(nw, 6, num_str)

            # Title
            self.set_xy(text_x, y + 0.6)
            self._text(self.INK)
            self.set_font("Poppins", "B", 10.5)
            self.cell(text_w, 5.5, title)

            # Description
            self.set_xy(text_x, y + 7)
            self._text(self.BODY)
            self.set_font("Urbanist", "", 9.5)
            self.multi_cell(text_w, 5, desc)

            # Connector line to next step
            if i < len(steps):
                with self.local_context():
                    self._stroke(self.DIVIDER)
                    self.set_line_width(0.6)
                    lx = x + sq_size / 2
                    self.line(lx, y + sq_size + 1, lx, y + step_h + gap - 1)

            self.set_y(y + step_h + gap)

    # ── Two-column key/value ──

    def render_two_column(self, items):
        if self._check_page_limit():
            return
        col_w = self.epw / 2
        for i in range(0, len(items), 2):
            self._ensure_space(14)
            left = items[i]
            right = items[i + 1] if i + 1 < len(items) else None
            y = self.get_y()

            self.set_xy(self.l_margin, y)
            self.set_font("Poppins", "B", 9)
            self._text(self.TEAL)
            self.cell(col_w, 5.5, _clean(left[0]).upper())
            if right:
                self.cell(col_w, 5.5, _clean(right[0]).upper())
            self.ln(5.5)

            self.set_font("Urbanist", "", 9)
            self._text(self.BODY)
            self.cell(col_w - 4, 5, _clean(left[1]))
            if right:
                self.cell(col_w - 4, 5, _clean(right[1]))
            self.ln(8)

    # ── Callout box ──

    def render_callout_box(self, title, items):
        """Solid teal CTA card with coral accent bar + black border.

        `items` may be a list (rendered as bullet list with coral markers)
        or a single string (rendered as flowing paragraph).
        """
        if self._check_page_limit():
            return
        is_list = isinstance(items, list)
        if is_list:
            bullets = [_clean(i) for i in items if _clean(i)]
            body = None
        else:
            bullets = None
            body = _clean(items)

        pad = 10
        accent_w = 4
        bullet_gutter = 6
        body_w = self.epw - pad * 2 - accent_w - 2
        bullet_text_w = body_w - bullet_gutter

        item_line_h = 5.6

        # Measure content height
        if is_list:
            item_heights = []
            total_items_h = 0
            for b in bullets:
                n = self._measure_lines(b, bullet_text_w, "Urbanist", "", 10)
                h = max(1, n) * item_line_h + 1.5
                item_heights.append(h)
                total_items_h += h
            content_h = total_items_h
        else:
            n = self._measure_lines(body, body_w, "Urbanist", "", 10)
            content_h = max(1, n) * item_line_h

        header_h = 12
        box_h = pad + header_h + content_h + pad

        self._ensure_space(box_h + self.SHADOW_OFFSET + 6)
        self.ln(2)
        x = self.l_margin
        y = self.get_y()
        w = self.epw

        # Solid teal background with hard shadow + black border
        self._card(x, y, w, box_h, fill=self.TEAL, border=self.INK, border_w=0.9)

        # Coral vertical accent bar on the left edge
        self._accent_bar(x, y, box_h, self.CORAL, width=accent_w)

        # Title
        text_x = x + accent_w + pad
        self.set_xy(text_x, y + pad - 2)
        self.set_font("Poppins", "B", 11)
        self._text(self.WHITE)
        self.cell(0, 5, _clean(title).upper())

        # Content
        self.set_font("Urbanist", "", 10)
        self._text(self.WHITE)
        cursor_y = y + pad + header_h - 5

        if is_list:
            for b, h in zip(bullets, item_heights):
                # Coral square bullet marker
                bx = text_x
                by = cursor_y + 2
                with self.local_context():
                    self._fill(self.CORAL)
                    self.rect(bx, by, 2.5, 2.5, style="F")
                self.set_xy(bx + bullet_gutter, cursor_y)
                self.multi_cell(bullet_text_w, item_line_h, b)
                cursor_y += h
        else:
            self.set_xy(text_x, cursor_y)
            self.multi_cell(body_w, item_line_h, body)

        self.set_y(y + box_h + self.SHADOW_OFFSET + 6)

    # ── Resources ──

    def render_resources(self, items):
        if self._check_page_limit():
            return
        items = [_clean(i) for i in items]
        pad = 8
        item_h = 6.5
        header_h = 14
        box_h = header_h + len(items) * item_h + pad

        self._ensure_space(box_h + self.SHADOW_OFFSET + 6)
        self.ln(2)
        x = self.l_margin
        y = self.get_y()
        w = self.epw

        self._card(x, y, w, box_h, fill=self.CREAM)
        with self.local_context():
            self._fill(self.INK)
            self.rect(x, y, w, 3, style="F")

        self.set_xy(x + pad, y + 6)
        self.set_font("Poppins", "B", 10)
        self._text(self.INK)
        self.cell(0, 5, "RESOURCES & LINKS")

        cursor_y = y + header_h + 1
        self.set_font("Urbanist", "", 9.5)
        self._text(self.INK)
        for it in items:
            bx = x + pad
            by = cursor_y + 2
            with self.local_context():
                self._fill(self.TEAL)
                self.rect(bx, by, 2.5, 2.5, style="F")
            self.set_xy(bx + 6, cursor_y)
            self.cell(w - pad * 2 - 6, item_h, it)
            cursor_y += item_h

        self.set_y(y + box_h + self.SHADOW_OFFSET + 6)

    # ── Dispatch ──

    def render_section(self, section):
        t = section.get("type")
        try:
            if t == "section_title":
                self.render_section_title(section.get("number"), section["title"])
            elif t == "body":
                self.render_body(section["text"])
            elif t == "heading":
                self.render_heading(section["text"])
            elif t == "bullet":
                self.render_bullets([section["text"]])
            elif t == "bullets":
                self.render_bullets(section["items"])
            elif t in ("code_block", "code"):
                self.render_code_block(section.get("code", section.get("text", "")))
            elif t == "tip_box":
                self.render_tip_box(section.get("title", "TIP"), section["text"])
            elif t == "table":
                self.render_table(section["headers"], section["rows"])
            elif t == "checklist":
                self.render_checklist(section["items"])
            elif t == "numbered_steps":
                self.render_numbered_steps(section["steps"])
            elif t == "two_column":
                self.render_two_column(section["items"])
            elif t == "callout_box":
                self.render_callout_box(section.get("title", ""), section["items"])
            elif t == "resources":
                self.render_resources(section["items"])
            elif t == "page_break":
                if not self._check_page_limit():
                    self.add_page()
            else:
                print(f"WARNING: Unknown section type '{t}', skipping.", file=sys.stderr)
        except Exception as e:
            print(f"WARNING: Failed to render section {t}: {e}", file=sys.stderr)

    def render_content(self, content: dict):
        if content.get("footer_text"):
            self._footer_text = content["footer_text"]
        self.render_cover(
            content["title"],
            content.get("subtitle"),
            content.get("subtitle_bullets"),
            category=content.get("category"),
        )
        sections = list(content.get("sections", []))

        # Lock: every hand raiser ends with a standardized CTA box unless
        # the content explicitly includes its own callout_box at the end.
        has_trailing_callout = any(
            s.get("type") == "callout_box" for s in sections[-3:]
        )
        if not has_trailing_callout:
            sections.append({
                "type": "callout_box",
                "title": DEFAULT_CTA_TITLE,
                "items": DEFAULT_CTA_BODY,
            })

        for section in sections:
            if self._check_page_limit():
                break
            self.render_section(section)


def main():
    parser = argparse.ArgumentParser(description="Generate an editorial PDF from JSON content.")
    parser.add_argument("--content-file", required=True, help="Path to JSON content file")
    parser.add_argument("--output", required=True, help="Output PDF path")
    args = parser.parse_args()

    content_path = Path(args.content_file)
    if not content_path.exists():
        print(f"ERROR: Content file not found: {content_path}", file=sys.stderr)
        sys.exit(1)

    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)

    pdf = EditorialDoc()
    pdf.render_content(content)

    if pdf.pages_count > MAX_PAGES:
        print(f"WARNING: PDF has {pdf.pages_count} pages, max is {MAX_PAGES}.", file=sys.stderr)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_path))
    print(f"PDF saved to: {output_path}")
    print(f"Pages: {pdf.pages_count}")


if __name__ == "__main__":
    main()
