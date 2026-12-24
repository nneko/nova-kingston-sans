"""Describe tangent continuity without suppressing any geometry warnings."""
from math import atan2, degrees
from collections import defaultdict


def tangent_angles(commands):
    sites = defaultdict(list)
    for op, points in commands:
        if op == 'moveTo':
            first = last = complex(*points[0])
            edges = []
            continue
        edge = (last, first) if op == 'closePath' else (last, *(complex(*p) for p in points))
        last = edge[-1]
        if abs(edge[0] - last) > .001:
            edges.append(edge)
        if op == 'closePath':
            for left, right in zip(edges, edges[1:] + edges[:1]):
                p = left[-1]
                u, v = p - left[-2], right[1] - p
                if u and v:
                    vector = u.conjugate() * v
                    sites[p.real, p.imag].append(degrees(atan2(abs(vector.imag), vector.real)))
    return sites


def describe(kind, point, sites):
    angles = sites.get(tuple(point), [])
    if len(angles) != 1:
        return '', 'Inspect coincident or ambiguous joins'
    angle = angles[0]
    if kind == 'reverse' and angle < .001:
        return angle, 'Tangent-continuous S transition, inspect curvature'
    if kind == 'reverse':
        return angle, 'Curvature reversal with tangent change'
    if kind == 'jump':
        return angle, 'Unequal curvature at join'
    return angle, 'Tangent discontinuity'
