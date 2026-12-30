"""Seven more tables for Flipspire. Each is a layout plus parts of its own.

Units: a table is 60 wide and 40 high. On the smallest screen a character is
1.25 wide and 2.5 high, so everything here is drawn large.
"""
import math

from physics import Table

LANE = ((1, 1, 1, 40, .6), (59, 1, 59, 40, .6), (1, 1, 59, 1, .6), (54, 12, 54, 40, .6),
        (50, 1, 59, 11, .55), (1, 7, 6, 1, .55))
RAILS = ((5, 25, 5, 29, .5), (5, 29, 16, 34, .35), (50, 25, 50, 29, .5), (50, 29, 39, 34, .35))


class Part:
    """Something on a table with a life of its own."""

    def step(self, table, tick):
        """Time passes, ball or no ball."""

    def meet(self, table, tick):
        """The ball is in play: does it touch this?"""

    def carry(self, table, tick):
        """This part holds the ball."""

    def paint(self, table, pen):
        pass


def box(table, x, y, wide, high):
    """The point of a box that is nearest to the ball."""
    return (max(x - wide / 2, min(x + wide / 2, table.x)),
            max(y - high / 2, min(y + high / 2, table.y)))


# --- The Print Shop: hit the letters, spell the words -----------------------

class Type(Part):
    WORDS = ('BUMPER', 'LETTER', 'ARCADE', 'WIZARD', 'SILVER', 'PLAYER')
    SPOTS = ((7.5, 15), (15.5, 11.5), (23.5, 9), (31.5, 9), (39.5, 11.5), (47.5, 15))

    def __init__(self):
        self.count = 0
        self.lit = [False] * 6
        self.cool = [0] * 6

    @property
    def word(self):
        return self.WORDS[self.count % len(self.WORDS)]

    def step(self, table, tick):
        if any(self.cool):
            self.cool = [max(0, c - tick) for c in self.cool]

    def meet(self, table, tick):
        if not 6 < table.y < 18:
            return
        for i, (x, y) in enumerate(self.SPOTS):
            if not table.bounce(*box(table, x, y, 3.4, 2.2), table.BALL, .6, kick=7) or self.cool[i]:
                continue
            self.cool[i] = .3
            if self.lit[i]:
                table.score(20)
                continue
            self.lit[i] = True
            table.score(150)
            table.message = ' '.join(c if on else '_' for c, on in zip(self.word, self.lit))
            if all(self.lit):
                table.score(1500)
                table.message = table.S['WORD'].format(word=self.word)
                self.count += 1
                self.lit = [False] * 6
                self.cool = [.8] * 6

    def paint(self, table, pen):
        for i, (x, y) in enumerate(self.SPOTS):
            ink = pen.color(4, True) if self.cool[i] else pen.color(3, True) if self.lit[i] else pen.color(7)
            left, right = '▐▌' if self.lit[i] else '[]'
            pen.text(x, y, left + self.word[i] + right, ink)


class PrintShop(Table):
    ID, NAME, INK = 'printshop', 'The Print Shop', 7
    BLURB = 'Hit the lead letters and spell the word.'
    WALLS = LANE + RAILS
    BUMPERS = ((18, 20.5), (37, 20.5))
    TARGETS = ()

    def build(self):
        return [Type()]


# --- The Brickyard: a wall to break, and some of it is dynamite -------------

class Bricks(Part):
    COLUMNS, ROWS, WIDE, HIGH = 7, 4, 5.6, 2.55
    LEFT, TOP = 10.7, 9.5

    def __init__(self, table):
        self.walls = 0
        self.fresh(table)

    def fresh(self, table):
        self.bricks = {(c, r): 'brick' for c in range(self.COLUMNS) for r in range(self.ROWS)}
        for spot in table.random.sample(sorted(self.bricks), 3):
            self.bricks[spot] = 'dynamite'
        self.dust = {}
        self.wait = 0
        self.paid = False

    def middle(self, spot):
        return self.LEFT + spot[0] * self.WIDE, self.TOP + spot[1] * self.HIGH

    def smash(self, table, spot):
        kind = self.bricks.pop(spot, None)
        if not kind:
            return
        table.score(60)
        self.dust[spot] = .25
        table.message = table.S['BRICK']
        if kind == 'dynamite':
            for c in (-1, 0, 1):
                for r in (-1, 0, 1):
                    self.smash(table, (spot[0] + c, spot[1] + r))
            table.message = table.S['BOOM']

    def step(self, table, tick):
        if self.dust:
            self.dust = {s: t - tick for s, t in self.dust.items() if t > tick}
        if not self.bricks:
            self.wait -= tick
            # not on top of the ball
            if self.wait <= 0 and (not table.ball or table.lane or table.y > 24):
                self.fresh(table)

    def meet(self, table, tick):
        if not 7 < table.y < 20 or not self.bricks:
            near = []
        else:
            near = [(abs(self.middle(s)[0] - table.x) + abs(self.middle(s)[1] - table.y), s) for s in self.bricks]
        for _, spot in sorted(near)[:4]:
            if spot in self.bricks and table.bounce(*box(table, *self.middle(spot), self.WIDE, self.HIGH), table.BALL, .75, kick=3):
                self.smash(table, spot)
        if not self.bricks and not self.paid:
            self.paid = True  # once a wall, however long the new one waits
            self.walls += 1
            self.wait = 2
            table.score(2000)
            table.message = table.S['WALL']

    def paint(self, table, pen):
        for spot, kind in self.bricks.items():
            x, y = self.middle(spot)
            shade = '▓' if (spot[0] + spot[1]) % 2 else '▒'
            pen.block(x, y, self.WIDE, self.HIGH, shade, pen.color(6))
            if kind == 'dynamite':
                pen.text(x, y, 'TNT', pen.color(3, True))
        for spot in self.dust:
            pen.text(*self.middle(spot), '░░░', pen.color(4, True))


class Brickyard(Table):
    ID, NAME, INK = 'brickyard', 'The Brickyard', 6
    BLURB = 'Knock the wall down. Careful, some of it is TNT!'
    WALLS = LANE + RAILS
    BUMPERS = ((11, 24), (44, 24))
    BUMPER = 1.9
    TARGETS = ()

    def build(self):
        return [Bricks(self)]


# --- The Clock Tower: a hand that sweeps the ball round the hours -----------

class Clock(Part):
    X, Y, RING, HAND, SPEED = 27.5, 16, 9.6, 6.5, 1.5

    def __init__(self):
        self.angle = 0
        self.lit = [False] * 12
        self.flash = 0
        self.cool = 0

    def spot(self, hour):
        turn = hour * math.tau / 12
        return self.X + self.RING * 1.12 * math.sin(turn), self.Y - self.RING * math.cos(turn)

    def step(self, table, tick):
        self.angle = (self.angle + self.SPEED * tick) % math.tau
        self.flash = max(0, self.flash - tick)
        self.cool = max(0, self.cool - tick)

    def meet(self, table, tick):
        tip = self.X + self.HAND * math.sin(self.angle), self.Y - self.HAND * math.cos(self.angle)
        px, py = table.nearest(table.x, table.y, self.X, self.Y, *tip)
        if table.bounce(px, py, table.BALL + .5, .6, -(py - self.Y) * self.SPEED, (px - self.X) * self.SPEED, 4) and not self.cool:
            self.cool = .3
            table.score(30)
        for hour in range(12):
            x, y = self.spot(hour)
            if not self.flash and not self.lit[hour] and math.hypot(table.x - x, table.y - y) < 2.3:
                self.lit[hour] = True
                table.score(100)
                table.message = table.S['HOUR'].format(n=sum(self.lit))
                if all(self.lit):
                    table.score(3000)
                    self.lit = [False] * 12
                    self.flash = 2
                    table.message = table.S['MIDNIGHT']

    def paint(self, table, pen):
        for hour in range(12):
            ink = pen.color(4, True) if self.flash else pen.color(3, True) if self.lit[hour] else pen.color(5)
            pen.text(*self.spot(hour), str(hour or 12), ink)
        turn = round(self.angle / (math.tau / 8)) % 4
        for n in range(1, 8):
            r = self.HAND * n / 7
            pen.text(self.X + r * math.sin(self.angle), self.Y - r * math.cos(self.angle), '│╱─╲'[turn], pen.color(4, True))
        pen.text(self.X, self.Y, '◆', pen.color(3, True))


class ClockTower(Table):
    ID, NAME, INK = 'clocktower', 'The Clock Tower', 5
    BLURB = 'Ride the big hand and light all twelve hours.'
    WALLS = LANE + RAILS
    BUMPERS = ((9, 19), (46, 19))
    BUMPER = 2.2
    TARGETS = ()

    def build(self):
        return [Clock()]


# --- The Carousel: horses that go round, and turn when they are hit ---------

class Horses(Part):
    X, Y, RING, SIZE = 27.5, 14.5, 8.5, 2.0

    def __init__(self):
        self.angle = 0
        self.speed = .9
        self.cool = [0] * 5
        self.ridden = [False] * 4

    def spot(self, i):
        turn = self.angle + i * math.tau / 4
        return self.X + self.RING * math.cos(turn), self.Y + self.RING * math.sin(turn)

    def step(self, table, tick):
        self.angle = (self.angle + self.speed * tick) % math.tau
        if any(self.cool):
            self.cool = [max(0, c - tick) for c in self.cool]

    def meet(self, table, tick):
        for i in range(4):
            x, y = self.spot(i)
            moving = -(y - self.Y) * self.speed, (x - self.X) * self.speed
            if table.bounce(x, y, self.SIZE + table.BALL, .5, *moving, 14) and not self.cool[i]:
                self.cool[i] = .2
                self.speed = -self.speed
                self.ridden[i] = True
                table.score(75)
                table.message = table.S['HORSE'].format(n=sum(self.ridden))
                if all(self.ridden):
                    self.ridden = [False] * 4
                    table.score(1000)
                    table.message = table.S['RIDE']
        if table.bounce(self.X, self.Y, 1.3 + table.BALL, .5, kick=12) and not self.cool[4]:
            self.cool[4] = .3
            table.score(200)
            table.message = table.S['RING']

    def paint(self, table, pen):
        for n in range(24):
            turn = n * math.tau / 24
            pen.text(self.X + self.RING * math.cos(turn), self.Y + self.RING * math.sin(turn), '·', pen.color(2))
        for i in range(4):
            ink = pen.color(4, True) if self.cool[i] else pen.color(3, True) if self.ridden[i] else pen.color(5, True)
            face = '♞' if self.speed > 0 else '♘'
            pen.text(*self.spot(i), '(' + face + ')', ink)
        pen.text(self.X, self.Y, '(◎)', pen.color(4 if self.cool[4] else 3, True))


class Carousel(Table):
    ID, NAME, INK = 'carousel', 'The Carousel', 2
    BLURB = 'Hit a horse and the whole ride turns around.'
    WALLS = LANE + RAILS
    BUMPERS = ()
    TARGETS = (9, 46)

    def build(self):
        return [Horses()]


# --- Moon Base: hardly any gravity, and craters that spit the ball out ------

class Craters(Part):
    SPOTS = ((10, 17), (27.5, 21), (45, 17))

    def __init__(self):
        self.goal = 0
        self.inside = None
        self.left = 0
        self.cool = 0

    def step(self, table, tick):
        self.cool = max(0, self.cool - tick)
        if table.caught is not self:
            self.inside = None

    def meet(self, table, tick):
        if self.cool:
            return
        for i, (x, y) in enumerate(self.SPOTS):
            if math.hypot(table.x - x, table.y - y) < 2.4 and math.hypot(table.vx, table.vy) < 44:
                self.inside = i
                self.left = .8
                table.caught = self
                table.x, table.y, table.vx, table.vy = x, y, 0, 0
                if i == self.goal:
                    table.score(750)
                    self.goal = (i + 1 + table.random.randrange(2)) % 3
                    table.message = table.S['LANDED']
                else:
                    table.score(150)
                    table.message = table.S['CRATER']
                return

    def carry(self, table, tick):
        self.left -= tick
        if self.left <= 0:
            turn = table.random.uniform(-.7, .7)
            table.vx, table.vy = 30 * math.sin(turn), -30 * math.cos(turn)
            table.caught = None
            table.still = 0
            self.cool = .5

    def paint(self, table, pen):
        for i, (x, y) in enumerate(self.SPOTS):
            ink = pen.color(4, True) if i == self.inside else pen.color(3, True) if i == self.goal else pen.color(4)
            pen.text(x, y, '(___)' if i != self.goal else '(_▼_)', ink)
        for x, y in ((8, 8), (20, 4), (44, 7), (36, 25), (14, 25), (30, 15), (49, 12), (4, 21)):
            pen.text(x, y, '.', pen.color(7))


class MoonBase(Table):
    ID, NAME, INK = 'moonbase', 'Moon Base', 4
    BLURB = 'Hardly any gravity. Land in the marked crater!'
    GRAVITY = 11
    FASTEST = 52
    WALLS = LANE + RAILS
    BUMPERS = ((19, 11), (36, 11))
    BUMPER = 2.2
    TARGETS = ()

    def build(self):
        return [Craters()]


# --- Thunderstorm: wind that pushes the ball, lightning that charges clouds -

class Weather(Part):
    def __init__(self, table):
        self.time = table.random.uniform(0, 10)
        self.charged = 0
        self.until = 6
        self.flash = 0
        self.drops = [(table.random.uniform(2, 53), table.random.uniform(2, 33), table.random.uniform(.8, 1.3)) for _ in range(16)]

    @property
    def wind(self):
        return 9 * math.sin(self.time * .55) + 4 * math.sin(self.time * 1.7)

    def step(self, table, tick):
        self.time += tick
        self.flash = max(0, self.flash - tick)
        self.until -= tick
        if self.until <= 0:
            self.until = 6
            self.flash = .25
            self.charged = (self.charged + 1 + table.random.randrange(len(table.BUMPERS) - 1)) % len(table.BUMPERS)

    def meet(self, table, tick):
        table.vx += self.wind * tick
        # Table.roll has just scored the cloud: a charged one pays more.
        if table.bumper_cool[self.charged] == .15 and not self.flash:
            table.score(450)
            self.flash = .25
            self.until = 6
            table.message = table.S['STRIKE']
            self.charged = (self.charged + 1 + table.random.randrange(len(table.BUMPERS) - 1)) % len(table.BUMPERS)

    def paint(self, table, pen):
        lean = self.wind
        drop = '╱' if lean < -4 else '╲' if lean > 4 else '│'
        for x, y, fast in self.drops:
            fall = (y - 2 + self.time * 22 * fast) % 31
            pen.text(2 + (x - 2 + fall * lean / 22) % 51, 2 + fall, drop, pen.color(7))
        x, y = table.BUMPERS[self.charged]
        if self.flash:
            for n, bolt in enumerate('╲╱╲╱'):
                pen.text(x + (n % 2) * 1.3, y - 3.5 - 2.5 * n if y > 14 else y + 3.5 + 2.5 * n, bolt, pen.color(3, True))
        name = '◄◄ ' if lean < -8 else '◄ ' if lean < -2 else '► ' if 2 < lean <= 8 else '►► ' if lean > 8 else '· '
        pen.top(name + table.S['WIND'], pen.color(7))

    def hot(self, i):
        return i == self.charged


class Thunderstorm(Table):
    ID, NAME, INK = 'thunderstorm', 'Thunderstorm', 7
    BLURB = 'The wind pushes your ball. Hit the charged cloud!'
    WALLS = LANE + RAILS
    BUMPERS = ((13, 12), (27.5, 8), (42, 12), (20, 19.5), (35, 19.5))
    BUMPER = 2.1
    TARGETS = ()

    def build(self):
        return [Weather(self)]


# --- Upstairs, Downstairs: two floors, four flippers and an elevator --------

class Elevator(Part):
    X, BOTTOM, TOP = 3.4, 23.5, 10

    def __init__(self):
        self.riding = False
        self.open = True  # the first ride is free, then the bells call it
        self.cool = 0
        self.y = self.BOTTOM

    def step(self, table, tick):
        self.cool = max(0, self.cool - tick)
        if table.caught is not self:
            self.riding = False
            self.y = min(self.BOTTOM, self.y + 16 * tick)

    def meet(self, table, tick):
        if self.open and not self.cool and self.y == self.BOTTOM and table.x < 6 and 21.5 < table.y < 25.5:
            self.riding = True
            self.open = False
            table.caught = self
            table.vx = table.vy = 0
            table.x = self.X
            table.score(300)
            table.message = table.S['LIFT']

    def carry(self, table, tick):
        self.y -= 14 * tick
        table.x, table.y = self.X, self.y
        if self.y <= self.TOP:
            table.vx, table.vy = 20 + table.random.uniform(-3, 5), -14
            table.caught = None
            table.still = 0
            self.cool = 1

    def paint(self, table, pen):
        for n in range(6):
            pen.text(self.X + 2.4, self.TOP + 2 + n * 2.5, '┊', pen.color(7))
        pen.text(self.X, self.y + 1.6, '▀▀' if self.open or self.riding else '××', pen.color(3, True) if self.open or self.riding else pen.color(7))


class Bells(Part):
    """Downstairs: ring both and the elevator comes."""
    SPOTS = ((21, 26), (34, 26))

    def __init__(self, elevator):
        self.elevator = elevator
        self.rung = [False, False]
        self.cool = [0, 0]

    def step(self, table, tick):
        if any(self.cool):
            self.cool = [max(0, c - tick) for c in self.cool]

    def meet(self, table, tick):
        for i, (x, y) in enumerate(self.SPOTS):
            if table.bounce(x, y, 1.3 + table.BALL, .6, kick=9) and not self.cool[i]:
                self.cool[i] = .3
                self.rung[i] = True
                table.score(100)
                table.message = table.S['BELL']
                if all(self.rung):
                    self.rung = [False, False]
                    self.elevator.open = True
                    table.score(800)
                    table.message = table.S['DINNER']

    def paint(self, table, pen):
        for i, spot in enumerate(self.SPOTS):
            pen.text(*spot, '(♪)', pen.color(4, True) if self.cool[i] else pen.color(3, True) if self.rung[i] else pen.color(5))


class TwoFloors(Table):
    ID, NAME, INK = 'twofloors', 'Upstairs, Downstairs', 3
    BLURB = 'Two floors, four flippers and an elevator.'
    WALLS = LANE + RAILS + ((6.5, 15.5, 14, 19, .4), (54, 14.5, 43, 19, .4))
    BUMPERS = ((20, 8.5), (35, 8.5))
    BUMPER = 2.2
    TARGETS = (11, 27.5, 44)
    FLIPPERS = Table.FLIPPERS + ((14, 19, 1, 6.5), (43, 19, -1, 6.5))

    def build(self):
        elevator = Elevator()
        return [elevator, Bells(elevator)]


TABLES = (Table, PrintShop, Brickyard, ClockTower, Carousel, MoonBase, Thunderstorm, TwoFloors)
