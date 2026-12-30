"""A player made of a few rules: for the demo in the menu and for judging tables."""


class Bot:
    CARE = {'none': 0, 'mash': 0, 'poor': .12, 'good': .5}

    def __init__(self, table, skill='good'):
        self.table = table
        self.skill = skill
        self.hold = [0] * len(table.flippers)
        self.aim = 0
        self.flips = 0

    def play(self, dt=1 / 60):
        t = self.table
        r = t.random
        if not t.ball and not t.over:
            if t.pull is None:
                t.plunger()
                self.aim = r.random() * .9 + .05
            elif abs(t.power() - self.aim) < .03:
                t.plunger()
        for i, f in enumerate(t.flippers):
            self.hold[i] = max(0, self.hold[i] - 1)
            if self.hold[i]:
                continue
            along = (t.x - f.x) * f.sign
            near = 2 < along < f.LENGTH + 1 and -4 < t.y - f.y - along * .3 < .6 and t.vy > -3
            if self.skill == 'mash' and r.random() < .05 or near and r.random() < self.CARE[self.skill]:
                self.hold[i] = 11
                self.flips += 1
        sides = [any(h for h, f in zip(self.hold, t.flippers) if f.sign == s) for s in (1, -1)]
        t.step(dt, *sides)
