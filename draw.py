"""Fresh renderer for the 26 November 2026 world-news front page.

Draws a 1024x1024 newspaper front page with a hand-built 5x7 bitmap
font and a from-scratch PNG writer. Standard library only, no network,
and the same bytes on every run.
"""

import struct
import zlib

PAGE_W = 1024
PAGE_H = 1024

NAVY = (13, 38, 66)
PAPER = (246, 241, 231)
LEAD_TINT = (236, 229, 212)
INK = (20, 20, 20)
CRIMSON = (176, 32, 32)
HAIRLINE = (150, 138, 116)

# ---------------------------------------------------------------------------
# Bitmap font: every glyph is 7 rows of 5 cells, "#" on, "." off.
# ---------------------------------------------------------------------------

GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "%": ("##...", "##.#.", "...#.", "..#..", ".#...", "#.##.", "...##"),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "*": (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}

CELL_W = 6  # 5 glyph columns + 1 gap
CELL_H = 7


def glyph_rows(char):
    """Bitmap rows for one character; unknown characters are blank."""
    return GLYPHS.get(char.upper(), GLYPHS[" "])


def text_width(text, scale):
    return len(text) * CELL_W * scale


# ---------------------------------------------------------------------------
# Pixel sheet
# ---------------------------------------------------------------------------

class Sheet:
    """An RGB pixel buffer with rectangle and bitmap-text drawing."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        self.fill(0, 0, width, height, background)

    def _set(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            at = (y * self.width + x) * 3
            self.pixels[at] = colour[0]
            self.pixels[at + 1] = colour[1]
            self.pixels[at + 2] = colour[2]

    def fill(self, x, y, w, h, colour):
        x0 = max(x, 0)
        y0 = max(y, 0)
        x1 = min(x + w, self.width)
        y1 = min(y + h, self.height)
        for yy in range(y0, y1):
            base = (yy * self.width + x0) * 3
            for xx in range(x0, x1):
                at = base + (xx - x0) * 3
                self.pixels[at] = colour[0]
                self.pixels[at + 1] = colour[1]
                self.pixels[at + 2] = colour[2]

    def put_char(self, char, x, y, scale, colour):
        rows = glyph_rows(char)
        for ry, row in enumerate(rows):
            for rx, cell in enumerate(row):
                if cell != "#":
                    continue
                self.fill(x + rx * scale, y + ry * scale, scale, scale, colour)

    def put_text(self, text, x, y, scale, colour):
        cursor = x
        for char in text:
            self.put_char(char, cursor, y, scale, colour)
            cursor += CELL_W * scale
        return cursor

    def wrap(self, text, max_width, scale):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        words = text.split(" ")
        lines = []
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if text_width(trial, scale) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines


# ---------------------------------------------------------------------------
# PNG writer (filter 0 rows, zlib-compressed IDAT)
# ---------------------------------------------------------------------------

def _chunk(kind, payload):
    body = kind + payload
    return (
        struct.pack(">I", len(payload))
        + body
        + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    )


def encode_png(sheet):
    header = struct.pack(
        ">IIBBBBB",
        sheet.width,
        sheet.height,
        8,  # bit depth
        2,  # colour type: truecolour RGB
        0,  # compression
        0,  # filter
        0,  # interlace
    )
    raw = bytearray()
    stride = sheet.width * 3
    for yy in range(sheet.height):
        raw.append(0)
        raw += sheet.pixels[yy * stride : (yy + 1) * stride]
    blob = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )
    return blob


# ---------------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------------

MASTHEAD_TITLE = "THE WORLD IN ONE DAY"
MASTHEAD_DATE = "26 NOVEMBER 2026"
MASTHEAD_DAY = "THURSDAY"

LEAD_TAG = "KUWAIT"
LEAD_HEADLINE = (
    "IRANIAN DRONE ATTACK IN KUWAIT KILLS TWO ITALIAN "
    "TECHNICIANS; IRAN DENIES ROLE"
)
LEAD_DECK = (
    "TWO ITALIAN TECHNICIANS WORKING FOR RHEINMETALL "
    "DIE AT A MILITARY SITE"
)

STORIES = [
    (
        "SAUDI ARABIA",
        "HOUTHIS HIT JAZAN REFINERY, KILLING ONE; SAUDI STRIKES 50 TARGETS",
    ),
    ("GAZA", "ISRAELI STRIKES KILL 10 IN GAZA, INCLUDING A HAMAS OFFICIAL"),
    (
        "UKRAINE",
        "TRUMP URGES PUTIN TO END AGGRESSION AS RUSSIA STRIKES OVERNIGHT",
    ),
    ("EUROPE", "EU LEADERS SPLIT OVER BUDGET AND $49BN LOAN TO UKRAINE"),
    ("ECB", "SPAIN'S HERNANDEZ DE COS CHOSEN AS NEXT ECB PRESIDENT"),
    ("GUINEA-BISSAU", "JUNTA POSTPONES ELECTIONS TO 2028, EXTENDING ITS RULE"),
    (
        "USA",
        "THANKSGIVING STORMS CUT POWER TO 800,000; MACY'S PARADE POSTPONED",
    ),
    ("SPAIN", "DIESEL TANKER CAPSIZES OFF IBIZA; ONE CREW MEMBER DIES"),
    ("CONGO", "EBOLA CASES IN CONGO PASS 12,000 AS FIGHTING HAMPERS RESPONSE"),
    ("NORTH KOREA", "KIM VOWS MORE NUCLEAR WEAPONS, IGNORING TRUMP'S OVERTURE"),
]

FOOTER = "THURSDAY 26 NOVEMBER 2026 - ONE IMAGE, ONE DAY"

MARGIN = 36
GUTTER = 24


def _tag_with_bullet(sheet, tag, x, y, scale, colour):
    """A small solid square followed by the tag text."""
    dot = 2 * scale
    sheet.fill(x, y + scale, dot, dot, colour)
    sheet.put_text(tag, x + dot + 2 * scale, y, scale, colour)


def _story_cell(sheet, tag, headline, x, y, width):
    _tag_with_bullet(sheet, tag, x, y, 2, CRIMSON)
    lines = sheet.wrap(headline, width, 2)
    line_y = y + 26
    for line in lines[:3]:
        sheet.put_text(line, x, line_y, 2, INK)
        line_y += 19
    return line_y


def render_sheet():
    sheet = Sheet(PAGE_W, PAGE_H, PAPER)

    # Masthead band, nameplate centred like a newspaper title.
    sheet.fill(0, 0, PAGE_W, 150, NAVY)
    title_w = text_width(MASTHEAD_TITLE, 5)
    sheet.put_text(MASTHEAD_TITLE, (PAGE_W - title_w) // 2, 30, 5, PAPER)
    date_w = text_width(MASTHEAD_DATE, 4)
    day_w = text_width(MASTHEAD_DAY, 4)
    line_w = date_w + 48 + day_w
    line_x = (PAGE_W - line_w) // 2
    sheet.put_text(MASTHEAD_DATE, line_x, 92, 4, PAPER)
    sheet.put_text(MASTHEAD_DAY, line_x + date_w + 48, 92, 4, CRIMSON)
    sheet.fill(0, 150, PAGE_W, 6, CRIMSON)

    # Lead story panel.
    sheet.fill(MARGIN, 172, PAGE_W - 2 * MARGIN, 148, LEAD_TINT)
    sheet.fill(MARGIN, 172, 8, 148, CRIMSON)
    _tag_with_bullet(sheet, LEAD_TAG, MARGIN + 24, 188, 3, CRIMSON)
    lead_lines = sheet.wrap(LEAD_HEADLINE, PAGE_W - 2 * MARGIN - 48, 3)
    line_y = 222
    for line in lead_lines:
        sheet.put_text(line, MARGIN + 24, line_y, 3, INK)
        line_y += 26
    sheet.put_text(LEAD_DECK, MARGIN + 24, line_y + 4, 2, INK)

    # Hairline under the lead panel.
    sheet.fill(MARGIN, 336, PAGE_W - 2 * MARGIN, 2, HAIRLINE)

    # Ten stories in a 2 x 5 grid.
    col_w = (PAGE_W - 2 * MARGIN - GUTTER) // 2
    grid_top = 356
    row_h = 118
    for index, (tag, headline) in enumerate(STORIES):
        col = index % 2
        row = index // 2
        cell_x = MARGIN + col * (col_w + GUTTER)
        cell_y = grid_top + row * row_h
        _story_cell(sheet, tag, headline, cell_x, cell_y, col_w)
        if row < 4:
            sheet.fill(cell_x, cell_y + row_h - 14, col_w, 2, HAIRLINE)
    sheet.fill(
        MARGIN + col_w + GUTTER // 2, grid_top, 2, 5 * row_h - 14, HAIRLINE
    )

    # Footer.
    foot_y = 952
    sheet.fill(0, foot_y - 6, PAGE_W, 4, CRIMSON)
    foot_w = text_width(FOOTER, 2)
    sheet.put_text(FOOTER, (PAGE_W - foot_w) // 2, foot_y + 14, 2, NAVY)

    return sheet


def render_png():
    """Render the front page and return the PNG bytes."""
    return encode_png(render_sheet())
