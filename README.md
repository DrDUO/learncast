<p align="center">
  <img src="docs/images/learncast-3d-framework.png" alt="LearnCast 3D framework: Experience, Delivery Edge, Application and Data layers" width="100%">
</p>

# LearnCast

**A live classroom that runs on plain HTTP.** Voice, whiteboard, screen sharing, chat, raised hands, live polls and automatic attendance, from any modern browser, with no plug-in, no WebSocket server and no media server to operate.

LearnCast is built for teachers and institutions who need to run live classes on ordinary hosting, over ordinary (and often limited) internet connections, for classes that can grow into the hundreds.

---

## Why LearnCast

| Common problem | How LearnCast answers it |
|---|---|
| Video-conferencing stacks need media servers, TURN relays and heavy bandwidth | Delivery uses static files over HTTP(S). A PHP + MySQL host is enough. |
| Large audiences overload the application server | Students read tiny static files; **no PHP worker is held per viewer**. |
| Weak uplinks make live boards lag more and more | One upload in flight, the latest frame wins, quality adapts. Delay stays bounded. |
| Students on mobile data struggle | Voice is about 65 kbps, the sound can be switched off, the board stays readable. |
| Teachers need classroom control, not just a stream | Lock the room, send a student out, grant the microphone to one student at a time. |

## Highlights

- **Instructor Studio**: whiteboard (pen, highlighter, shapes, text, images, grouped selection, copy and paste, stacking order, page backgrounds), screen share, voice, polls, people list, lecture recording, one-click **PDF of every board page**.
- **Student Room**: hear, see, **pinch-zoom and enlarge the board**, **save the board as a picture**, chat, raise a hand, react, vote, and tell the instructor *can't hear / can't see / slow down* (anonymous counts).
- **Classroom control**: **lock the room**, **send a student out**, instructor-granted student microphone (one speaker at a time), automatic attendance with join and leave times.
- **Admin console**: schedule classes, share by link, QR code or WhatsApp, attendance and poll-result exports (Excel / CSV).
- **Built for scale**: head-pointer delivery model, incremental reads, spread-out pulls, a **1,000-student load-test harness** included.
- **Secure by default**: prepared statements, CSRF tokens, unguessable room tokens, rate limits, bcrypt, server-side enforcement of instructor-only actions.

Full descriptive analysis: **[docs/FEATURES.md](docs/FEATURES.md)**.

## How it works in 60 seconds

1. The instructor's browser captures the microphone, the screen and the board, encodes them compactly and **uploads each piece once**.
2. The server writes each piece as an **immutable file** and then updates one ~300-byte pointer, `head.json`.
3. Every student's browser reads that pointer a few times per second and fetches **only what is new**, straight from the web server.
4. Chat, hands, polls and heartbeats go through a small PHP API **only when something changes**.

<p align="center"><img src="docs/images/learncast-delivery-flow.png" alt="Live delivery flow for voice, board and interaction" width="100%"></p>

## Architecture

| Figure | What it shows |
|---|---|
| [3D framework](docs/images/learncast-3d-framework.png) | The four layers (Experience, Delivery Edge, Application, Data) and the three paths between them. |
| [System architecture](docs/images/learncast-system-architecture.png) | Who talks to whom, over what, and where state lives. |
| [Delivery flow](docs/images/learncast-delivery-flow.png) | One voice packet, one board frame and one chat message from capture to screen. |

Written design, trade-offs and scaling model: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**. Vector sources (SVG) and the generator script are in `docs/images` and `docs/diagrams`.

## Technology

PHP 7.4+ (tested on 8.3) · MySQL 5.7+ / MariaDB 10.3+ · Apache, LiteSpeed or nginx · HTTPS · vanilla JavaScript (AudioWorklet, Canvas, Fetch). No build step, no Node.js or WebSocket server in production.

## Quick start

Requirements, install and upgrade steps, nginx rules and troubleshooting are in **[docs/ENGINEERING_NOTES.md](docs/ENGINEERING_NOTES.md)**. In short:

```text
1. Create a database and import  database/learncast.sql
2. Copy dbcon/config.local.php.example to dbcon/config.local.php and fill in your credentials and site_url
3. Create the first administrator:  php tools/create_admin.php "Ada" "Okafor" you@example.com 'a-strong-password'
4. Open /admin/, schedule a class, then press "Open studio" and "Go live" (HTTPS is required for microphone and screen capture)
```

## Capacity and verification status

- **Measured in development** (Chromium with simulated uplink limits, PHP limited to 10 workers, up to 8 extra synthetic viewers): voice about **0.7 s** one way and board about **0.9 s**, with no lost strokes, against 6 to 14 s and lost data or collapse in the original design.
- **Design target: 1,000 viewers per class.** The architecture is built for it and `tests/load_1000.js` simulates the full class (join, polling, chat, reactions, hands, polls, help buttons, send-out). **Validate it on your own server before relying on it**: plan for a dedicated server, a 1 Gbps unmetered port, and a CDN if you want headroom.
- Honest limits: about 0.7 s one-way delay (fine for teaching and questions, not for rapid conversation); one student speaker at a time; no student video; media files are readable by anyone who holds the room token.

## Repository map

```text
admin/        administrator dashboard and API
classroom/    instructor studio, student room, live engine (api/ and js/)
inc/          shared PHP: boot, security, room helpers, UI
database/     schema and upgrade scripts
tests/        end-to-end checks, codec tests, load-test harness (tests/load_1000.js)
docs/         architecture, features, presentation outline, figures
```

<!-- Add your licence here (for example a LICENSE file) before publishing. -->

&copy; LearnCast
