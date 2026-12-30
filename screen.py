"""Drawing: a table of any size in the terminal, and the menu to choose one."""
from session import log
from ui import curses, put

COLORS = (curses.COLOR_CYAN, curses.COLOR_MAGENTA, curses.COLOR_YELLOW, curses.COLOR_WHITE,
          curses.COLOR_GREEN, curses.COLOR_RED, curses.COLOR_BLUE)


def start_colors():
    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        for i, c in enumerate(COLORS, 1):
            if i == 7 and curses.COLORS >= 256:
                c = 75  # plain blue is hard to read on black
            curses.init_pair(i, c, -1)


def color(i, bold=False):
    return (curses.color_pair(i) if curses.has_colors() else 0) | (curses.A_BOLD if bold else 0)


class Pen:
    """Draws in the table's own units, inside a box of the screen."""

    def __init__(self, screen, top, left, wide, high):
        self.screen, self.oy, self.ox, self.wide, self.high = screen, top, left, wide, high

    color = staticmethod(color)

    def pos(self, x, y):
        return self.oy + round(y / 40 * (self.high - 1)), self.ox + round(x / 60 * (self.wide - 1))

    def text(self, x, y, text, attr=0):
        """Text with its middle at x."""
        row, col = self.pos(x, y)
        put(self.screen, row, col - len(text) // 2, text, attr)

    def block(self, x, y, wide, high, char, attr=0):
        top, left = self.pos(x - wide / 2, y - high / 2)
        foot, right = self.pos(x + wide / 2, y + high / 2)
        for row in range(top, max(top + 1, foot)):
            put(self.screen, row, left, char * max(1, right - left), attr)

    def line(self, ax, ay, bx, by, char, attr=0):
        steps = max(1, round(max(abs(bx - ax) / 60 * self.wide, abs(by - ay) / 40 * self.high)))
        for n in range(steps + 1):
            row, col = self.pos(ax + (bx - ax) * n / steps, ay + (by - ay) * n / steps)
            put(self.screen, row, col, char, attr)

    def top(self, text, attr=0):
        """A few words above the table, on the right."""
        put(self.screen, self.oy - 1, self.ox + self.wide - len(text) - 2, text, attr)


def paint(g, pen, trail=(), left=False, right=False):
    ink = color(g.INK)
    pen.line(6, 1, 50, 1, '═', ink)
    pen.line(1, 7, 6, 1, '╱', ink)
    pen.line(50, 1, 59, 11, '╲', ink)
    pen.line(1, 7, 1, 39, '║', ink)
    pen.line(59, 11, 59, 39, '║', ink)
    pen.line(54, 12, 54, 39, '│', ink)
    for ax, ay, bx, by, _ in g.WALLS[6:]:
        pen.line(ax, ay, bx, by, '│' if ax == bx else '╲' if (bx > ax) == (by > ay) else '╱', ink)
    for part in g.parts:
        part.paint(g, pen)
    for i, x in enumerate(g.TARGETS):
        pen.text(x, 3, '▼▼▼', color(4, True) if g.target_cool[i] > 0 else color(5) if g.down[i] else color(3))
    wide = max(3, round(g.BUMPER * 2 / 60 * pen.wide) - 2)
    tall = max(1, round(g.BUMPER * 2 / 40 * pen.high) - 2)
    for i, (x, y) in enumerate(g.BUMPERS):
        hot = any(getattr(p, 'hot', lambda _: False)(i) for p in g.parts)
        shade = color(4, True) if g.bumper_cool[i] > 0 else color(3, True) if hot else color(2, True)
        row, col = pen.pos(x, y)
        for n in range(-(tall // 2) - 1, tall // 2 + 2):
            if abs(n) > tall // 2:
                text = ('╭' if n < 0 else '╰') + '─' * wide + ('╮' if n < 0 else '╯')
            else:
                text = '(' + (('◆' if hot else '●') if n == 0 else '').center(wide) + ')'
            put(pen.screen, row + n, col - wide // 2 - 1, text, shade)
    for f in g.flippers:
        up = left if f.sign > 0 else right
        pen.line(f.x, f.y, *f.tip(), '━', color(3, True) if up else color(4))
    for x, y in trail[:-1]:
        pen.text(x, y, '·', color(4) | curses.A_DIM)
    pen.text(g.x, g.y, '●', color(3, True))
    pen.text(27.5, 39, g.S['DRAIN'], color(2))
    if not g.ball:
        pen.text(56.5, 38, '↑', color(5))


def board(h, w):
    """Where the table goes on a screen of this size: top, left, wide, high."""
    high = h - 8
    wide = min(w - 6, high * 3)
    return 4, (w - wide) // 2, wide, high


def choose(screen, tables, S, records, at=0):
    """The menu. The chosen table plays by itself. Returns its number, or None to quit."""
    from bot import Bot
    demo = bot = None
    shown = -1
    trail = []
    while True:
        h, w = screen.getmaxyx()
        key = screen.getch()
        if key in (27, ord('q'), ord('Q')):
            return None
        if key in (10, 13, curses.KEY_ENTER, ord(' ')):
            return at
        if key == curses.KEY_UP:
            at = (at - 1) % len(tables)
        if key == curses.KEY_DOWN:
            at = (at + 1) % len(tables)
        if ord('1') <= key < ord('1') + len(tables):
            at = key - ord('1')
        if at != shown or demo.over:
            demo = tables[at](S)
            bot = Bot(demo)
            shown = at
            log.info('menu table=%s', tables[at].ID)
            trail = []
        screen.erase()
        if w < 70 or h < 24:
            put(screen, 2, 2, S['RESIZE'])
            screen.refresh()
            continue
        bot.play(1 / 60)
        trail = (trail + [(demo.x, demo.y)])[-6:] if demo.ball else []
        put(screen, 1, 3, 'F L I P S P I R E', color(3, True))
        put(screen, 2, 3, S['MENU'], color(4))
        for i, table in enumerate(tables):
            row = 4 + i * 2
            best = records.get(table.ID, 0)
            put(screen, row, 1, ('► ' if i == at else '  ') + f'{i + 1} {table.NAME}', color(table.INK, True) if i == at else color(4))
            if best:
                put(screen, row, 26, str(best).rjust(6), color(2))
        left = 34
        wide = min(w - left - 2, (h - 6) * 3)
        high = max(16, min(h - 6, round(wide / 60 * 40 / 1.9)))
        paint(demo, Pen(screen, 2, left, wide, high), trail, *[
            any(n for n, f in zip(bot.hold, demo.flippers) if f.sign == s) for s in (1, -1)])
        put(screen, h - 3, 3, tables[at].BLURB, color(3))
        put(screen, h - 2, 3, S['MENU_KEYS'], color(4))
        screen.refresh()
