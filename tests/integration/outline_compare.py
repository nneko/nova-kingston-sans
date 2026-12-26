"""Canonicalize redundant CFF line splits without approximating curves."""


def normalized(commands, *, diagonals=False):
    result = []
    # Restore the implicit closing segment before merging collinear runs.
    # Otherwise SVG's explicit return can absorb the last line while CFF
    # retains it (e.g. the first contour of U+3900).
    def closed():
        for op, pts in commands:
            if op == "moveTo":
                first = pts
            elif op == "closePath":
                # A two-edge out-and-back contour carries an explicit reversal.
                # Its last vertex must survive the implicit return.
                if not (len(result)>=3 and result[-3][0]=="moveTo" and
                        result[-2][0]==result[-1][0]=="lineTo"):
                    yield "lineTo", first
            yield op, pts

    for op, pts in closed():
        if op == "moveTo":
            start = pts[0]
        elif op == "lineTo":
            end = pts[0]
            middle = result[-1][1][-1]
            if middle == end:
                continue
            if result[-1][0] == "lineTo":
                origin = result[-2][1][-1]
                # Type 2 specialization joins adjacent horizontal or vertical
                # runs. Only erase a strictly interior point on the same line.
                dx,dy = middle[0]-origin[0], middle[1]-origin[1]
                ex,ey = end[0]-middle[0], end[1]-middle[1]
                # Exactly collinear and forward, including diagonals.
                # Do not round a shallow kink into a straight line.
                if (diagonals or dx == 0 or dy == 0) and dx*ey == dy*ex and dx*ex + dy*ey > 0:
                    result.pop()
        elif op == "closePath":
            while result[-1][0] == "lineTo" and max(
                    abs(x-y) for x,y in zip(result[-1][1][0], start)) < .001:
                result.pop()
        result.append((op, pts))
    return result


def comparable(left, right):
    """Keep corresponding vertices when CFF rounding perturbs a diagonal."""
    a,b = normalized(left), normalized(right)
    if len(a) == len(b):
        return a,b
    # A removed diagonal point is equivalent only when strictly interior.
    # Leave all non-collinear vertices for the point-by-point check.
    return normalized(a,diagonals=True),normalized(b,diagonals=True)
