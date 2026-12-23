"""Original glyphs, drawn parametrically. Nothing here is traced from another app.

Every glyph is a function of a Canvas; coordinates are unit space (0..1).
Stroke weight default 0.055 keeps a consistent family look.
"""
import math

W = 0.058          # standard stroke


def phone(c):
    # handset: a curved band with an earpiece and a mouthpiece at the ends
    c.band((0.5, 0.34), 0.26, 205, 335, 0.10, ears=0.085)


def messages(c):
    c.rrect((0.14, 0.20, 0.86, 0.68), 0.10, w=W)
    c.poly([(0.34, 0.68), (0.34, 0.86), (0.52, 0.68)])
    for x in (0.30, 0.50, 0.70):
        c.circle((x, 0.42), 0.055)


def camera(c):
    c.rrect((0.10, 0.28, 0.90, 0.80), 0.09, w=W)
    c.rrect((0.34, 0.18, 0.66, 0.30), 0.03, w=W)
    c.ring((0.5, 0.54), 0.17, w=0.065)
    c.circle((0.5, 0.54), 0.055)
    c.circle((0.755, 0.375), 0.028)


def gallery(c):
    c.rrect((0.10, 0.16, 0.90, 0.84), 0.07, w=W)
    c.circle((0.33, 0.36), 0.065)
    c.line([(0.16, 0.74), (0.40, 0.47), (0.58, 0.66), (0.70, 0.55), (0.84, 0.74)], w=0.052)


def music(c):
    c.circle((0.34, 0.70), 0.13)
    c.line([(0.46, 0.68), (0.46, 0.22)], w=0.06)
    c.poly([(0.46, 0.22), (0.78, 0.30), (0.78, 0.45), (0.46, 0.37)])


def video(c):
    c.rrect((0.10, 0.26, 0.66, 0.74), 0.08, w=W)
    c.poly([(0.68, 0.42), (0.90, 0.30), (0.90, 0.70), (0.68, 0.58)])


def browser(c):
    c.ring((0.5, 0.5), 0.34, w=W)
    c.line([(0.16, 0.5), (0.84, 0.5)], w=0.045)
    c.arc((0.5, 0.5), 0.34, 100, 260, w=0.045)
    c.arc((0.5, 0.5), 0.34, 280, 80, w=0.045)
    c.arc((0.5, 0.5), 0.155, 0, 360, w=0.045)


def mail(c):
    c.rrect((0.10, 0.26, 0.90, 0.74), 0.06, w=W)
    c.line([(0.13, 0.31), (0.50, 0.56), (0.87, 0.31)], w=0.055)


def notes(c):
    c.rrect((0.18, 0.12, 0.82, 0.88), 0.05, w=W)
    for y in (0.36, 0.52, 0.68):
        c.line([(0.30, y), (0.70, y)], w=0.048)
    c.line([(0.30, 0.24), (0.52, 0.24)], w=0.048)


def calendar(c):
    c.rrect((0.12, 0.22, 0.88, 0.86), 0.06, w=W)
    c.line([(0.12, 0.40), (0.88, 0.40)], w=0.05)
    c.line([(0.32, 0.14), (0.32, 0.28)], w=0.058)
    c.line([(0.68, 0.14), (0.68, 0.28)], w=0.058)
    for y in (0.54, 0.70):
        for x in (0.30, 0.50, 0.70):
            c.circle((x, y), 0.035)


def clock(c):
    c.ring((0.5, 0.5), 0.34, w=W)
    c.line([(0.5, 0.5), (0.5, 0.28)], w=0.055)
    c.line([(0.5, 0.5), (0.66, 0.60)], w=0.055)
    c.circle((0.5, 0.5), 0.035)


def files(c):
    # folder with a tab
    c.rrect((0.10, 0.24, 0.52, 0.38), 0.04, w=0.05)
    c.rrect((0.10, 0.30, 0.90, 0.80), 0.07, w=W)
    c.line([(0.10, 0.44), (0.90, 0.44)], w=0.045)


def maps(c):
    # pin
    c.circle((0.5, 0.42), 0.24)
    c.poly([(0.32, 0.56), (0.68, 0.56), (0.5, 0.86)])
    c.erase_circle((0.5, 0.42), 0.09)


def store(c):
    c.rrect((0.14, 0.36, 0.86, 0.86), 0.05, w=W)
    c.arc((0.5, 0.36), 0.17, 180, 360, w=0.055)


def settings(c):
    c.ring((0.5, 0.5), 0.27, w=0.085)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        c.line([(0.5 + 0.27 * math.cos(a), 0.5 + 0.27 * math.sin(a)),
                (0.5 + 0.355 * math.cos(a), 0.5 + 0.355 * math.sin(a))], w=0.075)
    c.ring((0.5, 0.5), 0.085, w=0.055)


def weather(c):
    # sun peeking from behind a cloud
    c.ring((0.34, 0.32), 0.125, w=0.055)
    for k in range(5):
        a = math.radians(180 + k * 30)
        c.line([(0.34 + 0.185 * math.cos(a), 0.32 + 0.185 * math.sin(a)),
                (0.34 + 0.265 * math.cos(a), 0.32 + 0.265 * math.sin(a))], w=0.045)
    c.arc((0.46, 0.63), 0.11, 180, 360, w=0.058)
    c.arc((0.63, 0.63), 0.13, 180, 360, w=0.058)
    c.arc((0.78, 0.63), 0.09, 180, 360, w=0.058)
    c.line([(0.35, 0.63), (0.35, 0.75)], w=0.058)
    c.line([(0.87, 0.63), (0.87, 0.75)], w=0.058)
    c.line([(0.35, 0.75), (0.87, 0.75)], w=0.058)


GLYPHS = {
    'phone': phone, 'messages': messages, 'camera': camera, 'gallery': gallery,
    'music': music, 'video': video, 'browser': browser, 'mail': mail,
    'notes': notes, 'calendar': calendar, 'clock': clock, 'files': files,
    'maps': maps, 'store': store, 'settings': settings, 'weather': weather,
}
