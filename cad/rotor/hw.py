"""Bolts, studs, nuts, washers. Local frame: the part stands on z = 0 and points along +z."""
from params import *
from lib import *
def washer(d): af = THREADS[d][4]; return tube(af / 2, d / 2 + 1, 0, 5 if d < 64 else 8)
def nut(d):
    t = THREADS[d]; body = hexagon(t[2], 0, t[3], d / 2)
    return one(body & turned([(0, 0), (t[2] * .5, 0), (t[2] * .578, t[2] * .045), (t[2] * .578, t[3] - t[2] * .045), (t[2] * .5, t[3]), (0, t[3])]))
def stud(d, L, thread_a, thread_b, waist=stud_waist):
    """Turned stud: thread, relieved waist at stud_waist times d so the shank stretches and the first thread is not the weakest place, thread."""
    r = d / 2; w = r * waist; c = .08 * d
    return turned([(0, 0), (r - c, 0), (r, c), (r, thread_a), (w, thread_a + r - w), (w, L - thread_b - r + w), (r, L - thread_b), (r, L - c), (r - c, L), (0, L)])
