#!/usr/bin/env python3
"""Make the 1200x630 landing-page cover from real headlines read from the archived pages.
Usage: make_cover.py out.jpg  'apple|date|headline' 'stand|date|headline' 'citizen|date|headline'"""
import sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
cards = [a.split("|", 2) for a in sys.argv[2:5]]
W, H = 1200, 630
CREAM, INK, GOLD = (252, 250, 245), (23, 33, 43), (201, 162, 39)
COL = {"apple": (179, 38, 30), "stand": (31, 95, 139), "citizen": (46, 107, 58)}
NAME = {"apple": "Apple Daily  蘋果日報", "stand": "Stand News  立場新聞", "citizen": "Citizen News  眾新聞"}
geo = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
hel = "/System/Library/Fonts/HelveticaNeue.ttc"
cjk = "/System/Library/Fonts/Hiragino Sans GB.ttc"
im = Image.new("RGB", (W, H), CREAM)
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 14], fill=INK); d.rectangle([0, 14, W, 18], fill=GOLD)
f = lambda p, s, i=0: ImageFont.truetype(p, s, index=i)

def wrap(text, font, width):
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > width and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    return lines + [cur]

def wrap_words(text, font, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]

y = 84
for ln in wrap_words("Hong Kong's closed news sites, rebuilt", f(geo, 58), 440):
    d.text((56, y), ln, font=f(geo, 58), fill=INK); y += 70
y += 14
for ln in wrap_words("Apple Daily, Stand News and Citizen News from Wayback Machine copies: search the words, filter by year and writer, and open each saved page", f(hel, 24), 430):
    d.text((56, y), ln, font=f(hel, 24), fill=(80, 88, 96)); y += 34

x0, cw, gap = 520, 630, 18
cy = 70
for site, date, head in cards:
    c = COL[site]
    d.rectangle([x0, cy, x0 + cw, cy + 148], fill=(255, 255, 255), outline=(205, 210, 216))
    d.rectangle([x0, cy, x0 + 10, cy + 148], fill=c)
    d.text((x0 + 28, cy + 14), NAME[site].split("  ")[0].upper(), font=f(hel, 17, 1), fill=c)
    d.text((x0 + 28 + d.textlength(NAME[site].split("  ")[0].upper() + "  ", font=f(hel, 17, 1)), cy + 12), NAME[site].split("  ")[1], font=f(cjk, 18), fill=c)
    d.text((x0 + cw - 28 - d.textlength(date, font=f(hel, 17)), cy + 14), date, font=f(hel, 17), fill=(110, 118, 126))
    ty = cy + 48
    for ln in wrap(head, f(cjk, 27), cw - 60)[:3]:
        d.text((x0 + 28, ty), ln, font=f(cjk, 27), fill=INK); ty += 34
    cy += 148 + gap
d.rectangle([56, 548, W - 56, 551], fill=GOLD)
d.text((56, 574), "APPLE DAILY · STAND NEWS · CITIZEN NEWS · 2021–2022 CLOSURES", font=f(hel, 21, 1), fill=(60, 68, 76))
t = "INTERNET ARCHIVE"
d.text((W - 56 - d.textlength(t, font=f(hel, 21, 1)), 574), t, font=f(hel, 21, 1), fill=(60, 68, 76))
im.save(out, quality=92)
