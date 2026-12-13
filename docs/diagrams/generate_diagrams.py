#!/usr/bin/env python3
"""Regenerates the LearnCast architecture figures (SVG). Run:  python3 generate_diagrams.py
PNG renders can be produced with any browser (see render_png.py)."""
import base64, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from iso import *

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'images')
os.makedirs(OUT, exist_ok=True)
FONT = 'Inter,Segoe UI,Helvetica,Arial,sans-serif'
ORANGE, AMBER, VIOLET, TEAL, INK, PAPER = '#FF4A1C', '#FFB020', '#6A78FF', '#1FB8A6', '#0D1022', '#F4F6FF'

def logo_data():
    p = os.path.join(HERE, 'logo_white_small.png')
    return 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()

def head(W, H, title, bg=INK):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s" font-family="%s">'
            '<defs><linearGradient id="gBrand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FF3B00"/><stop offset="1" stop-color="#FF9A00"/></linearGradient>'
            '<radialGradient id="gGlow" cx="50%%" cy="35%%" r="70%%"><stop offset="0" stop-color="#232a5e"/><stop offset="1" stop-color="%s"/></radialGradient>'
            '<marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#FFB020"/></marker>'
            '<marker id="arrW" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#C9CEF5"/></marker>'
            '<filter id="shadow" x="-20%%" y="-20%%" width="140%%" height="160%%"><feDropShadow dx="0" dy="18" stdDeviation="16" flood-color="#000" flood-opacity=".45"/></filter></defs>'
            '<rect width="%d" height="%d" fill="url(#gGlow)"/>' % (W, H, W, H, esc(title), FONT, bg, W, H))

def t(x, y, s, size=22, fill='#fff', weight=400, anchor='start', extra=''):
    return '<text x="%.1f" y="%.1f" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s" %s>%s</text>' % (x, y, size, weight, fill, anchor, extra, esc(s))

def pill(x, y, w, h, fill, stroke=None, r=None):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"%s/>' % (x, y, w, h, r if r is not None else h / 2, fill, (' stroke="%s"' % stroke) if stroke else '')

# ------------------------------------------------------------------ FIGURE 1: 3D framework
def fig_3d():
    W, H = 2560, 1440
    SW, SD, T, GAP = 740, 250, 24, 262
    ox = 1280 - (SW - SD) * C / 2; oy0 = 905
    layers = [   # bottom -> top
        dict(name='DATA', sub='Persistent and shared state', col=TEAL, blocks=[
            ('LIVE ROOM STORE', ['files · flock + atomic write', 'head.json · chat · hands', 'polls · presence · locks'], 330),
            ('MARIADB / MYSQL', ['classes · students', 'attendance · poll results', 'administrators (bcrypt)'], 330)]),
        dict(name='APPLICATION', sub='Small PHP API: validate, publish', col=VIOLET, blocks=[
            ('INGEST', ['push.php', 'audio · frames'], 168),
            ('INTERACT', ['chat · hands', 'polls · mic grant'], 168),
            ('CONTROL', ['presence · lock', 'send-out · help'], 168),
            ('ACCESS', ['join · sessions', 'CSRF · rate limits'], 168)]),
        dict(name='DELIVERY EDGE', sub='Static files, no PHP to read', col=AMBER, blocks=[
            ('HEAD POINTER', ['head.json', '≈300 B · 5×/s'], 168),
            ('AUDIO', ['a_N.bin', 'ADPCM · 200 ms'], 168),
            ('BOARD / SCREEN', ['f_N.webp', 'fast + sharp'], 168),
            ('CDN (optional)', ['cache immutable', 'files at the edge'], 168)]),
        dict(name='EXPERIENCE', sub='Browser apps: nothing to install', col=ORANGE, blocks=[
            ('INSTRUCTOR STUDIO', ['board · screen · voice', 'polls · people · PDF'], 232),
            ('STUDENT ROOM', ['hear · see · zoom · save', 'chat · raise hand · help'], 232),
            ('ADMIN CONSOLE', ['schedule · attendance', 'QR share · Excel export'], 232)]),
    ]
    out = [head(W, H, 'LearnCast 3D framework: four layers from browser to data')]
    out.append('<g opacity=".07" stroke="#8fa0ff">' + ''.join('<line x1="0" y1="%d" x2="%d" y2="%d"/>' % (y, W, y) for y in range(60, H, 60)) + '</g>')
    def sx(xs, ys): return ox + (xs - ys) * C
    def sy(xs, ys, z): return oy0 + (xs + ys) * S - z
    for k, L in enumerate(layers):
        z = k * GAP; oy = oy0
        out.append('<g filter="url(#shadow)">' + box(0, 0, z, SW, SD, T, '#2a3170', ox, oy, top='#323b86', stroke='#0b0d18', sw=1.5) + '</g>')
        A = lambda a, b, c: P(a, b, c, ox, oy)
        out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="5" stroke-linejoin="round" opacity=".95"/>' % (pts([A(0, SD, z + T), A(SW, SD, z + T), A(SW, 0, z + T)]), L['col']))
        n = len(L['blocks']); bw = L['blocks'][0][2]; gap = 18; total = n * bw + (n - 1) * gap; x0 = (SW - total) / 2
        bd, bh = 172, 46
        for i, (name, lines, w) in enumerate(L['blocks']):
            bx = x0 + i * (bw + gap); by = SD - bd - 30
            out.append(box(bx, by, z + T, w, bd, bh, L['col'], ox, oy, top=shade(L['col'], 1.12), sw=1.3))
            tl = [(esc(name), round(min(19, (w - 26) / (len(name) * 0.66)), 1), 800, '#0b0d18', 28)] + [(esc(s), 14.5, 600, '#101226', 21) for s in lines]
            out.append(top_text(bx + 12, by + 8, z + T + bh, tl, ox, oy))
    zD, zA, zX, zE = 0, GAP, 2 * GAP, 3 * GAP
    leftx = sx(0, SD) - 64; rightx = sx(SW, 0) + 64
    def seg(x, y1, y2, col, both=False):
        m = ' marker-start="url(#arr)"' if both else ''
        return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="4.5" stroke-dasharray="11 8"%s marker-end="url(#arr)"/>' % (x, y1, x, y2, col, m)
    def lane(xr, y, a, b, col, w=320, left=False):
        xx = xr - w - 16 if left else xr + 16
        return pill(xx, y - 40, w, 80, '#12162f', col, 16) + t(xx + 18, y - 6, a, 19.5, '#fff', 800, extra='letter-spacing=".5"') + t(xx + 18, y + 22, b, 16, '#C9CEF5', 500)
    # left lane: write / control  (Experience <-> Application)
    yl1 = sy(0, SD, zE + T) + 40; yl2 = sy(0, SD, zA + T) + 2
    out.append(seg(leftx, yl1, yl2, ORANGE, both=True)); out.append(lane(leftx, (yl1 + yl2) / 2, 'WRITE / CONTROL PATH', 'HTTPS POST: push, chat, votes', ORANGE, 320, True))
    # right lane: read (Edge -> Experience), publish (Application -> Edge), persist (Data <-> Application)
    yr1 = sy(SW, 0, zX + T) + 2; yr2 = sy(SW, 0, zE + T) + 56
    out.append(seg(rightx, yr1, yr2, AMBER)); out.append(lane(rightx, (yr1 + yr2) / 2 + 8, 'READ / DELIVERY PATH', 'HTTP GET: head.json + media', AMBER))
    yp1 = sy(SW, 0, zA + T) + 2; yp2 = sy(SW, 0, zX + T) + 56
    out.append(seg(rightx, yp1, yp2, VIOLET)); out.append(lane(rightx, (yp1 + yp2) / 2 + 8, 'PUBLISH', 'write the object, then move the pointer', VIOLET))
    yd1 = sy(SW, 0, zD + T) + 56; yd2 = sy(SW, 0, zA + T) + 2
    out.append(seg(rightx, yd2 + 0, yd1, TEAL, both=True)); out.append(lane(rightx, (yd1 + yd2) / 2 + 10, 'PERSIST', 'lock + atomic write · SQL', TEAL))
    # layer tags (left)
    for k, L in enumerate(layers):
        z = k * GAP; yc = oy0 - z - T + (SW + SD) * S / 2; xl = 70
        out.append(pill(xl, yc - 46, 410, 92, '#12162f', L['col'], 18) + '<circle cx="%d" cy="%.1f" r="25" fill="%s"/>' % (xl + 44, yc, L['col']) + t(xl + 44, yc + 10, str(4 - k), 27, '#0b0d18', 900, 'middle'))
        out.append(t(xl + 86, yc - 6, L['name'], 24, '#fff', 900, extra='letter-spacing="2"') + t(xl + 86, yc + 24, L['sub'], 16.5, '#C9CEF5', 500))
    # title block bottom-left (below the four layer tags)
    out.append('<image href="%s" x="70" y="1196" width="250" height="70"/>' % logo_data())
    out.append(t(70, 1316, 'Framework architecture · 3D layered view', 34, '#fff', 800))
    out.append(t(70, 1352, 'Live classroom delivery over plain HTTP: no WebSocket, no media server, no plug-ins.', 18, '#C9CEF5', 500))
    # right panels
    px = 2130; py = 150; pw = 400
    out.append(pill(px, py, pw, 470, '#12162f', '#2f3770', 24) + t(px + 26, py + 52, 'DESIGN PRINCIPLES', 19, AMBER, 800, extra='letter-spacing="2"'))
    pr = [('Pointer + immutable objects', 'one tiny file says what is new'), ('Zero PHP on the read path', 'viewers never queue for PHP'),
          ('Write once, read by many', 'cost follows files, not viewers'), ('Adapt, never pile up', 'one upload in flight, latest wins'),
          ('Idle room = no PHP work', 'API runs only when a counter moves')]
    for i, (a, b) in enumerate(pr):
        yy = py + 106 + i * 72
        out.append('<circle cx="%d" cy="%d" r="9" fill="url(#gBrand)"/>' % (px + 38, yy - 7) + t(px + 60, yy, a, 20, '#fff', 700) + t(px + 60, yy + 25, b, 16, '#C9CEF5', 500))
    fy = py + 500
    out.append(pill(px, fy, pw, 430, '#12162f', '#2f3770', 24) + t(px + 26, fy + 52, 'KEY FIGURES', 19, AMBER, 800, extra='letter-spacing="2"'))
    kf = [('≈ 65 kbps', 'voice: IMA-ADPCM, 200 ms packets'), ('≈ 300 bytes', 'head pointer, polled 5× per second'),
          ('1280 → 1920', 'fast frames, then one sharp frame'), ('1,000', 'viewers per class (design target*)')]
    for i, (a, b) in enumerate(kf):
        yy = fy + 116 + i * 78
        out.append(t(px + 26, yy, a, 32, '#fff', 900) + t(px + 26, yy + 27, b, 16, '#C9CEF5', 500))
    out.append(t(2530, 1414, '* Design target. Validate on your own server with the included tests/load_1000.js.', 15.5, '#8d95d6', 500, 'end'))
    out.append(t(70, 1414, 'LearnCast · Architecture series · Figure 1 of 3', 16, '#8d95d6', 500))
    out.append('</svg>')
    open(os.path.join(OUT, 'learncast-3d-framework.svg'), 'w').write('\n'.join(out))

if __name__ == '__main__':
    fig_3d()
    try:
        import fig2d; fig2d.build(head, t, pill, OUT, logo_data, ORANGE, AMBER, VIOLET, TEAL, INK)
    except ImportError:
        pass
    print('done')
