"""Tiny isometric drawing helpers (pure SVG strings). Used by generate_diagrams.py."""
import math
C, S = math.cos(math.radians(30)), 0.5

def P(x, y, z, ox, oy):
    return (ox + (x - y) * C, oy + (x + y) * S - z)

def pts(L):
    return ' '.join('%.1f,%.1f' % p for p in L)

def shade(hexcol, f):
    h = hexcol.lstrip('#'); r, g, b = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    f = max(0, min(1.6, f)); r, g, b = [max(0, min(255, int(v * f))) for v in (r, g, b)]
    return '#%02x%02x%02x' % (r, g, b)

def box(x, y, z, w, d, h, col, ox, oy, top=None, stroke='#0b0d18', sw=1.2, op=1.0, extra=''):
    """Axis-aligned box. Visible faces: top, left (+y face), right (+x face)."""
    t = top or shade(col, 1.18); l = shade(col, 0.86); r = shade(col, 0.62)
    A = lambda a, b, c: P(a, b, c, ox, oy)
    topf = [A(x, y, z + h), A(x + w, y, z + h), A(x + w, y + d, z + h), A(x, y + d, z + h)]
    leftf = [A(x, y + d, z), A(x + w, y + d, z), A(x + w, y + d, z + h), A(x, y + d, z + h)]
    rightf = [A(x + w, y, z), A(x + w, y + d, z), A(x + w, y + d, z + h), A(x + w, y, z + h)]
    s = 'stroke="%s" stroke-width="%s" stroke-linejoin="round" opacity="%s" %s' % (stroke, sw, op, extra)
    return ('<polygon points="%s" fill="%s" %s/><polygon points="%s" fill="%s" %s/><polygon points="%s" fill="%s" %s/>'
            % (pts(leftf), l, s, pts(rightf), r, s, pts(topf), t, s))

def top_text(x, y, z, lines, ox, oy, fill='#fff', anchor='start'):
    """Text lying on a horizontal face whose back corner is (x, y, z). lines = [(text, size, weight, color|None, dy)]"""
    ex, ey = P(x, y, z, ox, oy)
    out = ['<g transform="matrix(%.4f,%.4f,%.4f,%.4f,%.1f,%.1f)" font-family="Inter,Segoe UI,Helvetica,Arial,sans-serif">' % (C, S, -C, S, ex, ey)]
    yy = 0
    for (t, size, weight, col, dy) in lines:
        yy += dy
        out.append('<text x="0" y="%.1f" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s">%s</text>' % (yy, size, weight, col or fill, anchor, t))
    out.append('</g>')
    return ''.join(out)

def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
