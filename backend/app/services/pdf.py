"""Birth chart PDF (basic = the on-screen preview; detailed = + KP lords, bhava, vargas and Vimshottari).

Drawn with fpdf2. HarfBuzz text shaping (uharfbuzz) is on so Devanagari and Tamil render correctly; the
bundled Noto fonts cover Latin, Devanagari and Tamil. UI labels arrive already translated from the frontend
(`ChartPdfInput.labels`, keyed like its i18n keys); astrology terms come from app.services.terms.
"""
import re
from pathlib import Path

from fpdf import FPDF

from app.models import ChartPdfInput, ChartResponse, PlanetPosition, Varga
from app.services import chart as chart_svc
from app.services.terms import export as load_terms

FONT_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"
FONTS = {"NotoSans": "NotoSans", "NotoSansDevanagari": "NotoSansDevanagari", "NotoSansTamil": "NotoSansTamil"}

# Palette, matching the web UI's Tailwind colours.
ORANGE_800 = (154, 52, 18)
ORANGE_700 = (194, 65, 12)
ORANGE_300 = (253, 186, 116)
ORANGE_100 = (255, 237, 213)
AMBER_50 = (255, 251, 235)
STONE_400 = (168, 162, 158)
STONE_500 = (120, 113, 108)
STONE_800 = (41, 37, 36)
WHITE = (255, 255, 255)

# South Indian layout: sign index per cell, row by row; -1 = centre (same as ChartSouth.tsx).
SOUTH_LAYOUT = [[11, 0, 1, 2], [10, -1, -1, 3], [9, -1, -1, 4], [8, 7, 6, 5]]
# North Indian anchors on a 400x400 canvas, per house 1..12 (same as ChartNorth.tsx).
NORTH_CENTRES = [(200, 105), (100, 45), (45, 100), (105, 200), (45, 300), (100, 355),
                 (200, 295), (300, 355), (355, 300), (295, 200), (355, 100), (300, 45)]
NORTH_SIGN_POS = [(200, 175), (100, 85), (85, 100), (175, 200), (85, 300), (100, 318),
                  (200, 228), (300, 318), (318, 300), (228, 200), (318, 100), (300, 85)]
PLANET_INDEX = {n: i for i, n in enumerate(["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
                                             "Rahu", "Ketu"])}

MARGIN = 12.0
ROW_H = 5.5


class _Doc(FPDF):
    footer_text = ""

    def cell(self, *args, **kwargs):
        # fpdf2 switches to a fallback font (Tamil, Devanagari) inside a text object without restoring the
        # page's font afterwards, so the next cell's Latin text came out in the Indic font as garbage.
        # A q/Q pair per cell keeps each cell's font change local.
        with self.local_context():
            return super().cell(*args, **kwargs)

    def footer(self):
        self.set_y(-10)
        self.set_font("NotoSans", "", 7)
        self.set_text_color(*STONE_400)
        self.cell(0, 4, f"{self.footer_text}  ·  {self.page_no()}/{{nb}}", align="C")


class _Renderer:
    def __init__(self, inp: ChartPdfInput, c: ChartResponse):
        self.inp, self.c = inp, c
        self.terms = load_terms(inp.lang)
        self.retro = {p.name for p in c.planets if p.retrograde}
        pdf = _Doc(format="A4", unit="mm")
        pdf.footer_text = self.L("app.title")
        pdf.set_margins(MARGIN, MARGIN, MARGIN)
        pdf.set_auto_page_break(True, margin=14)
        for family, stem in FONTS.items():
            pdf.add_font(family, "", FONT_DIR / f"{stem}-Regular.ttf")
            pdf.add_font(family, "B", FONT_DIR / f"{stem}-Bold.ttf")
        pdf.set_font("NotoSans", "", 9)
        pdf.set_fallback_fonts(["NotoSansDevanagari", "NotoSansTamil"])
        pdf.set_text_shaping(True)
        pdf.set_title(c.birth_details.name or self.L("chart.defaultTitle"))
        pdf.set_creator(self.L("app.title"))
        self.pdf = pdf
        self.width = pdf.w - 2 * MARGIN

    # ---- text helpers ---------------------------------------------------------------------------------
    def L(self, key: str, **vars) -> str:
        """Translated label with {var} interpolation; falls back to the key so a missing label is visible."""
        s = self.inp.labels.get(key, key)
        return re.sub(r"\{(\w+)\}", lambda m: str(vars.get(m.group(1), m.group(0))), s)

    def planet(self, i: int) -> str:
        return self.terms["planets"][i]

    def sign(self, i: int) -> str:
        return self.terms["signs"][i]

    def grid_short(self, name: str) -> str:
        if name == "Asc":
            return self.L("chart.lagnaShort")
        return self.terms["planetsShort"][PLANET_INDEX[name]] if name in PLANET_INDEX else name

    @staticmethod
    def date(iso: str) -> str:
        y, m, d = iso[:10].split("-")
        return f"{d}-{m}-{y}"

    @staticmethod
    def deg(d: float) -> str:
        whole = int(d)
        return f"{whole}°{int((d - whole) * 60):02d}′"

    def font(self, size: float, bold: bool = False, color=STONE_800):
        self.pdf.set_font("NotoSans", "B" if bold else "", size)
        self.pdf.set_text_color(*color)

    def fit_cell(self, w: float, h: float, text: str, size: float, bold=False, align="L", fill=False, color=STONE_800):
        """One-line cell whose font shrinks (down to 60%) so the text fits the width."""
        s = size
        self.font(s, bold, color)
        while s > size * 0.6 and self.pdf.get_string_width(text) > w - 2:
            s -= 0.25
            self.font(s, bold, color)
        self.pdf.cell(w, h, text, align=align, fill=fill)

    def ensure_space(self, h: float):
        if self.pdf.get_y() + h > self.pdf.page_break_trigger:
            self.pdf.add_page()

    def heading(self, text: str, keep_with: float = 16):
        self.ensure_space(keep_with)
        self.pdf.ln(3)
        self.font(12, True, ORANGE_800)
        self.pdf.cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")
        self.pdf.ln(1)

    def note(self, text: str, color=STONE_500, size=8):
        self.font(size, False, color)
        self.pdf.multi_cell(0, 4, text, new_x="LMARGIN", new_y="NEXT")

    def table(self, headers: list[str], rows: list[list[str]], widths: list[float], highlight: set[int] = frozenset(),
              size=8.5):
        pdf = self.pdf
        scale = self.width / sum(widths)
        widths = [w * scale for w in widths]

        def header():
            pdf.set_fill_color(*ORANGE_100)
            for h, w in zip(headers, widths):
                self.fit_cell(w, ROW_H + 0.5, h, size, True, fill=True, color=ORANGE_800)
            pdf.ln()

        self.ensure_space((min(len(rows), 13) + 1) * ROW_H + 2)  # keep short tables on one page
        header()
        pdf.set_draw_color(*ORANGE_100)
        for i, row in enumerate(rows):
            if pdf.get_y() + ROW_H > pdf.page_break_trigger:
                pdf.add_page()
                header()
            pdf.set_fill_color(*(ORANGE_700 if i in highlight else WHITE))
            color = WHITE if i in highlight else STONE_800
            for j, (v, w) in enumerate(zip(row, widths)):
                self.fit_cell(w, ROW_H, v, size, bold=(j == 0 or i in highlight), fill=i in highlight, color=color)
            pdf.ln()
            pdf.line(MARGIN, pdf.get_y(), MARGIN + self.width, pdf.get_y())

    # ---- charts --------------------------------------------------------------------------------------
    def occupant(self, name: str) -> str:
        s = self.grid_short(name)
        return f"{s}({self.L('chart.retroShort')})" if name in self.retro else s

    def flow(self, x: float, y: float, w: float, names: list[str], size: float):
        """Occupant names wrapped into a cell; the lagna marker in bold orange."""
        pdf = self.pdf
        cx, cy, line_h = x, y, size * 0.45
        for n in names:
            text = self.occupant(n)
            self.font(size, True, ORANGE_700 if n == "Asc" else STONE_800)
            tw = pdf.get_string_width(text)
            if cx > x and cx + tw > x + w:
                cx, cy = x, cy + line_h
            pdf.set_xy(cx, cy)
            pdf.cell(tw, line_h, text)
            cx += tw + pdf.get_string_width(" ")

    def south(self, x: float, y: float, size: float, grid: list[list[str]], title: str):
        pdf, cell = self.pdf, size / 4
        fs = max(6.0, min(9.0, size / 9))
        pdf.set_line_width(0.2)
        pdf.set_draw_color(*ORANGE_300)
        for r, row in enumerate(SOUTH_LAYOUT):
            for c, sign in enumerate(row):
                if sign == -1:
                    continue
                cx, cy = x + c * cell, y + r * cell
                occupants = grid[sign]
                pdf.set_fill_color(*(ORANGE_100 if "Asc" in occupants else WHITE))
                pdf.rect(cx, cy, cell, cell, style="DF")
                self.font(fs * 0.7, False, STONE_400)
                pdf.set_xy(cx, cy + cell - fs * 0.4)
                pdf.cell(cell - 0.8, fs * 0.35, self.terms["signsShort"][sign], align="R")
                self.flow(cx + 0.8, cy + 0.8, cell - 1.6, occupants, fs)
        pdf.set_fill_color(*WHITE)
        pdf.rect(x + cell, y + cell, 2 * cell, 2 * cell, style="DF")
        pdf.set_xy(x + cell, y + 2 * cell - 3)
        self.fit_cell(2 * cell, 6, title, fs + 1, True, align="C", color=ORANGE_800)
        pdf.set_line_width(0.6)
        pdf.set_draw_color(*ORANGE_800)
        pdf.rect(x, y, size, size)

    def north(self, x: float, y: float, size: float, grid: list[list[str]], asc: int):
        pdf, k = self.pdf, size / 400
        fs = max(6.0, min(9.5, size / 8.5))
        pdf.set_fill_color(*WHITE)
        pdf.set_line_width(0.6)
        pdf.set_draw_color(*ORANGE_800)
        pdf.rect(x, y, size, size, style="DF")
        pdf.set_line_width(0.3)
        pdf.set_draw_color(*ORANGE_700)
        pdf.line(x, y, x + size, y + size)
        pdf.line(x + size, y, x, y + size)
        pdf.polygon([(x + size / 2, y), (x + size, y + size / 2), (x + size / 2, y + size), (x, y + size / 2)])
        line_h = fs * 0.42
        for h, ((hx, hy), (sx, sy)) in enumerate(zip(NORTH_CENTRES, NORTH_SIGN_POS)):
            sign = (asc + h) % 12
            self.font(fs * 0.75, False, STONE_400)
            pdf.set_xy(x + sx * k - 5, y + sy * k - 1.5)
            pdf.cell(10, 3, str(sign + 1), align="C")
            if h == 0:
                self.font(fs, True, ORANGE_700)
                pdf.set_xy(x + hx * k - 10, y + (hy - 30) * k - line_h / 2)
                pdf.cell(20, line_h, self.L("chart.lagnaShort"), align="C")
            occupants = [p for p in grid[sign] if p != "Asc"]
            top = y + hy * k - len(occupants) * line_h / 2
            self.font(fs, True)
            for i, p in enumerate(occupants):
                pdf.set_xy(x + hx * k - 12, top + i * line_h)
                pdf.cell(24, line_h, self.occupant(p), align="C")

    def draw_chart(self, x: float, y: float, size: float, grid: list[list[str]], asc: int, title: str):
        if self.inp.style == "south":
            self.south(x, y, size, grid, title)
        else:
            self.north(x, y, size, grid, asc)
        self.pdf.set_xy(x, y + size + 1)
        self.fit_cell(size, 5, title, 9, False, align="C", color=STONE_500)

    def chart_row(self, charts: list[tuple[list[list[str]], int, str]], size: float):
        """Charts side by side, centred, starting a new page if they don't fit."""
        self.ensure_space(size + 8)
        gap = 12
        total = len(charts) * size + (len(charts) - 1) * gap
        x, y = MARGIN + (self.width - total) / 2, self.pdf.get_y()
        for i, (grid, asc, title) in enumerate(charts):
            self.draw_chart(x + i * (size + gap), y, size, grid, asc, title)
        self.pdf.set_xy(MARGIN, y + size + 7)

    # ---- sections ------------------------------------------------------------------------------------
    def header(self):
        c, bd, pdf = self.c, self.c.birth_details, self.pdf
        self.font(16, True, ORANGE_800)
        pdf.cell(0, 9, bd.name or self.L("chart.defaultTitle"), new_x="LMARGIN", new_y="NEXT")
        offset = f"UTC{'+' if c.utc_offset >= 0 else ''}{c.utc_offset:g}"
        ayan = self.L("chart.ayanamsa", name=self.L(f"ayanamsa.{c.ayanamsa}"), value=self.deg(c.ayanamsa_degrees))
        self.note(f"{offset} · {ayan}", size=8.5)
        pdf.ln(2)

    def details(self):
        bd, t = self.c.birth_details, self.terms
        gender = self.L("form.male" if bd.gender == "male" else "form.female") if bd.gender else "—"
        rows = [
            (self.L("form.name"), bd.name or "—"),
            (self.L("chart.dateTime"), f"{self.date(bd.date.isoformat())}, {bd.time.strftime('%H:%M')}"),
            (self.L("chart.gender"), gender),
            (self.L("chart.lagna"), self.sign(bd.lagna_index)),
            (self.L("chart.moonRasi"), self.sign(bd.rasi_index)),
            (self.L("chart.star"), self.L("chart.starPada", star=t["nakshatras"][bd.nakshatra_index - 1], pada=bd.pada)),
            (f"{self.L('chart.day')} · {self.L('chart.dayVedic')}", t["days"][bd.vedic_weekday_index]),
            (f"{self.L('chart.day')} · {self.L('chart.dayCivil')}", t["days"][bd.weekday_index]),
            (self.L("panchang.tithi"), f"{t['pakshas'][bd.paksha_index]} {t['tithis'][bd.tithi.number - 1]}"),
            (self.L("panchang.yoga"), t["yogas"][bd.yoga.number - 1]),
            (self.L("panchang.karana"), t["karanas"][bd.karana.number - 1]),
            (self.L("panchang.sunrise"), bd.sunrise[:5]),
            (self.L("panchang.sunset"), bd.sunset[:5]),
        ]
        pdf, col = self.pdf, (self.width - 6) / 2
        pdf.set_draw_color(*ORANGE_100)
        pdf.set_line_width(0.2)
        for i in range(0, len(rows), 2):
            y = pdf.get_y()
            for j, (label, value) in enumerate(rows[i:i + 2]):
                x = MARGIN + j * (col + 6)
                pdf.set_xy(x, y)
                self.fit_cell(col * 0.48, ROW_H, label, 8.5, color=STONE_500)
                self.fit_cell(col * 0.52, ROW_H, value, 8.5, True, align="R")
                pdf.line(x, y + ROW_H, x + col, y + ROW_H)
            pdf.set_xy(MARGIN, y + ROW_H)
        lat, lon = bd.latitude, bd.longitude
        coords = f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'}, {abs(lon):.4f}° {'E' if lon >= 0 else 'W'}"
        y = pdf.get_y()
        self.fit_cell(col * 0.48, ROW_H, self.L("chart.placeCoords"), 8.5, color=STONE_500)
        self.fit_cell(self.width - col * 0.48, ROW_H, f"{bd.place_name} ({coords})", 8.5, True, align="R")
        pdf.line(MARGIN, y + ROW_H, MARGIN + self.width, y + ROW_H)
        pdf.set_xy(MARGIN, y + ROW_H + 1.5)
        if bd.vedic_weekday_index != bd.weekday_index:
            self.note(self.L("chart.dayNote"))
        self.note(self.L("chart.instantNote"))
        self.pdf.ln(4)

    def main_charts(self):
        c = self.c
        self.chart_row([(c.rasi, c.ascendant.sign_index, self.L("chart.rasi")),
                        (c.navamsa, c.navamsa_ascendant_sign, self.L("chart.navamsa"))], 78)
        y, m, d = c.dasha_balance_ymd
        balance = self.L("chart.ymd", y=y, m=m, d=d)
        self.font(9.5, True, ORANGE_800)
        self.pdf.cell(0, 5.5, self.L("chart.firstDasaBalance", lord=self.planet(c.dashas[0].lord_index), balance=balance),
                      align="C", new_x="LMARGIN", new_y="NEXT")
        m = c.manglik
        color = (185, 28, 28) if m.is_manglik and not m.cancelled else STONE_500
        self.font(8.5, False, color)
        self.pdf.cell(0, 5, f"{self.L('chart.manglik')}: {self.L(f'manglik.{m.code}')}", align="C",
                      new_x="LMARGIN", new_y="NEXT")

    def body_row_name(self, p: PlanetPosition) -> str:
        name = self.L("chart.ascendant") if p.planet_index < 0 else self.planet(p.planet_index)
        return f"{name} ({self.L('chart.retroShort')})" if p.retrograde else name

    def positions(self):
        self.heading(self.L("chart.positions"), keep_with=12 * ROW_H + 16)
        rows = [[self.body_row_name(p), self.sign(p.sign_index), self.deg(p.degree),
                 self.terms["nakshatras"][p.nakshatra_index - 1], str(p.pada), str(p.house)]
                for p in [self.c.ascendant, *self.c.planets]]
        self.table([self.L(k) for k in ("chart.planet", "chart.sign", "chart.degree", "chart.nakshatra",
                                        "chart.pada", "chart.house")], rows, [30, 25, 18, 32, 12, 12])

    def kp(self):
        self.heading(self.L("chart.kpLords"), keep_with=12 * ROW_H + 16)
        rows = [[self.body_row_name(p), self.planet(p.kp.star_index), self.planet(p.kp.sub_index),
                 self.planet(p.kp.sub_sub_index)] for p in [self.c.ascendant, *self.c.planets]]
        self.table([self.L(k) for k in ("chart.planet", "chart.starLord", "chart.subLord", "chart.subSubLord")],
                   rows, [1, 1, 1, 1])

    def bhava(self):
        self.heading(self.L("chart.bhava"), keep_with=12 * ROW_H + 16)
        pt = lambda p: f"{self.sign(p.sign_index)} {self.deg(p.degree)}"  # noqa: E731
        rows = [[str(b.number), pt(b.start), pt(b.mid), pt(b.end),
                 ", ".join(self.planet(i) for i in b.planet_indexes) or "—"] for b in self.c.bhavas]
        self.table([self.L(k) for k in ("chart.bhavaNo", "chart.bhavaStart", "chart.bhavaMid", "chart.bhavaEnd",
                                        "chart.bhavaPlanets")], rows, [10, 26, 26, 26, 40])
        self.pdf.ln(4)
        self.chart_row([(self.c.bhava_chart, self.c.ascendant.sign_index, self.L("chart.bhava"))], 78)
        self.note(self.L("chart.bhavaNote"))

    def vargas(self, vs: list[Varga]):
        self.pdf.add_page()
        self.heading(self.L("chart.vargas"))
        for i in range(0, len(vs), 2):
            self.chart_row([(v.grid, v.ascendant_sign, self.L(f"varga.{v.factor}")) for v in vs[i:i + 2]], 72)

    def vimshottari(self):
        c, pdf = self.c, self.pdf
        pdf.add_page()
        self.heading(self.L("chart.vimshottari"))
        y, m, d = c.dasha_balance_ymd
        line = self.L("chart.balance", balance=self.L("chart.ymd", y=y, m=m, d=d))
        if len(c.current_dasha_indexes) == 2:
            a, b = c.current_dasha_indexes
            line += f" · {self.L('chart.running')}: {self.planet(a)} / {self.planet(b)}"
        self.note(line, size=9)
        pdf.ln(2)
        col = self.width / 3
        for maha in c.dashas:
            current = c.current_dasha_indexes[:1] == [maha.lord_index]
            self.ensure_space(ROW_H * 4 + 2)
            pdf.set_fill_color(*(ORANGE_100 if current else AMBER_50))
            y0 = pdf.get_y()
            self.fit_cell(self.width / 2, ROW_H + 0.5, self.L("chart.mahadasha", lord=self.planet(maha.lord_index)),
                          9.5, True, fill=True, color=ORANGE_800)
            self.fit_cell(self.width / 2, ROW_H + 0.5, f"{self.date(maha.start)} – {self.date(maha.end)}", 9, True,
                          align="R", fill=True, color=ORANGE_800)
            pdf.set_xy(MARGIN, y0 + ROW_H + 1)
            for i, a in enumerate(maha.antardashas):
                if i % 3 == 0 and i:
                    pdf.set_xy(MARGIN, pdf.get_y() + ROW_H)
                running = current and c.current_dasha_indexes[1:] == [a.lord_index]
                pdf.set_fill_color(*(ORANGE_700 if running else WHITE))
                text = f"{self.grid_short(maha.lord)}/{self.grid_short(a.lord)}: {self.date(a.start)} – {self.date(a.end)}"
                self.fit_cell(col, ROW_H, text, 8, running, fill=running, color=WHITE if running else STONE_800)
            pdf.set_xy(MARGIN, pdf.get_y() + ROW_H + 2.5)

    def render(self) -> bytes:
        self.pdf.add_page()
        self.header()
        self.details()
        self.main_charts()
        self.positions()
        if self.inp.level == "detailed":
            self.kp()
            self.bhava()
            self.vargas(chart_svc.vargas(self.inp.birth))
            self.vimshottari()
        return bytes(self.pdf.output())


def render_chart_pdf(inp: ChartPdfInput) -> bytes:
    return _Renderer(inp, chart_svc.birth_chart(inp.birth)).render()


def pdf_filename(inp: ChartPdfInput) -> str:
    """ASCII-only file name for Content-Disposition, e.g. "Ravi-1996-12-07-basic.pdf"."""
    name = re.sub(r"[^A-Za-z0-9]+", "-", inp.birth.name).strip("-") or "birth-chart"
    return f"{name}-{inp.birth.date.isoformat()}-{inp.level}.pdf"
