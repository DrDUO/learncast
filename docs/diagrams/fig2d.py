"""Figures 2 and 3 (flat architecture views)."""
import os
from iso import esc

def build(head, t, pill, OUT, logo_data, ORANGE, AMBER, VIOLET, TEAL, INK):
    fig_system(head, t, pill, OUT, logo_data, ORANGE, AMBER, VIOLET, TEAL)
    fig_flow(head, t, pill, OUT, logo_data, ORANGE, AMBER, VIOLET, TEAL)

def card(x, y, w, h, title, lines, col, tsize=22, lsize=17, fill='#161a38'):
    o = ['<rect x="%d" y="%d" width="%d" height="%d" rx="16" fill="%s" stroke="%s" stroke-width="2"/>' % (x, y, w, h, fill, col),
         '<rect x="%d" y="%d" width="8" height="%d" rx="4" fill="%s"/>' % (x + 1, y + 14, h - 28, col),
         '<text x="%d" y="%d" font-size="%d" font-weight="800" fill="#fff">%s</text>' % (x + 26, y + 36, tsize, esc(title))]
    for i, s in enumerate(lines):
        o.append('<text x="%d" y="%d" font-size="%d" font-weight="500" fill="#C9CEF5">%s</text>' % (x + 26, y + 36 + 28 * (i + 1), lsize, esc(s)))
    return ''.join(o)

def zone(x, y, w, h, title, col):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="26" fill="#0f1330" stroke="%s" stroke-width="2.5" stroke-dasharray="4 0" opacity=".98"/>' % (x, y, w, h, col)
            + '<rect x="%d" y="%d" width="%d" height="54" rx="26" fill="%s" opacity=".95"/><rect x="%d" y="%d" width="%d" height="30" fill="%s" opacity=".95"/>' % (x, y, w, col, x, y + 24, w, col)
            + '<text x="%d" y="%d" font-size="25" font-weight="900" fill="#0b0d18" letter-spacing="2">%s</text>' % (x + 26, y + 36, esc(title)))

def num(x, y, n, col='#FFB020'):
    return '<circle cx="%d" cy="%d" r="19" fill="%s" stroke="#0b0d18" stroke-width="3"/><text x="%d" y="%d" font-size="21" font-weight="900" fill="#0b0d18" text-anchor="middle">%s</text>' % (x, y, col, x, y + 7.5, n)

def arrow(d, col='#FFB020', dash=False, w=4.5, both=False):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%s"%s marker-end="url(#arr)"%s/>' % (d, col, w, ' stroke-dasharray="11 8"' if dash else '', ' marker-start="url(#arr)"' if both else '')

def fig_system(head, t, pill, OUT, logo_data, ORANGE, AMBER, VIOLET, TEAL):
    W, H = 2560, 1440; o = [head(W, H, 'LearnCast system architecture')]
    o.append('<image href="%s" x="70" y="48" width="250" height="70"/>' % logo_data())
    o.append(t(350, 92, 'System architecture', 46, '#fff', 800) + t(350, 130, 'Who talks to whom, over what, and where the state lives', 22, '#C9CEF5', 500))
    zy, zh = 190, 1040
    o.append(zone(70, zy, 700, zh, 'INSTRUCTOR BROWSER', ORANGE)); o.append(zone(900, zy, 820, zh, 'SERVER  (Apache / nginx + PHP, HTTPS)', VIOLET)); o.append(zone(1850, zy, 640, zh, 'STUDENT BROWSER', AMBER))
    ix, iw = 100, 640
    o.append(card(ix, zy + 80, iw, 150, 'Capture', ['Microphone (AudioWorklet, off the main thread)', 'Screen share (getDisplayMedia, up to 1920×1080)', 'Whiteboard canvas (pen, shapes, images, groups)'], ORANGE))
    o.append(card(ix, zy + 250, iw, 150, 'Encode', ['Voice: IMA-ADPCM 16 kHz ≈ 65 kbps, 200 ms packets', 'Board: change detection, WebP (JPEG fallback)', 'Fast 1280×640 while moving, one sharp 1920×960 on pause'], ORANGE))
    o.append(card(ix, zy + 420, iw, 150, 'Adaptive uplink', ['One upload in flight, latest frame wins', 'Quality ladder follows measured upload time', 'Delay stays bounded instead of piling up'], ORANGE))
    o.append(card(ix, zy + 590, iw, 150, 'Teaching tools', ['Polls · people list · raise-hand queue · give mic', 'Lock room · send student out · help-button counts', 'Record lecture · download all pages as PDF'], ORANGE))
    o.append(card(ix, zy + 790, iw, 120, 'Admin console (separate login)', ['Schedule classes · QR / WhatsApp share · attendance export'], '#c77dff'))
    sx = 930
    # row A: PHP API (wide)
    o.append(card(sx, zy + 80, 760, 200, 'PHP API  (writes and control)', [], VIOLET, 22))
    left = ['push.php   ingest audio and frames', 'chat.php · interact.php   chat, hands, polls', 'mic.php   instructor-granted speaker']
    right = ['presence.php   heartbeat + help flag', 'kick.php · lock.php   room control', 'command.php   join and start']
    for i, (l, r) in enumerate(zip(left, right)):
        o.append(t(sx + 26, zy + 80 + 76 + 36 * i, l, 17.5, '#C9CEF5', 500) + t(sx + 410, zy + 80 + 76 + 36 * i, r, 17.5, '#C9CEF5', 500))
    # row B: store | static delivery
    o.append(card(sx, zy + 320, 360, 230, 'Live room store', ['One folder per class, named by an', 'HMAC token: head, chat, interactions,', 'hands, kicks, locked, presence', 'flock + atomic temp-file rename'], TEAL, 22, 16.5))
    o.append(card(sx + 410, zy + 320, 350, 230, 'Static delivery (no PHP)', ['head.json   ≈300 B pointer', 'a_N.bin   audio packets', 'f_N.webp   board / screen frames', 'Files never change once written'], AMBER, 22, 16.5))
    # row C: database | isolation
    o.append(card(sx, zy + 590, 360, 170, 'MariaDB / MySQL', ['classes · students · attendance', 'poll results · administrators', 'prepared statements only'], TEAL, 22, 16.5))
    o.append(card(sx + 410, zy + 590, 350, 170, 'Isolation by design', ['Viewers never hold a PHP worker', 'Idle room = no PHP requests', 'Old files are garbage-collected'], '#8d95d6', 22, 16.5))
    # row D: security
    o.append(card(sx, zy + 800, 760, 190, 'Security and fairness controls', ['Sessions (HttpOnly, SameSite) · CSRF tokens · bcrypt · unguessable room tokens', 'Rate limits on sign-in, chat and interactions · file-signature and size checks', 'Instructor-only actions verified server-side (grant mic, lock room, send out)'], '#ff6b8b', 22, 16.5))
    sx2, sw2 = 1880, 580
    o.append(card(sx2, zy + 80, sw2, 170, 'Room client', ['Chat · hands · polls fetched when a counter moves', 'Pulls spread out (0.7 s gap + random jitter)', 'Heartbeat every 12 s (carries the help flag)'], AMBER))
    o.append(card(sx2, zy + 270, sw2, 170, 'Viewer engine', ['Polls head.json every 200 ms', 'Fetches only new audio and frame files', 'Jitter-buffer player, adaptive ±3–5 % rate'], AMBER))
    o.append(card(sx2, zy + 460, sw2, 170, 'Student tools', ['Pinch-zoom · enlarge · save board as PNG', 'Connection badge (Good / Weak / Poor)', 'Can’t hear · can’t see · slow down'], AMBER))
    o.append(card(sx2, zy + 650, sw2, 120, 'Speaks only when granted', ['One student at a time, the instructor decides'], AMBER))
    o.append(card(sx2, zy + 790, sw2, 120, 'Optional CDN in front', ['Caches the immutable a_N / f_N files'], '#8d95d6', fill='#12162f'))
    # arrows
    o.append(arrow('M %d %d H 835 V %d H %d' % (ix + iw + 4, zy + 495, zy + 140, sx - 6), ORANGE)); o.append(num(835, zy + 330, '1', ORANGE))
    o.append(arrow('M %d %d V %d' % (sx + 180, zy + 284, zy + 316), VIOLET)); o.append(num(sx + 232, zy + 300, '2', VIOLET))
    o.append(arrow('M %d %d H %d' % (sx + 364, zy + 435, sx + 406), TEAL)); o.append(num(sx + 385, zy + 395, '3', TEAL))
    o.append(arrow('M %d %d H 1790 V %d H %d' % (sx + 764, zy + 435, zy + 355, sx2 - 6), AMBER)); o.append(num(1790, zy + 395, '4', AMBER))
    o.append(arrow('M %d %d H %d' % (sx2 - 6, zy + 165, sx + 764), VIOLET, True)); o.append(num(1790, zy + 165, '5', VIOLET))
    o.append(arrow('M %d %d H 912 V %d H %d' % (sx - 2, zy + 262, zy + 675, sx - 4), VIOLET, True, 3.5)); o.append(t(1036, zy + 590 - 14, '', 1))
    legs = [('1', 'Instructor pushes encoded audio and frames (HTTPS POST, session + CSRF)', ORANGE), ('2', 'PHP validates, takes the room lock, writes the object atomically, then moves the pointer', VIOLET),
            ('3', 'The same folder is served directly by the web server as static files', TEAL), ('4', 'Students read head.json and only the new files (optionally through a CDN)', AMBER),
            ('5', 'Chat, votes, hands and heartbeats go back through the PHP API, only when something changed', VIOLET)]
    cols = [(92, 1290), (92 + 840, 1290), (92 + 1680, 1290), (92, 1338), (92 + 840, 1338)]
    for (n, s_, c), (lx, ly) in zip(legs, cols):
        o.append(num(lx, ly, n, c) + t(lx + 32, ly + 7, s_, 17.5, '#C9CEF5', 500))
    o.append(t(70, 1414, 'LearnCast · Architecture series · Figure 2 of 3', 16, '#8d95d6', 500))
    o.append('</svg>')
    open(os.path.join(OUT, 'learncast-system-architecture.svg'), 'w').write('\n'.join(o))

def fig_flow(head, t, pill, OUT, logo_data, ORANGE, AMBER, VIOLET, TEAL):
    W, H = 2560, 1440; o = [head(W, H, 'LearnCast live delivery flow')]
    o.append('<image href="%s" x="70" y="48" width="250" height="70"/>' % logo_data())
    o.append(t(350, 92, 'Live delivery flow', 46, '#fff', 800) + t(350, 130, 'One write, many reads: how a voice packet, a board frame and a chat message reach the class', 22, '#C9CEF5', 500))
    lanes = [('VOICE', ORANGE, [('Capture', 'mic → AudioWorklet', '16 kHz mono'), ('Encode', 'IMA-ADPCM', '≈ 1.6 KB per 200 ms'), ('Publish', 'POST push.php', 'write a_N.bin, then head.as = N'),
                                ('Fetch', 'students see head change', 'GET a_N.bin (static)'), ('Play', 'jitter buffer ≈ 0.28 s', 'skips ahead if > 1 s behind')]),
             ('BOARD / SCREEN', AMBER, [('Detect', 'pixels changed?', '256×128 sample, any small edit'), ('Fast frame', '1280×640 WebP', 'quality follows the uplink'), ('Publish', 'one upload in flight', 'f_N.webp, then head.fs = N'),
                                        ('Settle', '0.7 s with no change', 'one sharp 1920×960 frame'), ('Show', 'canvas, smooth scaling', 'zoom · enlarge · save PNG')]),
             ('INTERACTION', VIOLET, [('Send', 'student POSTs', 'chat.php / interact.php'), ('Record', 'append to log under lock', 'bump counter cs / ix in head'),
                                               ('Notice', 'students poll head.json', 'a counter moved'), ('Pull', 'wait 0.7 s + random 0–0.6 s', 'one request collects a burst'), ('Read', 'only the new tail of the file', 'cost independent of history')])]
    y0 = 190; lh = 300; bw = 400; gap = 82; x0 = 90
    for li, (nm, col, steps) in enumerate(lanes):
        y = y0 + li * (lh + 24)
        o.append('<rect x="60" y="%d" width="2440" height="%d" rx="26" fill="#0f1330" stroke="%s" stroke-width="2"/>' % (y, lh, col))
        o.append('<rect x="60" y="%d" width="64" height="%d" rx="26" fill="%s"/><rect x="100" y="%d" width="24" height="%d" fill="%s"/>' % (y, lh, col, y, lh, col))
        o.append('<text transform="translate(104,%d) rotate(-90)" font-size="24" font-weight="900" fill="#0b0d18" letter-spacing="3" text-anchor="middle">%s</text>' % (y + lh / 2, esc(nm)))
        for i, (a, b, c) in enumerate(steps):
            x = 160 + i * (bw + gap)
            o.append('<rect x="%d" y="%d" width="%d" height="190" rx="18" fill="#171b3d" stroke="%s" stroke-width="2"/>' % (x, y + 55, bw, col))
            o.append('<circle cx="%d" cy="%d" r="20" fill="%s"/><text x="%d" y="%d" font-size="22" font-weight="900" fill="#0b0d18" text-anchor="middle">%d</text>' % (x + 36, y + 91, col, x + 36, y + 99, i + 1))
            o.append(t(x + 68, y + 99, a, 28, '#fff', 800) + t(x + 28, y + 149, b, 21, '#fff', 600) + t(x + 28, y + 187, c, 17.5, '#C9CEF5', 500))
            if i < len(steps) - 1:
                o.append('<path d="M %d %d H %d" stroke="#C9CEF5" stroke-width="4" marker-end="url(#arrW)" fill="none"/>' % (x + bw + 8, y + 150, x + bw + gap - 8))
    # bottom takeaway band
    by = y0 + 3 * (lh + 24) + 6
    o.append('<rect x="60" y="%d" width="2440" height="170" rx="26" fill="url(#gBrand)"/>' % by)
    o.append(t(110, by + 62, 'Why this scales', 36, '#0b0d18', 900))
    o.append(t(110, by + 108, 'The instructor writes each object once. Every viewer reads the same tiny pointer and the same immutable files from the web server, with no PHP worker held per viewer.', 21.5, '#1a0f0a', 600))
    o.append(t(110, by + 142, 'Interaction traffic is event-driven and spread out, so a quiet classroom costs the server almost nothing.', 21.5, '#1a0f0a', 600))
    o.append(t(70, 1414, 'LearnCast · Architecture series · Figure 3 of 3', 16, '#8d95d6', 500))
    o.append('</svg>')
    open(os.path.join(OUT, 'learncast-delivery-flow.svg'), 'w').write('\n'.join(o))
