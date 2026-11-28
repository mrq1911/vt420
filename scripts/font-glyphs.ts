/**
 * The VT420's 80-column glyphs at 24 lines a screen, as JSON for scripts/font-ttf.py: every character the terminal has
 * a glyph for, by its Unicode character, with its 16 rows of 10 dots (dot 0, the leftmost, in each row's lowest bit).
 *
 *   node scripts/font-glyphs.ts | python3 scripts/font-ttf.py - media/fonts
 */

import { SPECIAL_GRAPHICS, TECHNICAL } from "@mrq/vt420/charset.js";
import { glyphRows, slotFor } from "@mrq/vt420-emu/font.js";

const chars = new Set<string>();
for (let code = 0x20; code < 0x7f; code++) chars.add(String.fromCharCode(code));
for (let code = 0xa1; code <= 0xff; code++) chars.add(String.fromCharCode(code));
for (const char of ["Œ", "Ÿ", "œ"]) chars.add(char);
for (const [, char] of [...SPECIAL_GRAPHICS, ...TECHNICAL]) chars.add(char);

const glyphs: Record<string, number[]> = {};
for (const char of chars) {
	const slot = slotFor(char, char.codePointAt(0) ?? 0);
	if (slot !== undefined) glyphs[char] = glyphRows(slot, 16, false);
}
process.stdout.write(`${JSON.stringify({ dots: 10, rows: 16, glyphs })}\n`);
