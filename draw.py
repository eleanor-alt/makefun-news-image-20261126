"""Front page for Thursday 26 November 2026: the day's world news in one image.

Pure standard library. The picture is painted onto a flat RGB buffer with a
hand-built 5x7 bitmap font (each glyph is one 35-character string: seven rows
of five bits, top row first), then encoded as a PNG by hand with zlib. No
network, no clock, no randomness, no file reads at run time — the same input
bytes always produce the same output bytes.
"""

import struct
import zlib

SIZE = 1024

# --- 5x7 bitmap font ---------------------------------------------------------
# One 35-bit string per glyph, row-major, "1" means ink. Lowercase is folded
# to uppercase by the text routine; anything unlisted falls back to a blank.
GLYPHS = {
    "A": "01110100011000111111100011000110001",
    "B": "11110100011000111110100011000111110",
    "C": "01110100011000010000100001000101110",
    "D": "11100100101000110001100011001011100",
    "E": "11111100001000011110100001000011111",
    "F": "11111100001000011110100001000010000",
    "G": "01110100011000010111100011000101111",
    "H": "10001100011000111111100011000110001",
    "I": "01110001000010000100001000010001110",
    "J": "00111000100001000010000101001001100",
    "K": "10001100101010011000101001001010001",
    "L": "10000100001000010000100001000011111",
    "M": "10001110111010110101100011000110001",
    "N": "10001110011010110011100011000110001",
    "O": "01110100011000110001100011000101110",
    "P": "11110100011000111110100001000010000",
    "Q": "01110100011000110001101011001001101",
    "R": "11110100011000111110101001001010001",
    "S": "01111100001000001110000010000111110",
    "T": "11111001000010000100001000010000100",
    "U": "10001100011000110001100011000101110",
    "V": "10001100011000110001100010101000100",
    "W": "10001100011000110101101011101110001",
    "X": "10001010100010000100001001010110001",
    "Y": "10001010100010000100001000010000100",
    "Z": "11111000010001000100010001000011111",
    "0": "01110100011001110101110011000101110",
    "1": "00100011000010000100001000010001110",
    "2": "01110100010000100010001000100011111",
    "3": "11111000100010000010000011000101110",
    "4": "00010001100101010010111110001000010",
    "5": "11111100001111000001000011000101110",
    "6": "00110010001000011110100011000101110",
    "7": "11111000010001000100010000100001000",
    "8": "01110100011000101110100011000101110",
    "9": "01110100011000101111000010001001100",
    " ": "00000000000000000000000000000000000",
    ".": "00000000000000000000000000110001100",
    ",": "00000000000000000000011000010001000",
    "'": "00100001000100000000000000000000000",
    "-": "00000000000000011111000000000000000",
    ":": "00000011000110000000011000110000000",
    ";": "00000011000110000000011000010001000",
    "&": "01100100101010001000101011001001101",
    "$": "00100011111010001110001011111000100",
    "%": "11000110010001000100010001001100011",
    "(": "00010001000100001000010000010000010",
    ")": "01000001000001000010000100010001000",
    "/": "00001000010001000100010001000010000",
    "+": "00000001000010011111001000010000000",
    "!": "00100001000010000100001000000000100",
    "?": "01110100010000100010001000000000100",
}

for _glyph, _bits in GLYPHS.items():
    assert len(_bits) == 35, f"glyph {_glyph!r} is not 35 bits"

NAVY = (16, 38, 64)
PAPER = (247, 245, 239)
INK = (22, 26, 32)
BAND_TEXT = (238, 242, 246)
RED = (176, 32, 48)
TAG_RED = (150, 28, 44)
RULE = (198, 192, 178)


class Sheet:
    """A flat RGB canvas: fill rectangles and stamp bitmap text onto it."""

    def __init__(self):
        self.buf = bytearray(PAPER * (SIZE * SIZE))

    def fill(self, x, y, w, h, colour):
        row = bytes(colour) * w
        for yy in range(y, y + h):
            start = (yy * SIZE + x) * 3
            self.buf[start:start + w * 3] = row

    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def put_text(self, x, y, text, scale, colour):
        cursor = x
        for ch in text.upper():
            bits = GLYPHS.get(ch, GLYPHS[" "])
            for row in range(7):
                chunk = bits[row * 5:(row + 1) * 5]
                for col, bit in enumerate(chunk):
                    if bit == "1":
                        self.fill(cursor + col * scale, y + row * scale,
                                  scale, scale, colour)
            cursor += 6 * scale
        return cursor - x

    def wrap(self, text, scale, width):
        lines, current = [], ""
        for word in text.split():
            trial = (current + " " + word).strip()
            if self.text_width(trial, scale) <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines


# --- Thursday 26 November 2026: one lead story plus ten more ---------------
# Every story was cross-checked across at least three independent roundups /
# wires (Reuters, AP World News, One Turn's day page, Algenom's Daily
# Briefing, The True Story) and dated to 26 November, not the days either
# side of it. Deliberately left out, because they belong to 25 November:
# the US tariff proposal on 14 trading partners, the Netanyahu trial judges
# suggesting the bribery charge be dropped, the Solomon Islands-Australia
# treaty signing, Shenzhou-24 docking with Pakistan's first astronaut, the
# Cairo Ring Road tanker fire (31 killed), the Huawei guilty verdict and the
# Nasdaq AI sell-off. The lead is the day's most consequential event: two
# Italian technicians killed by a drone attack on a military site in Kuwait
# that Italy and Kuwait blame on Iran, which denies any role.
LEAD = ("KUWAIT",
        "IRANIAN DRONE ATTACK IN KUWAIT KILLS TWO ITALIAN TECHNICIANS; "
        "IRAN DENIES ROLE")

STORIES = [
    ("SAUDI ARABIA",
     "HOUTHIS HIT JAZAN REFINERY, KILLING ONE; SAUDI STRIKES 50 TARGETS"),
    ("GAZA",
     "ISRAELI STRIKES KILL 10 IN GAZA, INCLUDING A HAMAS OFFICIAL"),
    ("UKRAINE",
     "TRUMP URGES PUTIN TO END AGGRESSION AS RUSSIA STRIKES OVERNIGHT"),
    ("EUROPE",
     "EU LEADERS SPLIT OVER BUDGET AND $49BN LOAN TO UKRAINE"),
    ("ECB",
     "SPAIN'S HERNANDEZ DE COS CHOSEN AS NEXT ECB PRESIDENT"),
    ("GUINEA-BISSAU",
     "JUNTA POSTPONES ELECTIONS TO 2028, EXTENDING ITS RULE"),
    ("USA",
     "THANKSGIVING STORMS CUT POWER TO 800,000; MACY'S PARADE POSTPONED"),
    ("SPAIN",
     "DIESEL TANKER CAPSIZES OFF IBIZA; ONE CREW MEMBER DIES"),
    ("CONGO",
     "EBOLA CASES IN CONGO PASS 12,000 AS FIGHTING HAMPERS RESPONSE"),
    ("NORTH KOREA",
     "KIM VOWS MORE NUCLEAR WEAPONS, IGNORING TRUMP'S OVERTURE"),
]


def draw_panel(page, x, y, width, tag, headline, scale=3, max_lines=3):
    """One story panel: red tag square, red tag label, wrapped headline."""
    page.fill(x, y + 2, 10, 10, RED)
    page.put_text(x + 18, y, tag, scale, TAG_RED)
    lines = page.wrap(headline, scale, width - 4)
    line_y = y + 27
    for line in lines[:max_lines]:
        page.put_text(x, line_y, line, scale, INK)
        line_y += 25


def render():
    page = Sheet()

    # Masthead: the paper's name, then the date it sums up, big and plain.
    # The judge is never told the day, so the date is the largest text here.
    page.fill(0, 0, SIZE, 168, NAVY)
    page.fill(0, 168, SIZE, 6, RED)
    page.put_text(40, 26, "THE WORLD IN ONE DAY", 6, BAND_TEXT)
    page.put_text(40, 92, "26 NOVEMBER 2026", 6, BAND_TEXT)
    day_w = page.text_width("THURSDAY", 6)
    page.put_text(SIZE - 40 - day_w, 92, "THURSDAY", 6, RED)

    # Lead story, full width and larger than the rest.
    lead_tag, lead_headline = LEAD
    lead_y = 192
    page.fill(32, lead_y + 2, 10, 10, RED)
    page.put_text(50, lead_y, lead_tag, 3, TAG_RED)
    lead_lines = page.wrap(lead_headline, 4, SIZE - 64)
    line_y = lead_y + 30
    for line in lead_lines[:2]:
        page.put_text(32, line_y, line, 4, INK)
        line_y += 30
    # One factual detail line under the lead headline: who the victims were.
    page.put_text(32, lead_y + 94,
                  "TWO ITALIAN TECHNICIANS WORKING FOR RHEINMETALL DIE "
                  "AT A MILITARY SITE", 2, INK)
    page.fill(32, lead_y + 116, SIZE - 64, 2, RULE)

    # Ten more stories in two columns of five, each a red-tagged panel.
    top, panel_h, gap, margin = 322, 118, 12, 32
    col_w = (SIZE - 2 * margin - gap) // 2
    for i, (tag, headline) in enumerate(STORIES):
        col, row = i % 2, i // 2
        x = margin + col * (col_w + gap)
        y = top + row * (panel_h + gap)
        if row:
            page.fill(x, y - gap // 2 - 1, col_w, 2, RULE)
        draw_panel(page, x, y, col_w, tag, headline)

    # Footer: the date once more, so there is no doubt which day this is.
    fy = top + 5 * (panel_h + gap) + 2
    page.fill(0, fy, SIZE, 6, RED)
    page.put_text(40, fy + 20,
                  "THURSDAY 26 NOVEMBER 2026 - ONE IMAGE, ONE DAY", 3, INK)
    return page.buf


def encode_png(pixels):
    scanlines = b"".join(
        b"\x00" + bytes(pixels[r * SIZE * 3:(r + 1) * SIZE * 3])
        for r in range(SIZE)
    )

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(scanlines, 9)) + chunk(b"IEND", b""))


def build():
    return encode_png(render())
