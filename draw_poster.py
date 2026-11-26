#!/usr/bin/env python3
"""Draw the supplied 25 November news brief using only shapes and type.

Cairo is accessed through Python's standard-library ctypes module: this
also works in build environments where Pillow has not been installed.
No network, external images, random values, or clock-dependent metadata.
The entry runner needs only Node and the finished PNG, not this renderer.
"""

import ctypes as C
import ctypes.util
import math
from pathlib import Path


SIZE = 1024
PAPER = '#f3efe5'
INK = '#152b35'
RED = '#b7352d'
MUTED = '#52636a'
RULE = '#b8b9b0'
GOLD = '#d49a45'

lib = C.CDLL(ctypes.util.find_library('cairo') or 'libcairo.so.2')


def api(name, restype, *args):
    fn = getattr(lib, 'cairo_' + name)
    fn.restype = restype
    fn.argtypes = args
    return fn


ptr = C.c_void_p
num = C.c_double
surface_create = api('image_surface_create', ptr, C.c_int, C.c_int, C.c_int)
create = api('create', ptr, ptr)
set_rgb = api('set_source_rgb', None, ptr, num, num, num)
rectangle = api('rectangle', None, ptr, num, num, num, num)
fill = api('fill', None, ptr)
move_to = api('move_to', None, ptr, num, num)
line_to = api('line_to', None, ptr, num, num)
close_path = api('close_path', None, ptr)
stroke = api('stroke', None, ptr)
set_line_width = api('set_line_width', None, ptr, num)
arc = api('arc', None, ptr, num, num, num, num, num)
font_face = api('select_font_face', None, ptr, C.c_char_p, C.c_int, C.c_int)
font_size = api('set_font_size', None, ptr, num)
show_text = api('show_text', None, ptr, C.c_char_p)
write_png = api('surface_write_to_png', C.c_int, ptr, C.c_char_p)
status = api('status', C.c_int, ptr)
destroy = api('destroy', None, ptr)
surface_destroy = api('surface_destroy', None, ptr)


class Extents(C.Structure):
    _fields_ = [(key, num) for key in (
        'x_bearing', 'y_bearing', 'width', 'height', 'x_advance', 'y_advance')]


text_extents = api('text_extents', None, ptr, C.c_char_p, C.POINTER(Extents))
surface = surface_create(1, SIZE, SIZE)  # CAIRO_FORMAT_RGB24
ctx = create(surface)
text_boxes = []


def color(value):
    value = value.lstrip('#')
    set_rgb(ctx, *(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)))


def rect(x, y, w, h, ink=INK):
    color(ink)
    rectangle(ctx, x, y, w, h)
    fill(ctx)


def line(points, ink=INK, width=2, closed=False):
    color(ink)
    set_line_width(ctx, width)
    move_to(ctx, *points[0])
    for point in points[1:]:
        line_to(ctx, *point)
    if closed:
        close_path(ctx)
    stroke(ctx)


def polygon(points, ink=INK):
    color(ink)
    move_to(ctx, *points[0])
    for point in points[1:]:
        line_to(ctx, *point)
    close_path(ctx)
    fill(ctx)


def circle(x, y, radius, ink=INK):
    color(ink)
    arc(ctx, x, y, radius, 0, math.tau)
    fill(ctx)


def metrics(value, size, bold=False, narrow=False):
    face = 'Nimbus Sans Narrow' if narrow else 'DejaVu Sans'
    font_face(ctx, face.encode(), 0, int(bold))
    font_size(ctx, size)
    e = Extents()
    text_extents(ctx, value.encode(), C.byref(e))
    return e


def text(x, y, value, size, ink=INK, bold=False, narrow=False, max_width=None):
    e = metrics(value, size, bold, narrow)
    if max_width is not None:
        assert e.width <= max_width, (value, e.width, max_width)
    box = (x, y, x + e.width, y + e.height, value)
    assert 0 <= box[0] <= box[2] <= SIZE and 0 <= box[1] <= box[3] <= SIZE, box
    text_boxes.append(box)
    color(ink)
    move_to(ctx, x - e.x_bearing, y - e.y_bearing)
    show_text(ctx, value.encode())


def wrapped(x, y, value, width, size=17.5, leading=21, max_lines=3):
    lines = []
    current = ''
    for word in value.split():
        candidate = (current + ' ' + word).strip()
        if current and metrics(candidate, size).width > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    assert len(lines) <= max_lines, (value, lines)
    for i, value in enumerate(lines):
        text(x, y + i * leading, value, size, max_width=width)


def icon(kind, x, y):
    # Small monochrome editorial symbols, each occupying 56 x 54 pixels.
    if kind == 'court':
        polygon([(x, y + 14), (x + 27, y), (x + 54, y + 14)], RED)
        for dx in (7, 24, 41):
            rect(x + dx, y + 19, 6, 25)
        rect(x + 2, y + 47, 51, 4)
    elif kind == 'stocks':
        line([(x, y + 1), (x, y + 49), (x + 55, y + 49)], MUTED, 2)
        line([(x + 6, y + 10), (x + 18, y + 21),
              (x + 28, y + 16), (x + 47, y + 39)], RED, 5)
        polygon([(x + 38, y + 39), (x + 51, y + 43), (x + 49, y + 29)], RED)
    elif kind == 'station':
        rect(x, y + 16, 17, 25, '#426a7a')
        rect(x + 39, y + 16, 17, 25, '#426a7a')
        for dx in (5, 11, 44, 50):
            line([(x + dx, y + 17), (x + dx, y + 40)], PAPER, 1)
        line([(x + 8, y + 28), (x + 49, y + 28)], INK, 3)
        rect(x + 22, y + 8, 12, 42)
        circle(x + 28, y + 7, 6, RED)
        line([(x + 21, y + 45), (x + 14, y + 52)], INK, 3)
    elif kind == 'tanker':
        polygon([(x, y + 29), (x + 56, y + 29),
                 (x + 45, y + 44), (x + 10, y + 44)])
        rect(x + 38, y + 17, 10, 12)
        for dx in (8, 20):
            rect(x + dx, y + 22, 10, 7)
        polygon([(x + 20, y + 20), (x + 15, y + 10), (x + 23, y),
                 (x + 25, y + 9), (x + 31, y + 5), (x + 33, y + 20)], RED)
        line([(x, y + 49), (x + 16, y + 47), (x + 31, y + 50),
              (x + 56, y + 48)], MUTED, 2)
    elif kind == 'kyiv':
        rect(x + 3, y + 20, 49, 31)
        rect(x + 11, y + 29, 8, 10, PAPER)
        rect(x + 36, y + 29, 8, 10, PAPER)
        polygon([(x + 24, y + 16), (x + 31, y + 29), (x + 25, y + 35),
                 (x + 32, y + 51), (x + 21, y + 51), (x + 21, y + 35)], PAPER)
        line([(x + 17, y + 1), (x + 28, y + 12), (x + 38, y + 2)], RED, 3)
    elif kind == 'blast':
        circle(x + 28, y + 29, 12, RED)
        for angle in range(0, 360, 45):
            a = math.radians(angle)
            line([(x + 28 + math.cos(a) * 18, y + 29 + math.sin(a) * 18),
                  (x + 28 + math.cos(a) * 26, y + 29 + math.sin(a) * 26)], RED, 3)
        line([(x, y + 56), (x + 56, y + 56)], INK, 3)


def panel(x, y, number, title, body, symbol):
    text(x, y + 3, number, 12, RED, True)
    for i, row in enumerate(title):
        text(x + 25, y + i * 27, row, 26, bold=True, narrow=True, max_width=366)
    icon(symbol, x + 404, y + 1)
    wrapped(x + 25, y + 65, body, 434, max_lines=3)
    line([(x, y + 134), (x + 464, y + 134)], RULE, 1)


rect(0, 0, SIZE, SIZE, PAPER)
text(32, 21, 'TRADE / JUSTICE / MARKETS / SPACE / CONFLICT', 12, MUTED, True)
text(850, 21, 'DAILY BRIEF', 12, MUTED, True)
text(32, 46, 'THE WORLD IN ONE PICTURE', 59, bold=True, narrow=True, max_width=960)
text(32, 111, 'Wednesday', 28, RED, True)
text(236, 104, '25 November 2026', 39, bold=True, max_width=740)
line([(32, 151), (992, 151)], INK, 4)

text(32, 170, 'THE LEAD  /  14 TRADING PARTNERS  /  SECTION 301', 14, RED, True)
text(29, 200, 'US PROPOSES', 80, bold=True, narrow=True, max_width=674)
text(29, 274, 'NEW TARIFFS', 80, bold=True, narrow=True, max_width=674)
for i, row in enumerate([
    'Excess factory capacity probe: headline duties of 20–40%.',
    'China faces 20% on top of existing duties; EU & Japan: 15%.',
    'Nothing takes effect before a hearing on 25 January.',
]):
    text(32, 358 + 24 * i, row, 19, max_width=677)

# Hero illustration: a tariff barrier above stacked cargo containers.
rect(740, 199, 252, 231, '#e4e6df')
text(758, 215, 'PROPOSED', 14, RED, True)
text(756, 243, '20–40%', 49, RED, True, True, max_width=220)
rect(758, 306, 216, 8)
for x in (766, 958):
    rect(x, 307, 7, 109)
for x, y, w, ink in [(789, 336, 78, GOLD), (870, 336, 68, '#6f8a8a'),
                      (786, 378, 92, '#6f8a8a'), (882, 378, 59, RED)]:
    rect(x, y, w, 34, ink)
    for xx in range(x + 8, x + w - 3, 10):
        line([(xx, y + 4), (xx, y + 30)], PAPER, 1)
line([(751, 416), (981, 416)], INK, 3)
line([(32, 440), (992, 440)], INK, 2)

panel(32, 459, '01', ['HUAWEI CONVICTED', 'IN NEW YORK'],
      'US jury: guilty on 10 of 12 fraud and sanctions counts over Iran business. Huawei disputes the verdict.', 'court')
panel(528, 459, '02', ['WALL STREET', 'SLIDES'],
      'S&P 500 falls about 2.2%; Nasdaq 3.2%. AI jitters, inflation and tariff fears hit stocks.', 'stocks')
panel(32, 602, '03', ['FIRST FOREIGN ASTRONAUT', 'AT CHINA’S SPACE STATION'],
      'Shenzhou-24 docks at Tiangong: Pakistan’s Muhammad Zeeshan Ali joins two Chinese crewmates.', 'station')
panel(528, 602, '04', ['TANKERS HIT MINES?', 'IRANIAN CLAIMS'],
      'Iran says 4 tankers hit mines and burned near Hormuz; says it downed a US MQ-9 and another drone.', 'tanker')
panel(32, 745, '05', ['MISSILES HIT KYIV', 'SHOPPING CENTRE'],
      'Russian ballistic missiles injure 7 late on the 25th. Ukrainian drones hit oil/power sites in 3 Russian regions.', 'kyiv')
panel(528, 745, '06', ['US ARMY DESTROYS', 'OLD EXPLOSIVES IN IOWA'],
      'About 5 tons of degraded lead azide destroyed in a controlled blast at Iowa Army Ammunition Plant.', 'blast')

rect(0, 894, 1024, 130, INK)
rect(0, 894, 7, 130, RED)
extras = [
    'BANGLADESH  Garment minimum wage rises 36% to $139 after protests.',
    'CAIRO  Fuel-tanker fire kills at least 31.',
    'CONGO  Ebola cases pass 12,000, with 5,904 deaths.',
    'ABREGO GARCIA  Leaves the US for Spain, ending a 20-month case.',
    'TENNIS  Sinner faces a long layoff after knee surgery.',
    'HONG KONG  One year on, fire survivors mourn and ask who is accountable.',
]
for i, row in enumerate(extras):
    text(32, 905 + 19 * i, row, 15.5, PAPER, max_width=960)

# Fail the build on any text collision, rather than silently clipping type.
for i, a in enumerate(text_boxes):
    for b in text_boxes[i + 1:]:
        assert min(a[2], b[2]) <= max(a[0], b[0]) or min(a[3], b[3]) <= max(a[1], b[1]), (a, b)
assert status(ctx) == 0, 'Cairo drawing error'
destination = Path(__file__).resolve().with_name('entry.png')
assert write_png(surface, str(destination).encode()) == 0, 'PNG write failed'
destroy(ctx)
surface_destroy(surface)
assert destination.stat().st_size <= 1_048_576, 'PNG exceeds 1 MiB'
print(f'{destination}: {SIZE}x{SIZE}, {destination.stat().st_size} bytes')
