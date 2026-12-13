# LearnCast Architecture

> Live classroom delivery over plain HTTP: no WebSocket server, no media server, no plug-ins.
> This document explains the design, why it was chosen, how it scales, and where its limits are.

**Contents**
1. [Goals and constraints](#1-goals-and-constraints)
2. [The framework in one picture](#2-the-framework-in-one-picture)
3. [Components](#3-components)
4. [The head-pointer delivery model](#4-the-head-pointer-delivery-model)
5. [Voice pipeline](#5-voice-pipeline)
6. [Board and screen pipeline](#6-board-and-screen-pipeline)
7. [Interaction pipeline](#7-interaction-pipeline-chat-hands-polls)
8. [Room state and storage](#8-room-state-and-storage)
9. [Access control and classroom control](#9-access-control-and-classroom-control)
10. [Security model](#10-security-model)
11. [Scaling model and the 1,000-viewer target](#11-scaling-model-and-the-1000-viewer-target)
12. [Deployment topologies](#12-deployment-topologies)
13. [Design trade-offs](#13-design-trade-offs)
14. [Verification status](#14-verification-status)
15. [Glossary](#15-glossary)

---

## 1. Goals and constraints

| Goal | Consequence for the design |
|---|---|
| Runs on ordinary hosting (PHP + MySQL) | No long-lived server processes, no WebSocket or WebRTC infrastructure. |
| Works on weak and metered networks | Compact voice codec, adaptive picture quality, optional sound-off. |
| Delay must stay bounded | One upload in flight, latest frame wins, jitter-buffer player. |
| One teacher, many students | Writes happen once; reads are static files; interaction work is event-driven. |
| Teacher stays in control | Lock room, send-out, instructor-granted microphone, server-side checks. |
| Nothing to install | Everything runs in the browser (AudioWorklet, Canvas, Fetch). |

## 2. The framework in one picture

![3D framework](images/learncast-3d-framework.png)

Four layers, three paths:

| Layer | Role |
|---|---|
| **1. Experience** | Browser apps for the instructor, the students and the administrator. |
| **2. Delivery Edge** | Static, immutable files read directly by the web server: the pointer, audio packets, picture frames. No PHP. |
| **3. Application** | A small PHP API that validates, serialises and publishes. |
| **4. Data** | A file-based live room store (locks, atomic writes) and a SQL database for classes, students and attendance. |

| Path | Direction | Carried by |
|---|---|---|
| **Write / control** | Browser to Application | HTTPS POST: audio and frames (instructor), chat, votes, hands, heartbeats, send-out, lock |
| **Publish** | Application to Delivery Edge | Write the object, then move the pointer |
| **Read / delivery** | Delivery Edge to browsers | HTTP GET of `head.json` and only the new files |
| **Persist** | Application to Data | File lock + atomic write; SQL for durable records |

## 3. Components

![System architecture](images/learncast-system-architecture.png)

### Instructor browser (`classroom/podium.php`, `classroom/js/`)
| Module | Responsibility |
|---|---|
| `lc-audio-core.js`, AudioWorklet | Capture voice off the main thread, low-pass and decimate, IMA-ADPCM encode; jitter-buffer playback on the viewer side. |
| `lc-tx.js` | Frame change detection, fast and sharp frames, adaptive quality ladder, single-flight uploads. |
| `recorder.js` | Whiteboard engine: tools, selection, groups, copy and paste, stacking, backgrounds, pages, recording, PDF export. |
| `lc-pdf.js` | Minimal PDF writer (one JPEG per page), runs in the browser. |
| `podium-ui.js` | Studio UI: people list, polls, help counts, lock, send-out. |

### Student browser (`classroom/lecture.php`, `classroom/js/`)
| Module | Responsibility |
|---|---|
| `lc-rx.js` | Polls `head.json`, fetches new objects, draws frames, plays audio, measures connection quality. |
| `lc-room.js` | Chat, hands, polls, heartbeat; spreads pulls out (gap plus random jitter). |
| `lc-zoom.js` | Pinch, double-tap, drag and wheel zoom for the board (browser only). |
| `lecture-ui.js` | Student UI: enlarge, save board, help buttons, connection badge, removal notice. |

### Server (`classroom/api/`, `command.php`, `inc/`)
| Endpoint | Responsibility |
|---|---|
| `command.php` | Student join, lecturer sign-in, class state checks, room lock check. |
| `api/push.php` | Instructor ingest of audio packets and frames; validates session, CSRF token, size and file signature. |
| `api/chat.php`, `api/interact.php` | Chat, raised hands, reactions, polls (append-only logs, incremental reads). |
| `api/mic.php` | Instructor-granted student microphone: one speaker, time-boxed, grant-id checked. |
| `api/presence.php` | Heartbeats, attendance, help flags and their counts. |
| `api/kick.php`, `api/lock.php` | Send a student out; lock and unlock the room. |
| `admin/` | Administrator dashboard: classes, schedule, attendance, exports. |

## 4. The head-pointer delivery model

The central idea: **publish immutable objects, then move one small pointer.**

```text
head.json  (about 300 bytes, never cached)
  { live, mode, fs/fx (latest frame), as/ae/ap (latest audio packet), cs (chat counter),
    ix (interaction counter), sp (current student speaker), kk (recently sent out), ... }

a_N.bin    one 200 ms voice packet        (written once, never changed)
f_N.webp   one board / screen frame       (written once, never changed)
```

```mermaid
sequenceDiagram
    participant I as Instructor browser
    participant P as PHP API
    participant F as Room folder
    participant S as Student browsers
    I->>P: POST audio packet N with session and CSRF token
    P->>F: write a_N.bin atomically
    P->>F: update head.json so that as = N
    loop every 200 ms
        S->>F: GET head.json
    end
    S->>F: GET a_N.bin
    Note over S: jitter buffer, then playback
```

Why it works:

- **Reads cost nothing in PHP.** The web server serves the pointer and the objects directly, so thousands of viewers do not compete for PHP workers.
- **Objects never change**, so they are safe to cache at a CDN. Only the pointer must stay fresh.
- **Writers never block readers.** Objects are written to a temporary file and renamed; the pointer is updated under a lock.
- **Late joiners are trivial.** They read the pointer and fetch the latest frame; there is no session state to replay.

## 5. Voice pipeline

![Delivery flow](images/learncast-delivery-flow.png)

1. **Capture**: microphone in an AudioWorklet (off the main thread), low-pass filter, decimation from 48 kHz (or 44.1 kHz) to about 16 kHz.
2. **Encode**: IMA-ADPCM, about **65 kbps**, in packets of **200 ms (about 1.6 KB)**. Each packet is self-contained (own predictor and step) and carries its sample rate and an audio-clock stamp, so loss or reordering never corrupts later audio.
3. **Publish**: `push.php` validates and writes `a_N.bin`, then sets `head.as = N`.
4. **Play**: the viewer fetches only new packets and feeds a jitter-buffer AudioWorklet that targets about **0.28 s**, adapts its playback rate by a few percent to avoid drift, inserts silence for lost packets and skips ahead if the backlog exceeds about 1 s.

Student speaking is the same path, gated by `mic.php`: the instructor grants one student at a time, with a grant id and an expiry; only that student can upload audio.

## 6. Board and screen pipeline

1. The whiteboard is a canvas; screen share is requested at up to 1920×1080. Both are composed into a **1920×960** stream canvas.
2. **Change detection**: a 256×128 sample is compared with the previous one, so even a few typed letters are noticed. No change, no upload.
3. **Fast frames** (1280×640 WebP, JPEG fallback) while the picture is moving. **One upload is in flight; the newest frame replaces any waiting one.** Quality steps down when uploads take too long and recovers when they are fast.
4. **Sharp frame**: about 0.7 s after the picture stops changing, one **1920×960** frame at high quality (re-compressed if it would exceed about 520 KB; the server accepts up to 600 KB). Late joiners see this frame.
5. **Viewer**: draws into a fixed-size canvas with high-quality scaling; students can zoom, enlarge and save the board locally.

Result: motion stays quick and cheap, and stationary content (text, diagrams) becomes crisp without a constant high-bandwidth stream.

## 7. Interaction pipeline (chat, hands, polls)

- Every chat message or interaction is **appended to a log under a lock**, and a counter in `head.json` (`cs` for chat, `ix` for interactions) is incremented.
- Students already poll `head.json`, so they notice a counter change at no extra cost, then **pull** the new events. Pulls are **spread out**: at least 0.7 s apart plus 0 to 0.6 s of random delay, and a burst of messages becomes one request.
- The server **reads only the new tail** of the log (backwards, in small blocks) instead of parsing the whole history; the current raised hands are kept in a small state file.
- An idle room therefore causes **no PHP requests** apart from the 12-second heartbeat.
- The student *help buttons* (can't hear, can't see, slow down) ride on that heartbeat; the instructor receives anonymous counts with the people list.

## 8. Room state and storage

Each class has a folder named by an unguessable HMAC token under `classroom/live/`. It contains no PHP, is not listable, and is garbage-collected after the configured time-to-live.

| File | Purpose |
|---|---|
| `head.json` | The pointer and live counters. |
| `lock` | Lock file for serialised, atomic updates. |
| `a_N.bin`, `f_N.*` | Voice packets and frames (a short rolling window is kept). |
| `chat.jsonl`, `ix.jsonl` | Append-only logs of chat and interactions. |
| `hands.json`, `poll.json` | Current raised hands; the active poll. |
| `p/<student>` | One presence record per student (heartbeat, help flag). |
| `kicks.json` | Students sent out, with the time. |
| `locked` | Present while the room is locked, holding the lock time. |
| `ended` | Present once the class has ended. |

Durable records (classes, students, attendance with join and leave times, poll votes, administrators) live in MariaDB or MySQL and are accessed with prepared statements only.

## 9. Access control and classroom control

```mermaid
flowchart TD
    A[Student enters Meeting ID and name] --> B{Class valid and live}
    B -- no --> X[Refused with a message]
    B -- yes --> C{Room locked}
    C -- yes --> X
    C -- no --> D[Session created with a join time]
    D --> E[Room page and live files]
    E --> F{Sent out after the join time}
    F -- yes --> G[Logged out and API calls refused]
    F -- no --> H[Normal participation]
```

- **Lock room**: new joins are refused. Students already inside may reload or reconnect, because their session is older than the lock.
- **Send out**: the student's browser sees its own id in `head.json` and logs itself out within a fraction of a second; the server also refuses that session's API calls and page loads. Joining again creates a newer session, so it is allowed unless the room is locked.
- **Student microphone**: only the instructor can grant, only the granted student can upload, one at a time, with expiry.
- **Limit by design**: voice and frame files are static, so anyone who holds the room token can fetch them. Removing a student is enforced for every interactive feature; fully excluding a determined user means changing the room token.

## 10. Security model

| Area | Control |
|---|---|
| Authentication | Sessions (HttpOnly, SameSite, Secure on HTTPS), `session_regenerate_id` on sign-in, bcrypt for administrators. |
| Request integrity | CSRF token on every state-changing request. |
| Injection | Prepared statements everywhere; output escaped; spreadsheet exports neutralise formula characters. |
| Room isolation | HMAC-named room folders, no PHP execution in the live folder, no directory listing, sensitive state files denied to the web. |
| Abuse limits | Rate limits on sign-in, chat and interactions; generous but bounded student join limits; wrong-Meeting-ID guard. |
| Upload safety | Instructor-only ingest; size limits and file-signature checks. |
| Authority | Grant mic, lock, send-out and poll control verified on the server. |

## 11. Scaling model and the 1,000-viewer target

**Per student** (approximate): 5 head polls per second, up to 5 audio packet fetches per second while sound is on, frame fetches when the picture changes, one heartbeat per 12 s, and spread-out pulls when counters move.

| Quantity at 1,000 students | Estimate | Notes |
|---|---|---|
| Static requests | roughly 10,000 per second | dominated by `head.json` and audio packets |
| Voice payload | about 8 KB/s per student, about 64 Mbps in total | plus HTTP overhead; the student can mute sound |
| Picture traffic | depends on how much changes | fast frames while moving; one sharp frame per pause; the largest cost during screen share |
| PHP requests | small and event-driven | heartbeats, chat, votes; spread out by jitter |

These are **engineering estimates, not measurements**. The `tests/load_1000.js` harness simulates the full class (instructor audio and frames, joins, polling, chat, reactions, hands, polls, help buttons, send-out) and reports latency percentiles and a pass or fail verdict; run it against your own server.

**Levers**: `pollMs` and `packetMs` (fewer requests for slightly more delay), the frame quality ladder and sharp-frame settings, PHP-FPM worker count, a RAM disk for the live folder, and a CDN for immutable files.

## 12. Deployment topologies

| Topology | Suggested for | Notes |
|---|---|---|
| **A. Shared hosting** | Up to roughly 50 to 100 students (estimate) | Limited by PHP workers, connections and file churn. |
| **B. Dedicated server** | Hundreds, design target 1,000 | nginx or Apache with PHP-FPM, 1 Gbps unmetered port, live folder on tmpfs, tuned workers. |
| **C. Dedicated server + CDN** | Headroom for large or spiky classes | Cache immutable `a_N` and `f_N` files; never cache `head.json`. |
| **D. Swap the transport** | Beyond this model, or when two-way live video is required | `lc-tx.js` and `lc-rx.js` are isolated so a managed real-time service (for example LiveKit) can replace the delivery layer while the classroom features stay. |

## 13. Design trade-offs

| Choice | Benefit | Cost |
|---|---|---|
| HTTP polling of static files | Runs anywhere, trivially cacheable, no PHP per viewer | About 0.7 s one-way delay; many small requests |
| Single instructor stream, one student speaker | Simple, bounded load | No group conversation, no student video |
| Files instead of a message broker | No extra service to run | Needs a fast local disk (RAM disk recommended at scale) |
| Immutable objects, open to token holders | Cacheable, fast | Static files cannot be access-checked per request |
| Sharp frame on pause | Crisp text at low average bandwidth | A burst of extra download at every pause |

## 14. Verification status

- **Measured in development**: Chromium with simulated uplink limits, PHP restricted to 10 workers, up to 8 extra synthetic viewers. Voice about 0.7 s and board about 0.9 s one way with no lost strokes, versus 6 to 14 s with losses or collapse in the original design.
- **Automated suites**: audio codec tests; admin, classroom, hands, reactions, polls, student-microphone and reopen end-to-end checks; latency rig; load-test harness.
- **To validate on your own environment**: a 1,000-student run on your server, your real hosting limits, Firefox and Safari/iOS, real classroom audio and echo, and a mixed-device pilot class.

Suggested place to record your results:

| Date | Server | Students | Mode | p95 head poll | p95 chat delivery | Errors | Verdict |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## 15. Glossary

| Term | Meaning |
|---|---|
| **Head pointer** | `head.json`, the tiny file that says what is newest. |
| **Immutable object** | A file written once and never modified (`a_N.bin`, `f_N.webp`). |
| **Fast frame / sharp frame** | Quick lower-resolution frame while moving; one full-resolution frame after a pause. |
| **ADPCM** | Adaptive differential PCM, a compact voice codec (here about 65 kbps). |
| **Jitter buffer** | A small playback buffer that smooths uneven packet arrival. |
| **Room token** | The unguessable HMAC name of a class's live folder. |
