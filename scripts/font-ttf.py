"""
TrueType fonts of the VT420's characters, for terminal emulators: every dot of the firmware's glyphs a rectangle, taller
than wide as the tube draws them (800 by 384 dots on a 4:3 screen), so a cell keeps the terminal's proportions.
Regular, and Bold with each dot carried one dot to the right, as a DEC terminal's bold is.

    node scripts/font-glyphs.ts | python3 scripts/font-ttf.py - media/fonts
"""

import json
import os
import sys

from fontTools.fontBuilder import FontBuilder
from fontTools.misc.timeTools import timestampFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen

DOT_WIDTH = 64
# 4:3 over 800 by 384 dots: a dot is 1.5625 times as tall as it is wide
DOT_HEIGHT = 100
# the last row of a capital, so the baseline is below it
BASELINE_ROW = 12


def build(glyphs, dots, rows, style, path):
    width = dots * DOT_WIDTH
    ascent = (BASELINE_ROW + 1) * DOT_HEIGHT
    descent = (rows - BASELINE_ROW - 1) * DOT_HEIGHT
    names = {char: f"uni{ord(char):04X}" for char in glyphs}
    order = [".notdef", *names.values()]

    pen_glyphs = {}
    for char, glyph_rows in [(None, []), *glyphs.items()]:
        pen = TTGlyphPen(None)
        for row, bits in enumerate(glyph_rows):
            if style == "Bold":
                bits = (bits | bits << 1) & ((1 << dots) - 1)
            top = ascent - row * DOT_HEIGHT
            bottom = top - DOT_HEIGHT
            dot = 0
            while dot < dots:
                if not bits >> dot & 1:
                    dot += 1
                    continue
                start = dot
                while dot < dots and bits >> dot & 1:
                    dot += 1
                left, right = start * DOT_WIDTH, dot * DOT_WIDTH
                # clockwise, as TrueType draws an outline
                pen.moveTo((left, bottom))
                pen.lineTo((left, top))
                pen.lineTo((right, top))
                pen.lineTo((right, bottom))
                pen.closePath()
        pen_glyphs[".notdef" if char is None else names[char]] = pen.glyph()

    builder = FontBuilder(unitsPerEm=ascent + descent, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({ord(char): name for char, name in names.items()})
    builder.setupGlyf(pen_glyphs)
    metrics = {}
    for name in order:
        glyph = pen_glyphs[name]
        glyph.recalcBounds(builder.font["glyf"])
        metrics[name] = (width, getattr(glyph, "xMin", 0))
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=ascent, descent=-descent, lineGap=0)
    builder.setupNameTable(
        {
            "familyName": "VT420",
            "styleName": style,
            "uniqueFontIdentifier": f"VT420-{style}",
            "fullName": f"VT420 {style}",
            "psName": f"VT420-{style}",
            "version": "Version 1.0",
            "description": "The DEC VT420's characters, dot for dot from its V1.4 firmware",
        }
    )
    builder.setupOS2(
        sTypoAscender=ascent,
        sTypoDescender=-descent,
        sTypoLineGap=0,
        usWinAscent=ascent,
        usWinDescent=descent,
        xAvgCharWidth=width,
        usWeightClass=700 if style == "Bold" else 400,
        fsSelection=0x20 if style == "Bold" else 0x40,
    )
    # monospaced, so terminals list it as such
    builder.font["OS/2"].panose.bFamilyType = 2
    builder.font["OS/2"].panose.bProportion = 9
    # the VT420 underlines in the row after the baseline
    builder.setupPost(isFixedPitch=1, underlinePosition=-DOT_HEIGHT // 2, underlineThickness=DOT_HEIGHT)
    builder.font["head"].macStyle = 1 if style == "Bold" else 0
    # the same bytes from the same glyphs, whenever they are built
    builder.font["head"].created = builder.font["head"].modified = timestampFromString("Sat Nov 28 00:00:00 2026")
    builder.save(path)


def main():
    source, out = sys.argv[1], sys.argv[2]
    data = json.load(sys.stdin if source == "-" else open(source, encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    for style in ("Regular", "Bold"):
        path = os.path.join(out, f"VT420-{style}.ttf")
        build(data["glyphs"], data["dots"], data["rows"], style, path)
        print(path)


main()
