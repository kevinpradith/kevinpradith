"""Blocks in the oblique view of the letter E: from the front, a little from above and from the right."""

from .canvas import SIGNAL, TEAL, num

# One block across, one up, and how deep a block is.
ACROSS, UP, BACK = (34, 6), (0, -35), (15, -10)

# The front, the top and the right side of a block, and the same for the one block to look at.
PLAIN = TEAL, "#a8f1ea", "#0a6b63"
HOT = SIGNAL, "#ffb598", "#a8370a"


def add(*points):
    return sum(x for x, _ in points), sum(y for _, y in points)


def times(point, by):
    return point[0] * by, point[1] * by


def polygon(points):
    return "M" + "L".join(f"{num(x)} {num(y)}" for x, y in points) + "Z"


def face(at, a, b):
    """The four corners that two steps from a point make."""
    return polygon([at, add(at, a), add(at, a, b), add(at, b)])


def block(at, across=ACROSS, up=UP, back=BACK, colours=PLAIN):
    """A block with its front left corner at a point."""
    front, top, side = colours
    return (f'<path d="{face(add(at, up), across, back)}" fill="{top}"/><path d="{face(add(at, across), back, up)}" fill="{side}"/>'
            f'<path d="{face(at, across, up)}" fill="{front}"/>')
