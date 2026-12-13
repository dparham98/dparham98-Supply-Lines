"""Portrait-only mouth interior. Dimensions are millimetres in head rest space."""
from math import cos, sin, exp, tau
import numpy as np
import workshop as w


def bind(part, rig):
    ob = part.done()
    ob.modifiers.new('Follow head', 'ARMATURE').object = rig
    return ob


def arch(rig, upper, enamel):
    part = w.Part('Upper teeth' if upper else 'Lower teeth', 'head')
    # Adjacent crowns share a curved dental arch. Round the corners and
    # slightly shorten the lateral incisors so the edges catch soft light.
    widths = (8.4, 6.7, 7.3, 6.8) if upper else (5.5, 6.1, 6.8, 6.8)
    for side in (-1, 1):
        s = 0
        for i, width in enumerate(widths):
            length = (0, .65, .25, .8)[i]
            edge = 1676.65 + length if upper else 1680.15 - length
            rings = []
            for h, span, depth in [(0, .78, .33), (.35, .95, .62),
                                   (1.2, 1, .89), (4, 1.02, 1), (9, .88, .87)]:
                row = []
                for a in w.angles(20):
                    u = s + width * (.5 + .5 * span * w.sgnpow(cos(a), .48))
                    radius = 24 if upper else 22
                    r = radius + 2.15 * depth * w.sgnpow(sin(a), .64)
                    x = side * r * sin(u / radius)
                    y = (-95.5 if upper else -94.5) - r * cos(u / radius)
                    z = edge + (h if upper else -h) + .12 * side * cos(a)
                    row.append(w.V((x, y, z)) * .001)
                rings.append(row)
            part.loft(rings, enamel)
            s += width
    return bind(part, rig)


class Mouth:
    def __init__(self, rig):
        w.collection('Portrait • speech')
        enamel = w.mat('Ivory in lip shadow', 'cdc0aa', rough=.36, emit=.11)
        flesh = w.mat('Tongue', 'b75b59', rough=.42, emit=.32)
        self.upper = arch(rig, True, enamel)
        self.lower = arch(rig, False, enamel)
        tongue = w.Part('Tongue', 'head')
        rings = []
        for j in range(1, 30):
            a = j * tau / 60
            row = []
            for b in w.angles(32):
                x = 16 * sin(a) * cos(b)
                y = -90 - 22 * cos(a)
                z = 1673.8 + 6.2 * sin(a) * sin(b) - 1.1 * exp(-(x/2.3)**2)
                row.append(w.V((x, y, z)) * .001)
            rings.append(row)
        tongue.loft(rings, flesh)
        self.tongue = bind(tongue, rig)
        self.rest = [np.array([v.co[:] for v in ob.data.vertices])
                     for ob in (self.lower, self.tongue)]

    def pose(self, opened, phase):
        for ob in (self.upper, self.lower, self.tongue):
            ob.hide_render = opened <= 0
        if opened <= 0:
            return
        for ob, rest in zip((self.lower, self.tongue), self.rest):
            v = rest.copy()
            v[:, 1] += .002 * opened
            v[:, 2] -= .014 * opened
            if ob == self.tongue:
                # The tip lifts from the floor of the mouth between open vowels.
                tip = np.clip((-rest[:, 1] - .081) / .031, 0, 1)
                lift = .5 + .5 * sin(phase * 5.4 + 1.7)
                v[:, 2] += opened * tip * (.0071 + .0047 * lift)
                v[:, 1] -= opened * tip * .001 * lift
            ob.data.vertices.foreach_set('co', v.astype('f').ravel())
            ob.data.update()
