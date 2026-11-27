#!/usr/bin/env python3
"""World news of Friday 27 November 2026 in one image.

Attempt 2 for the make.fun news-image-20261127 bounty. A small,
self-contained drawing program: it rasterises a newspaper front page
onto a 1024 by 1024 canvas with its own bitmap typeface and small
hand-coded pictograms, then encodes the result as a PNG using only
the Python standard library (zlib for the IDAT chunks, struct for
chunk framing).

No network, no clock, no randomness: every run writes the same bytes.
The output path honours MAKEFUN_OUTPUT_DIR and defaults to /output.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- canvas

PAPER = (247, 243, 233)
INK = (24, 24, 28)
MUTED = (96, 92, 84)
RULE = (52, 50, 46)
WHITE = (255, 255, 255)

REGION_COLOURS = {
    "EUROPE": (38, 84, 160),
    "N AMERICA": (178, 44, 44),
    "S AMERICA": (24, 128, 84),
    "MIDEAST": (176, 110, 20),
    "AFRICA": (140, 84, 168),
    "E ASIA": (196, 84, 24),
    "S ASIA": (206, 132, 16),
    "SE ASIA": (16, 148, 116),
    "OCEANIA": (20, 130, 150),
    "SPACE": (40, 44, 96),
    "GLOBAL": (90, 90, 96),
}


class Canvas:
    """A flat RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(colour) * (w * h))

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, colour)

    def frame(self, x, y, w, h, colour, thick=1):
        for t in range(thick):
            self.rect(x + t, y + t, w - 2 * t, 1, colour)
            self.rect(x + t, y + h - 1 - t, w - 2 * t, 1, colour)
            self.rect(x + t, y + t, 1, h - 2 * t, colour)
            self.rect(x + w - 1 - t, y + t, 1, h - 2 * t, colour)

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, colour)

    def line(self, x0, y0, x1, y1, colour, thick=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s // steps
            y = y0 + (y1 - y0) * s // steps
            for dx in range(thick):
                for dy in range(thick):
                    self.set(x + dx, y + dy, colour)


# ---------------------------------------------------------------- typeface
# A hand-drawn 5 by 7 bitmap face. Each glyph is seven rows of five
# columns; '#' marks a filled cell.

GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": (".##..", ".##..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".....", ".##..", ".##.."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#.##."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(cv, x, y, text, scale, colour, bold=False):
    """Draw uppercase text; returns the x just past the last glyph."""
    cx = x
    for ch in text.upper():
        glyph = GLYPHS.get(ch, GLYPHS["?"])
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    cv.rect(cx + col * scale, y + row * scale,
                            scale + (scale if bold else 0), scale, colour)
        cx += 6 * scale
    return cx


def wrap(text, per_line):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) <= per_line:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- icons
# Small pictograms drawn in a 28 by 28 box with the canvas primitives.
# Coordinates below are in box units; draw_icon places the box.

def _icon_vote(cv, x, y, c):
    cv.frame(x + 6, y + 12, 16, 11, c, 2)          # ballot box
    cv.rect(x + 10, y + 16, 8, 2, c)               # slot
    cv.rect(x + 10, y + 2, 8, 9, c)                # paper
    cv.rect(x + 12, y + 5, 4, 2, WHITE)            # paper mark


def _icon_bank(cv, x, y, c):
    cv.line(x + 4, y + 8, x + 14, y + 2, c, 2)     # roof
    cv.line(x + 14, y + 2, x + 24, y + 8, c, 2)
    cv.rect(x + 3, y + 9, 22, 2, c)
    for dx in (5, 11, 17):
        cv.rect(x + dx, y + 13, 3, 9, c)           # columns
    cv.rect(x + 3, y + 23, 22, 2, c)


def _icon_atom(cv, x, y, c):
    cv.disc(x + 14, y + 14, 3, c)                  # nucleus
    for r in (8, 12):                              # orbit rings
        for a in range(0, 360, 6):
            px = x + 14 + int(r * math.cos(math.radians(a)))
            py = y + 14 + int(r * 0.45 * math.sin(math.radians(a)))
            cv.set(px, py, c)


def _icon_scales(cv, x, y, c):
    cv.rect(x + 13, y + 3, 2, 18, c)               # post
    cv.rect(x + 4, y + 5, 20, 2, c)                # beam
    for cx in (6, 22):                             # pans
        cv.line(x + cx, y + 7, x + cx - 3, y + 14, c)
        cv.line(x + cx, y + 7, x + cx + 3, y + 14, c)
        cv.line(x + cx - 4, y + 14, x + cx + 4, y + 14, c, 2)
    cv.rect(x + 8, y + 22, 12, 2, c)               # base


def _icon_gavel(cv, x, y, c):
    cv.line(x + 8, y + 20, x + 18, y + 10, c, 3)   # handle
    cv.line(x + 13, y + 5, x + 21, y + 13, c, 4)   # head
    cv.rect(x + 4, y + 24, 16, 2, c)               # block


def _icon_storm(cv, x, y, c):
    cv.disc(x + 10, y + 10, 6, c)                  # cloud
    cv.disc(x + 18, y + 10, 7, c)
    cv.rect(x + 4, y + 10, 20, 4, c)
    cv.line(x + 15, y + 15, x + 11, y + 22, c, 2)  # lightning
    cv.line(x + 11, y + 22, x + 16, y + 22, c, 2)
    cv.line(x + 16, y + 22, x + 13, y + 27, c, 2)


def _icon_balloon(cv, x, y, c):
    cv.disc(x + 14, y + 11, 9, c)                  # balloon
    cv.disc(x + 11, y + 8, 3, WHITE)               # shine
    cv.line(x + 14, y + 20, x + 12, y + 24, c)
    cv.line(x + 12, y + 24, x + 15, y + 27, c)


def _icon_flag(cv, x, y, c):
    cv.rect(x + 6, y + 3, 2, 22, c)                # pole
    cv.rect(x + 8, y + 3, 15, 9, c)                # cloth
    cv.rect(x + 11, y + 6, 4, 3, WHITE)


def _icon_tag(cv, x, y, c):
    cv.frame(x + 5, y + 5, 18, 18, c, 2)           # tag body
    cv.disc(x + 10, y + 10, 2, c)                  # hole
    draw_text(cv, x + 9, y + 14, "%", 1, c, bold=True)


def _icon_ball(cv, x, y, c):
    for dx in range(-10, 11):                      # football body
        hh = int(7 * (1 - (dx / 11.0) ** 2) ** 0.5)
        cv.rect(x + 14 + dx, y + 14 - hh, 1, 2 * hh + 1, c)
    cv.rect(x + 11, y + 13, 6, 2, WHITE)           # laces


def _icon_cart(cv, x, y, c):
    cv.line(x + 3, y + 5, x + 7, y + 5, c, 2)
    cv.line(x + 7, y + 5, x + 10, y + 19, c, 2)
    cv.frame(x + 9, y + 8, 15, 9, c, 2)            # basket
    cv.disc(x + 12, y + 23, 3, c)                  # wheels
    cv.disc(x + 21, y + 23, 3, c)


def _icon_rocket(cv, x, y, c):
    cv.disc(x + 14, y + 9, 5, c)                   # nose
    cv.rect(x + 9, y + 9, 10, 11, c)               # body
    cv.disc(x + 14, y + 13, 2, WHITE)              # window
    cv.line(x + 9, y + 16, x + 4, y + 23, c, 2)    # fins
    cv.line(x + 19, y + 16, x + 24, y + 23, c, 2)
    cv.disc(x + 14, y + 24, 3, c)                  # flame


def _icon_satellite(cv, x, y, c):
    cv.rect(x + 11, y + 10, 7, 8, c)               # body
    cv.frame(x + 2, y + 8, 7, 12, c, 1)            # panels
    cv.frame(x + 20, y + 8, 7, 12, c, 1)
    cv.line(x + 14, y + 10, x + 14, y + 4, c)      # mast
    cv.disc(x + 14, y + 3, 2, c)
    cv.line(x + 10, y + 22, x + 6, y + 26, c)      # signal
    cv.line(x + 18, y + 22, x + 22, y + 26, c)


def _icon_shield(cv, x, y, c):
    for dy in range(20):
        hw = 10 - max(0, dy - 12) // 2
        cv.rect(x + 14 - hw, y + 4 + dy, 2 * hw, 1, c)
    cv.line(x + 9, y + 13, x + 13, y + 17, WHITE, 2)   # check
    cv.line(x + 13, y + 17, x + 20, y + 9, WHITE, 2)


def _icon_flame(cv, x, y, c):
    cv.disc(x + 14, y + 18, 7, c)
    cv.line(x + 14, y + 18, x + 14, y + 3, c, 3)
    cv.line(x + 10, y + 14, x + 7, y + 8, c, 2)
    cv.line(x + 18, y + 14, x + 21, y + 8, c, 2)
    cv.disc(x + 14, y + 20, 3, WHITE)


def _icon_ship(cv, x, y, c):
    cv.rect(x + 13, y + 2, 2, 8, c)                # mast
    cv.rect(x + 5, y + 10, 8, 5, c)                # containers
    cv.rect(x + 15, y + 10, 8, 5, c)
    cv.rect(x + 3, y + 16, 22, 2, c)               # deck
    for dy in range(5):                            # hull
        hw = 11 - dy
        cv.rect(x + 14 - hw, y + 18 + dy, 2 * hw, 1, c)


def _icon_virus(cv, x, y, c):
    cv.disc(x + 14, y + 14, 7, c)
    for dx, dy in ((0, -11), (0, 11), (-11, 0), (11, 0),
                   (-8, -8), (8, -8), (-8, 8), (8, 8)):
        cv.line(x + 14, y + 14, x + 14 + dx, y + 14 + dy, c, 2)
        cv.disc(x + 14 + dx, y + 14 + dy, 2, c)
    cv.disc(x + 11, y + 12, 2, WHITE)
    cv.disc(x + 17, y + 16, 2, WHITE)


def _icon_alert(cv, x, y, c):
    for dy in range(18):
        hw = 2 + dy * 10 // 18
        cv.rect(x + 14 - hw, y + 5 + dy, 2 * hw, 1, c)
    cv.rect(x + 13, y + 11, 2, 6, WHITE)
    cv.rect(x + 13, y + 19, 2, 2, WHITE)


def _icon_boat(cv, x, y, c):
    cv.line(x + 14, y + 4, x + 14, y + 16, c, 2)   # mast
    cv.line(x + 14, y + 5, x + 22, y + 16, c, 2)   # sail
    cv.line(x + 14, y + 16, x + 22, y + 16, c, 2)
    cv.line(x + 4, y + 19, x + 24, y + 19, c, 3)   # hull
    cv.line(x + 7, y + 25, x + 13, y + 25, c, 2)   # waves
    cv.line(x + 16, y + 25, x + 22, y + 25, c, 2)


def _icon_chart(cv, x, y, c):
    cv.line(x + 5, y + 4, x + 5, y + 23, c, 2)     # axes
    cv.line(x + 5, y + 23, x + 25, y + 23, c, 2)
    cv.line(x + 7, y + 19, x + 12, y + 14, c, 2)   # rising line
    cv.line(x + 12, y + 14, x + 16, y + 17, c, 2)
    cv.line(x + 16, y + 17, x + 23, y + 8, c, 2)
    cv.line(x + 23, y + 8, x + 19, y + 8, c, 2)    # arrow head
    cv.line(x + 23, y + 8, x + 23, y + 12, c, 2)


def _icon_chip(cv, x, y, c):
    cv.frame(x + 8, y + 8, 12, 12, c, 2)           # chip body
    cv.rect(x + 12, y + 12, 4, 4, c)
    for d in (9, 13, 17):                          # pins
        cv.rect(x + d, y + 4, 2, 4, c)
        cv.rect(x + d, y + 20, 2, 4, c)
        cv.rect(x + 4, y + d, 4, 2, c)
        cv.rect(x + 20, y + d, 4, 2, c)


def _icon_waves(cv, x, y, c):
    for base in (6, 14, 22):                       # three wavy lines
        for dx in range(21):
            dy = int(2.2 * math.sin(dx / 3.2))
            cv.rect(x + 4 + dx, y + base + dy, 2, 2, c)


def _icon_lock(cv, x, y, c):
    cv.rect(x + 6, y + 12, 16, 12, c)              # body
    cv.frame(x + 9, y + 4, 10, 10, c, 2)           # shackle
    cv.disc(x + 14, y + 17, 2, WHITE)              # keyhole
    cv.rect(x + 13, y + 18, 2, 3, WHITE)


def _icon_building(cv, x, y, c):
    cv.frame(x + 7, y + 3, 13, 22, c, 2)           # tower
    for wy in (7, 12, 17):
        cv.rect(x + 10, y + wy, 3, 3, c)           # windows
        cv.rect(x + 15, y + wy, 3, 3, c)
    cv.line(x + 13, y + 3, x + 10, y + 12, c, 2)   # crack
    cv.line(x + 10, y + 12, x + 14, y + 19, c, 2)


def _icon_house(cv, x, y, c):
    cv.line(x + 4, y + 13, x + 14, y + 4, c, 2)    # roof
    cv.line(x + 14, y + 4, x + 24, y + 13, c, 2)
    cv.frame(x + 7, y + 13, 14, 11, c, 2)          # walls
    cv.rect(x + 12, y + 18, 4, 6, c)               # door


def _icon_crater(cv, x, y, c):
    cv.disc(x + 14, y + 15, 11, c)                 # asteroid
    cv.disc(x + 11, y + 12, 4, WHITE)              # crater
    cv.disc(x + 18, y + 19, 2, WHITE)
    cv.disc(x + 5, y + 5, 1, c)                    # stars
    cv.disc(x + 23, y + 4, 1, c)
    cv.disc(x + 25, y + 22, 1, c)


def _icon_drop(cv, x, y, c):
    cv.disc(x + 14, y + 18, 7, c)                  # drop body
    for dy in range(9):
        hw = 6 - dy * 6 // 9
        cv.rect(x + 14 - hw, y + 4 + dy, 2 * hw, 1, c)
    cv.disc(x + 11, y + 19, 2, WHITE)              # shine


def _icon_dollar(cv, x, y, c):
    cv.disc(x + 14, y + 14, 11, c)                 # coin
    draw_text(cv, x + 9, y + 8, "$", 2, WHITE, bold=True)


ICONS = {
    "vote": _icon_vote, "bank": _icon_bank, "atom": _icon_atom,
    "scales": _icon_scales, "gavel": _icon_gavel, "storm": _icon_storm,
    "balloon": _icon_balloon, "flag": _icon_flag, "tag": _icon_tag,
    "ball": _icon_ball, "cart": _icon_cart, "rocket": _icon_rocket,
    "satellite": _icon_satellite, "shield": _icon_shield,
    "flame": _icon_flame, "ship": _icon_ship, "virus": _icon_virus,
    "alert": _icon_alert, "boat": _icon_boat, "chart": _icon_chart,
    "chip": _icon_chip, "waves": _icon_waves, "lock": _icon_lock,
    "building": _icon_building, "house": _icon_house,
    "crater": _icon_crater, "drop": _icon_drop, "dollar": _icon_dollar,
}


def draw_icon(cv, name, x, y, colour):
    ICONS[name](cv, x, y, colour)


# ---------------------------------------------------------------- the day
# (region, headline, icon) - every story happened or was reported on
# Friday 27 November 2026 (UTC). Each one was read today in wire or
# reputable reporting of that day (Reuters, AP, Xinhua, CNA and the
# national wires) before it was drawn here.

STORIES = [
    ("EUROPE", "EU CLASHES OVER UKRAINE FUNDING", "vote"),
    ("N AMERICA", "STORMS FLOOD US COASTS ON THANKSGIVING", "storm"),
    ("AFRICA", "CONGO EBOLA CASES PASS 12,000", "virus"),
    ("E ASIA", "KIM VOWS MORE NUKES, SNUBS TRUMP", "rocket"),
    ("MIDEAST", "ERDOGAN SEALS MECCA DEFENCE PACT", "shield"),
    ("EUROPE", "HERNANDEZ DE COS CHOSEN TO HEAD ECB", "bank"),
    ("N AMERICA", "MACY'S PARADE POSTPONED FOR FIRST TIME", "balloon"),
    ("S AMERICA", "LULA NAMES TRABUCO TO FINANCE", "bank"),
    ("E ASIA", "CHINA DRILLS TAIWAN LANDING PLAN", "ship"),
    ("AFRICA", "CAIRO TANKER FIRE KILLS AT LEAST 31", "flame"),
    ("EUROPE", "IAEA SEEKS ZAPORIZHZHIA CEASEFIRE", "atom"),
    ("N AMERICA", "TRUMP CALLS GDP DATA FAKE, SEEKS PROBE", "flag"),
    ("OCEANIA", "NZ COALITION FALLS ONE SEAT SHORT", "vote"),
    ("MIDEAST", "GAZA STRIKES KILL NINE PALESTINIANS", "flame"),
    ("E ASIA", "SIX N KOREANS SENT HOME BY SEOUL", "boat"),
    ("S ASIA", "INDIA FIXES ELECTION SITE DATA FLAW", "lock"),
    ("EUROPE", "DEPARDIEU ORDERED TO STAND TRIAL", "scales"),
    ("N AMERICA", "US TARIFFS RISE ON CHINA, EU, BRAZIL", "tag"),
    ("AFRICA", "GUINEA-BISSAU DELAYS VOTE UNTIL 2028", "vote"),
    ("E ASIA", "TOKYO INFLATION HITS 16-MONTH HIGH", "chart"),
    ("SPACE", "HERA SHOWS STADIUM-SIZED ASTEROID SCAR", "crater"),
    ("EUROPE", "MAN GUILTY OF 14 TRAIN MURDER BIDS", "gavel"),
    ("N AMERICA", "BEARS BEAT LIONS 39-35 ON LAST-SECOND TD", "ball"),
    ("S AMERICA", "TRABUCO ACCEPTS, TAKES OFFICE IN 2027", "flag"),
    ("MIDEAST", "IRAN WARNS SEOUL OVER GULF NAVY ROLE", "ship"),
    ("AFRICA", "KENYA CULT LEADER GUILTY OF TERRORISM", "gavel"),
    ("E ASIA", "JAPAN COURTS AI DATA CENTRE PARTNERS", "chip"),
    ("SE ASIA", "INDONESIA JAILS DAYCARE CHIEF 9 YEARS", "house"),
    ("EUROPE", "EUROPE SHARES SET TO EXTEND RALLY", "chart"),
    ("N AMERICA", "BLACK FRIDAY: GIFTS AND ESSENTIALS", "cart"),
    ("AFRICA", "NIGERIA VIOLENCE TOLL REACHES 74", "alert"),
    ("E ASIA", "HONG KONG FERRY CRASH: DOZENS HURT", "waves"),
    ("S ASIA", "KARACHI FALL: 6 DEAD, 13 MISSING", "building"),
    ("OCEANIA", "AUSTRALIA SANCTIONS TWO IN IRAN CASE", "gavel"),
    ("SPACE", "FCC OKAYS 1 MILLION SPACEX SATELLITES", "satellite"),
    ("GLOBAL", "SHARES STEADY AFTER A BRUISING MONTH", "chart"),
    ("N AMERICA", "MEXICO FIGHTS SPACEX AIRSPACE USE", "rocket"),
    ("E ASIA", "CHINA PLANS NEW SHIELD FOR ITS MARKETS", "shield"),
    ("GLOBAL", "DOLLAR HEADS FOR 3RD MONTHLY GAIN", "dollar"),
    ("GLOBAL", "OIL SET FOR FIRST WEEKLY RISE IN 4", "drop"),
]

# Stylised land blobs as (lon centre, lat centre, lon radius, lat radius).
LAND = [
    (-102, 47, 34, 17), (-86, 36, 17, 10), (-152, 65, 13, 6),
    (-42, 73, 10, 5), (-84, 17, 9, 4), (-95, 22, 9, 7),
    (-62, -12, 13, 15), (-70, -32, 6, 12), (-58, -28, 9, 8),
    (14, 51, 17, 9), (12, 62, 11, 6), (-4, 44, 7, 6), (24, 40, 8, 6),
    (18, 8, 21, 19), (24, -17, 15, 12), (47, -19, 4, 6),
    (55, 47, 30, 13), (95, 52, 38, 12), (48, 28, 12, 9),
    (78, 21, 8, 11), (104, 33, 14, 11), (127, 40, 7, 6),
    (138, 37, 6, 5), (102, 14, 7, 9), (113, -1, 19, 4),
    (122, 13, 6, 6), (134, -25, 14, 8), (172, -42, 4, 5),
    (68, 36, 10, 7), (35, 33, 7, 5),
]

# Map markers: (lon, lat, region label, label dx, label dy in pixels).
# Labels sit in the oceans beside their marker, never on top of land.
MARKERS = [
    (-108, 42, "N AMERICA", -64, 18),
    (-64, -20, "S AMERICA", 10, 14),
    (8, 54, "EUROPE", -52, -22),
    (46, 29, "MIDEAST", 10, 16),
    (20, 2, "AFRICA", -30, 30),
    (127, 40, "E ASIA", 12, -16),
    (78, 21, "S ASIA", -52, 22),
    (104, 10, "SE ASIA", -72, 22),
    (140, -27, "OCEANIA", -58, 2),
]


def lonlat_to_xy(lon, lat, x0, y0, w, h):
    x = x0 + int((lon + 180) / 360.0 * w)
    y = y0 + int((90 - lat) / 180.0 * h)
    return x, y


def draw_map(cv, x0, y0, w, h):
    cv.rect(x0, y0, w, h, (228, 236, 242))
    cv.frame(x0, y0, w, h, RULE, 2)
    land = (88, 128, 84)
    step = 6
    for gy in range(y0 + 4, y0 + h - 3, step):
        for gx in range(x0 + 4, x0 + w - 3, step):
            lon = (gx - x0) / w * 360.0 - 180.0
            lat = 90.0 - (gy - y0) / h * 180.0
            for clon, clat, rx, ry in LAND:
                if ((lon - clon) / rx) ** 2 + ((lat - clat) / ry) ** 2 <= 1.0:
                    cv.disc(gx, gy, 3, land)
                    break
    for lon, lat, label, dx, dy in MARKERS:
        mx, my = lonlat_to_xy(lon, lat, x0, y0, w, h)
        colour = REGION_COLOURS[label]
        cv.disc(mx, my, 7, WHITE)
        cv.disc(mx, my, 5, colour)
        lx, ly = mx + dx, my + dy
        # pale halo so the label stays readable over the dot field
        cv.rect(lx - 3, ly - 2, text_width(label, 1) + 6, 11,
                (228, 236, 242))
        draw_text(cv, lx, ly, label, 1, colour, bold=True)
    # space corner: a satellite pictogram stands in for the SPACE tag
    draw_icon(cv, "satellite", x0 + w - 40, y0 + 8, REGION_COLOURS["SPACE"])
    lx = x0 + w - 40
    cv.rect(lx - 3, y0 + 38, text_width("SPACE", 1) + 6, 11,
            (228, 236, 242))
    draw_text(cv, lx, y0 + 40, "SPACE", 1, REGION_COLOURS["SPACE"],
              bold=True)


def draw_timeline(cv, x0, y, w):
    draw_text(cv, x0, y, "THE DAY IN UTC", 2, INK, bold=True)
    axis_y = y + 28
    cv.line(x0, axis_y, x0 + w, axis_y, RULE, 2)
    for hour in range(0, 25, 4):
        tx = x0 + w * hour // 24
        cv.line(tx, axis_y - 5, tx, axis_y + 5, RULE, 2)
        label = "%02d:00" % hour
        draw_text(cv, tx - text_width(label, 1) // 2, axis_y + 9,
                  label, 1, MUTED)
    for hour in (1, 4, 7, 10, 13, 16, 19, 22):
        tx = x0 + w * hour // 24
        cv.disc(tx, axis_y, 5, (178, 44, 44))
    note = "STORIES REPORTED ACROSS EVERY TIME ZONE ON THIS ONE DAY"
    draw_text(cv, x0 + w - text_width(note, 1), y + 4, note, 1, MUTED)


def draw_panel(cv, x, y, w, h, number, region, headline, icon):
    colour = REGION_COLOURS[region]
    cv.rect(x, y, w, h, WHITE)
    cv.frame(x, y, w, h, (196, 190, 176), 1)
    cv.rect(x, y, 5, h, colour)
    # number badge
    cv.disc(x + 16, y + 13, 9, colour)
    num = str(number)
    draw_text(cv, x + 16 - text_width(num, 1) // 2, y + 10, num, 1,
              WHITE, bold=True)
    draw_text(cv, x + 30, y + 10, region, 1, colour, bold=True)
    # pictogram, top right of the panel
    draw_icon(cv, icon, x + w - 33, y + 3, colour)
    # headline
    lines = wrap(headline, 14)
    ly = y + 27
    for line in lines[:3]:
        draw_text(cv, x + 11, ly, line, 2, INK)
        ly += 16


def build_image():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    # masthead
    cv.rect(0, 0, WIDTH, 8, (178, 44, 44))
    draw_text(cv, 24, 18, "THE WORLD IN ONE DAY", 7, INK, bold=True)
    draw_text(cv, 24, 74, "FRIDAY 27 NOVEMBER 2026", 3, (178, 44, 44),
              bold=True)
    regions = len({r for r, _, _ in STORIES})
    right = "%d STORIES - %d REGIONS - ONE PAGE" % (len(STORIES), regions)
    draw_text(cv, WIDTH - 24 - text_width(right, 2), 80, right, 2,
              MUTED, bold=True)
    cv.rect(24, 104, WIDTH - 48, 3, RULE)
    # map
    draw_map(cv, 24, 114, WIDTH - 48, 118)
    # timeline
    draw_timeline(cv, 24, 244, WIDTH - 48)
    # story grid: 5 columns by 8 rows
    gx, gy = 24, 306
    gw, gh, gap = 189, 79, 7
    for i, (region, headline, icon) in enumerate(STORIES):
        col, row = i % 5, i // 5
        draw_panel(cv, gx + col * (gw + gap), gy + row * (gh + gap),
                   gw, gh, i + 1, region, headline, icon)
    # footer
    fy = gy + 8 * (gh + gap) + 1
    cv.rect(24, fy, WIDTH - 48, 2, RULE)
    foot = ("SOURCES: REUTERS, AP, XINHUA, CNA AND WIRE REPORTS OF "
            "27 NOV 2026 - EVERY STORY READ AND CHECKED BEFORE DRAWING")
    draw_text(cv, 24, fy + 7, foot, 1, MUTED)
    return cv


# ---------------------------------------------------------------- png out

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(build_image())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
