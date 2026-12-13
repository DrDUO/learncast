> **Engineering notes.** This is the detailed technical README (install, upgrade, security changes, test results, capacity and the change log through the large-class, lock and send-out work). The public overview is in [../README.md](../README.md). Existing figures referenced below live in this repository's `docs/` folder.

# LearnCast v2

Live classroom: whiteboard, screen sharing, voice, chat, raised hands, reactions, live polls, automatic attendance.
PHP + MySQL/MariaDB, no build step, no Node/WebSocket server required.

* [1. What was wrong with the latency](#1-what-was-wrong-with-the-latency)
* [2. The new live engine](#2-the-new-live-engine)
* [3. Install / upgrade](#3-install--upgrade)
* [4. Using LearnCast](#4-using-learncast)
* [5. Security changes](#5-security-changes)
* [6. What I tested, and what I could not](#6-what-i-tested-and-what-i-could-not)
* [7. Capacity, tuning, limits](#7-capacity-tuning-limits)
* [8. Troubleshooting](#8-troubleshooting)
* [9. File map](#9-file-map)

Diagrams: `docs/architecture-before-after.png`, `docs/latency-measured.png`, `docs/student-mic-flow.png` (SVG sources alongside).

---

## 1. What was wrong with the latency

Localhost hides all of these; a shared host exposes them.

| # | Cause in the original | Effect online |
|---|---|---|
| 1 | The board was sent as a **full 1280×720 JPEG inside base64 JSON, 5 times a second, even when nothing changed** (~190 KB per frame). | ~4 Mbps constant uplink. A 2–3 Mbps upload cannot keep up, so requests pile up. |
| 2 | `setInterval` fired uploads **without waiting for the previous one**. Nothing was ever dropped. | The queue only grows: delay grows with it. This is the "4 seconds and rising". |
| 3 | Audio was **raw 16-bit PCM + base64 (~940 kbps)**, sent on the same congested uplink as the frames. | Voice waits behind pictures. |
| 4 | Audio chunks were sent in parallel with **no ordering**, and the viewer scheduled them back-to-back with **no catch-up**. | A burst after a stall permanently adds that much lag. |
| 5 | The sample rate was not transmitted. Instructor 48 kHz, viewer 44.1 kHz (very common) plays 8 % slow. | Latency **grows continuously** during a lesson. |
| 6 | Every viewer held **one PHP worker** open (SSE) and polled `get_frame` 5×/s. Each poll made PHP read, `json_decode`, modify, `json_encode` and write a ~190 KB file, plus a `glob()`. | Shared hosting allows about 10–30 PHP workers. A handful of viewers exhaust them; everything queues. |
| 7 | The room file was written **without locking**. | Torn reads (the original's own PHP log shows `array offset on null`) and lost updates; a stale request could even flip "broadcasting" back on. |
| 8 | Audio capture used `ScriptProcessor` on the **main thread** while `toDataURL` JPEG encoding blocked the same thread. | Audio glitches/dropouts on the instructor machine. |
| 9 | Output buffering/gzip on shared hosts delays SSE flushes. | Seconds of extra audio delay. |

## 2. The new live engine

I changed the approach rather than tuning it (see `docs/architecture-before-after.png`).

**Instructor → server** (`classroom/api/push.php`, `js/lc-tx.js`)
* Frames are sent **only when pixels change** (128×64 thumbnail diff), as WebP (JPEG fallback), **one upload in flight, latest wins**. Quality and resolution adapt to the measured upload time, so delay stays bounded instead of accumulating.
* Audio is captured in an **AudioWorklet** (off the main thread), low-pass filtered, decimated 48k→16k (44.1k→14.7k), IMA-ADPCM coded: **~65 kbps (14× smaller)**. Each packet is self-contained (own predictor/step), carries its sample rate and an audio-clock timestamp, up to 3 in flight, stale packets are dropped rather than queued.
* The server validates session, CSRF token and file signature, takes a lock, writes atomically (temp file + rename).

**Server → viewers** (`js/lc-rx.js`)
* Viewers read **static files** (`head.json` ≈ 300 bytes, `f_N.webp`, `a_N.bin`) straight from the web server. **No PHP worker is used on the read path**, so the number of viewers no longer competes for PHP workers.
* Chat, raised hands, reactions and polls call PHP **only when a counter in `head.json` changes**. An idle room costs zero PHP requests.
* The audio player is a jitter-buffer AudioWorklet with an adaptive playback rate (±3–5 %): it keeps the buffer near 0.28 s, skips ahead if the backlog exceeds 1 s, inserts silence for lost packets, and never drifts.

Room folders under `classroom/live/` are named by an unguessable HMAC token, hold no PHP, are not listable, and are garbage-collected after `room_ttl_hours`.

## 3. Install / upgrade

**Requirements:** PHP ≥ 7.4 (tested on 8.3), mysqli, MySQL 5.7+/MariaDB 10.3+, Apache/LiteSpeed (nginx works; see below), **HTTPS in production** (browsers only allow microphone and screen capture on `https://` or `localhost`).
`classroom/live/` and `dbcon/` must be writable by PHP.

**Existing installation (the database upgrades itself)**
1. Back up your site and database.
2. Upload this folder over the old one (you can delete the old `vendors/`, `dist/`, `assets/` and `classroom/assets/`; nothing uses them now).
3. On the server create `dbcon/config.local.php` from `dbcon/config.local.php.example` with your real database credentials and `site_url`.
4. On first use LearnCast adds one column (`conference_users.left_at`) and two tables (`conference_polls`, `conference_poll_votes`) to your database. Nothing is changed or removed. The database user therefore needs ALTER/CREATE rights; if your host doesn't allow that, run `database/upgrade_v3.sql` once in phpMyAdmin instead.
5. Open `/admin/` and sign in with your existing account. Old SHA-1 passwords still work and are **upgraded to bcrypt automatically on first login**.

**Fresh installation**
1. Create a database, import `database/learncast.sql` (works on MySQL 8 and MariaDB; the old dump used a MySQL-8-only collation that fails on many hosts).
2. Create `dbcon/config.local.php` as above.
3. Create the first admin over SSH: `php tools/create_admin.php "Ada" "Okafor" you@example.com 'a-strong-password'`.

**nginx:** `.htaccess` is ignored. Add: deny `\.(php|phtml)$` under `/classroom/live/`, deny `/classroom/live/**/(lock|locked|ended|poll.json|hands.json|kicks.json|*.jsonl)`, and `Cache-Control: no-store` for `head.json`.

Branding: your new `LearnCast-Logo.png` and `LearnCast-Favicon.png` are used everywhere (`assets/img/`: `logo.png` for light backgrounds, `logo_white.png` with white lettering for the dark sidebar/dark mode, plus favicon `.ico`, 32/192 px and Apple touch icon). To change them later, replace those files and keep the names. The required `<meta description/keywords/author>` tags are generated in `inc/ui.php`; the footer line is in `lc_footer_html()` (`inc/boot.php`) and appears on every page.

## 4. Using LearnCast

* **Admin** (`/admin/`): Overview (KPIs, charts), Classes (search, filter, edit, end, delete, open studio), Schedule (random 8-digit ID + 6-char lecturer code, quick durations), Attendance (per-class list, Excel/CSV export), Administrators, Profile. Share any class by WhatsApp, email, copy or **QR code**.
* **Instructor**: *Start teaching* on the home page with Meeting ID + lecturer code (or *Open studio* from the admin). Press **Go live**. Use *Board* or *Screen* stage, share voice (**Share my voice** turns your voice channel on/off for the whole class and students see an "Instructor's voice is off" badge; the **mic button** is a quick mute that keeps the channel open and sends silence), record the lecture (board + voice, downloadable), run polls, see raised hands and who is online, end the class. **Board tools:** pen, eraser, select, text, line, dotted line, arrow and 15 more shapes: rectangle, circle, oval, semi-circle, triangle, parallelogram, rhombus, trapezoid, kite, pentagon, hexagon, plus icons (star, heart, check mark, cross mark, smiley) in *Tools → More shapes / Icons*. Every shape can be edited after it is drawn: pick **Select**, click it, drag the 8 dots to resize (Shift keeps proportions; lines have two end dots; text scales its font), and use the bar under the toolbar to change fill (or none), outline colour and width, dotted lines, and text colour/size. Double-click text to edit its words. A **Current tool** badge on the board always shows the active tool. On the board toolbar the red **trash** deletes only the selected shape/image (disabled when nothing is selected, or press Del); the **broom** clears the whole page after a confirmation and can be undone with Ctrl+Z. Selection borders and resize handles are instructor-only: students and recordings never show them. Works on tablets/phones (screen sharing only where the browser supports it).
* **Student**: Meeting ID + name (or the invite link `…/?join=ID`). First tap enables sound (browser rule). Chat, raise hand, reactions (shown to everyone with the sender's name; you see "You" on your own), volume, full screen, connection indicator, poll voting.
* **People panel**: every student shows as online, *Away*, or **Left · time**. The attendance Excel/CSV (instructor and admin) gains a **Left** column that stays empty for anyone who was still in the class when it ended. **Poll results (Excel)** can be downloaded from the Polls panel (instructor) or the admin Attendance page / Classes menu: student, question, option selected, date and time of submission, plus a Summary sheet.
* **Student microphone (one speaker at a time, instructor-granted)**: a student raises a hand (everyone in the class sees who has a hand up, by name, in the *Class* panel and as a badge on the stage); the instructor opens *People* and taps **Give mic** (it also appears next to every online student). Choose the turn length first (1 to 30 minutes; the server caps it at 30). The student gets a banner and taps **Start speaking** (browser microphone prompt). Until the student really starts, everyone sees "has the mic (not started yet)" and the instructor sees "waiting to start"; once audio arrives it changes to "is speaking". The instructor and all students hear them. Only one student can hold the mic: giving it to someone else replaces the current speaker. The instructor can **Take back** at any time; the time limit is enforced by the server; the mic also closes when the class stops or ends. The speaker does not hear their own delayed voice. See `docs/student-mic-flow.png`.
  Limits: one-way delay is about 0.7 s, so a question-and-answer round trip has a gap of 1.5 s or more (fine for questions, not for rapid conversation). Use headphones on both sides to avoid echo. If you test as instructor and student in the *same browser profile*, the instructor identity wins; use two different browsers/profiles.

## 5. Security changes

| Problem found in the original | Fix |
|---|---|
| **SQL injection** in admin login (auth bypass) and in schedule/delete | Prepared statements everywhere. Tested with `' OR 1=1 --`. |
| `schedule_meeting` / `delete_meeting` **required no login** | Every admin action needs a session + CSRF token. |
| Admin **logout did not log out** (wrong session key) | Fixed; session destroyed and cookie cleared. |
| Admin passwords **unsalted SHA-1** | bcrypt, transparent upgrade on login. |
| **Anyone could broadcast** into any room (unauthenticated, CORS `*`); path traversal via `room` | Instructor-only, CSRF-checked, token-named rooms, no CORS. |
| *(new)* Student microphone | Server-side rules in `api/mic.php`: only the instructor can grant (target must be a member of this class, checked in the database); only the current speaker, with the matching grant id, before expiry, can upload audio; size/format checked; rate-limited; raised hands show the student's name to the whole class by design. |
| Weak IDs (`str_shuffle` of 8 digits = 40,320 possible IDs; `mt_rand` codes) | `random_int`, 10⁷–10⁸ IDs, 32⁶ codes, uniqueness check. |
| No brute-force protection | Rate limits on admin, lecturer and student sign-in, chat and interactions. |
| Stored XSS (names echoed unescaped), CSV/Excel formula injection | Output escaped; exports neutralise leading `= + - @`. |
| Session fixation | `session_regenerate_id` on login; HttpOnly + SameSite cookies, Secure on HTTPS. |
| **Database passwords inside the zip you sent** (local and online `connect*.php`) and a mailbox password | Not carried over. **Please change those passwords now**, since they have been shared. Keep real values only in `config.local.php`. |

Not changed (your call): the lecturer code is stored in plain text because admins must be able to re-display it; anyone with the Meeting ID of a *live* class can join by typing a name (same as before).

## 6. What I tested, and what I could not

**Environment used:** Ubuntu, Apache 2.4 + PHP-FPM 8.3 (limited to 10 workers to mimic shared hosting), MariaDB 10.11, Chromium (Playwright) with CDP network throttling (instructor 800–3000 kbps up, 60 ms RTT), real microphone-capable pages fed a recorded tone, plus synthetic viewers hitting the server. Both builds were measured on the same rig with the same scenarios (`tests/lat.py`).

| Scenario (median, lower is better) | Original | New |
|---|---|---|
| Board only, 1 viewer | 0.38 s | 0.49 s |
| Screen share + 2 extra viewers, board | 10.5 s (3 of 6 strokes lost) | 0.89 s, none lost |
| … + 4 extra viewers, board | 14.0 s (4 of 6 lost) | 0.93 s, none lost |
| … + 8 extra viewers, board | collapsed (198 requests in 60 s) | 0.91 s, none lost |
| Voice, 2–8 extra viewers | 6–9 s, 11–12 of 12–15 bursts lost, or collapsed | 0.69–0.73 s, none lost |

Automated checks (all passing at hand-over): audio codec/decimator unit tests (SNR 30 dB, 64.6 kbps, anti-alias, malformed input), 23 admin checks (legacy login upgrade, SQLi, unauthenticated access, CSRF, scheduling, QR, exports are valid xlsx/csv, delete, logout, mobile overflow) and 21 classroom checks (join link, wrong code, go-live, stroke visible to student, chat both ways, hands, reactions, presence, poll vote/close, student cannot push, end-class releases students) and 19 student-microphone checks (no audio before a grant; students cannot grant; a second student cannot speak; instructor and another student actually hear the speaker; the speaker does not hear themself; take-back closes the mic; a 10-second grant expires on the server; unknown/malformed targets rejected). The board editing (38 checks: every shape drawn, selected, resized, recoloured, outline/fill/dotted/text edits, tool badge, undo/redo) and the roster/poll features (29 checks: mic pending vs speaking, left tracking by page close and by lost connection, return, stayed-until-end, attendance Left column, poll Excel contents for instructor and admin) are in `tests/e2e_shapes.py` and `tests/e2e_roster.py`. Undo was also fixed (the first click used to do nothing). Later fixes are covered by 7 + 14 more checks (`tests/e2e_round5*.py`, `e2e_hands.py`, `e2e_board.py`): selection border hidden from students, delete-selected vs clear-page, one-click "Give mic", and a regression test proving a second speaking turn never replays the first (audio/frame URLs now carry the broadcast/turn id, because their sequence numbers restart). Voice on/off, emoji name tags and the first-event fix are covered by `tests/e2e_voice.py` (3 off/on cycles after a simulated 30-minute lecture) and `tests/e2e_react.py`. After adding the microphone the latency measurements were repeated: board 0.49 s and voice 0.65 s with no loss (unchanged). Screens were reviewed at 1440, 820 and 390 px, light and dark.

**Not tested — please do these before relying on it:**
* **Your real shared host** (its PHP-worker limit, `.htaccess` support, HTTPS, CDN). Absolute numbers will differ; the *shape* (bounded delay, no worker starvation) should hold.
* **Firefox and Safari/iOS** (only Chromium was available). Everything used is standard (AudioWorklet, fetch, createImageBitmap, canvas.toBlob with JPEG fallback), but verify on an iPhone and a Firefox desktop.
* Student microphone on Firefox/Safari/iOS, on real phones, and echo behaviour with real speakers (the test used a recorded tone as the microphone);
* Real microphones/echo, real classes above ~10 simultaneous viewers, tablets with a stylus, PHP 7.4.
* My rig had a single CPU core shared by everything, which makes the instructor-side numbers pessimistic.

## 7. Capacity, tuning, limits

* Each student makes roughly 10–13 light static requests/s (head poll 5/s + new frame/audio files). Voice alone is ≈ 8 KB/s (measured codec rate); picture traffic depends on how much the board/screen changes. A student can switch sound off to save data. (Per-viewer request rates are from the client logic; I did not measure a real host's limits.)
* **Rough estimate, not measured on your host:** typical shared hosting should handle a class of about **50–100 students**. Beyond that put the site behind **Cloudflare (free)**: frame/audio files are immutable and cacheable, so the origin sees one fetch per file regardless of audience; do not cache `head.json`.
* For lectures of several hundred, the next step is a managed real-time service or a small VPS with a WebSocket relay or an SFU (LiveKit etc.). That is a bigger project; this engine's client modules are isolated (`lc-tx.js`, `lc-rx.js`) so the transport can be swapped later.
* Knobs: `packetMs` (200) and `pollMs` (200) trade delay for request count; `LADDER` in `lc-tx.js` sets quality steps; `room_ttl_hours`, `login_max_tries` in `config.php`.

## 8. Troubleshooting

| Symptom | Check |
|---|---|
| "Go live" says microphone blocked / no screen share | Site must be on `https://`; allow mic in the browser. |
| Students see "Waiting for the instructor" while live | `classroom/live/` not writable, or the server is blocking `head.json` (check `.htaccess`/caching). |
| Delay grows or stalls | Instructor panel → Stream health: *Frame time* above ~700 ms means a weak uplink; quality steps down automatically. |
| No sound | The student must tap once (browser policy); check the speaker icon and device volume. |
| After an update, old behaviour persists | Browsers cache scripts: hard-refresh (Ctrl+F5) on the studio and student pages once; script URLs carry a version (`?v=`) that this release bumped. |
| Blank white page | See PHP error log; confirm `config.local.php` credentials. |

## 9. File map

`index.php` landing · `command.php` join/start API · `admin/` dashboard pages + `exe.php` API · `classroom/podium.php` instructor studio · `classroom/lecture.php` student room · `classroom/api/` push, mic, chat, interact, presence · `classroom/js/` engine (`lc-tx`, `lc-rx`, `lc-room`, `lc-audio-core`, worklets, `recorder.js` whiteboard) · `classroom/live/` runtime (writable) · `inc/` shared PHP · `assets/lc/` design system (CSS, JS, icons, fonts, Chart.js, QR) · `database/` schema · `tools/` CLI · `tests/` unit/e2e/latency harness · `docs/` diagrams.

Removed as unused/unsafe: legacy `index_.html`, `viewer_.html`, `save_recording.php`, `stream.php`, `chat_exe.php`, `chat_loader.php`, `classroom/states`, `classroom/data`, `classroom/chat_data`, `vendors/`, `dist/`, the old Bootstrap/jQuery-plugin assets.

&copy; LearnCast &middot; Powered by DUO.

---

## 10. Large classes (up to ~1,000 students): what changed and how to test

**Changes**
* **Student join limit.** Before, a student could join only 24 times per IP per 10 minutes, so on campus Wi-Fi (many students behind one public IP) everyone after the 24th was locked out. Now: `student_join_per_ip` (default 3000 / 10 min) plus a separate guard on *wrong Meeting IDs* (`student_join_fail_per_ip`, default 200). Lecturer/admin sign-in limits are unchanged. Behind Cloudflare or another proxy set `ip_header` (e.g. `HTTP_CF_CONNECTING_IP`), otherwise every student looks like the proxy's IP. Set it only if the origin accepts traffic from that proxy alone.
* **Chat / reactions / hands / polls read only what is new.** `chat.php` and `interact.php` used to read and parse the whole history file on every call; they now read the file backwards and stop at the first line the browser already has (`lc_jsonl_since()` in `inc/boot.php`). A joining student no longer re-reads the whole interaction history either: the current raised hands are kept in `hands.json` (maintained in `api_ix_append`, denied to the web in `live/.htaccess`).
* **Students no longer call PHP in unison.** `js/lc-room.js`: a student's chat/interaction pull waits at least 0.7 s since their previous one plus 0-0.6 s of random jitter, and a burst of messages becomes one call. The instructor is never delayed. Cost: chat reaches students about 0.4-0.5 s later on average, up to about 1.3 s.
* Upgrade between classes, not in the middle of one (a room that already has raised hands has no `hands.json` until the next hand event).

**Load test:** `tests/load_1000.js` (Node 18+, no packages) simulates the instructor (audio + frames + a poll) and N students that join, poll, fetch audio/frames, send heartbeats, chat, react, raise hands and vote, then prints per-endpoint latency percentiles and a PASS/FAIL verdict. Run it from a *different* machine:

    ulimit -n 65535
    node tests/load_1000.js --base https://your-domain.com/learncast --meeting 12345678 --code ABC123 \
         --students 1000 --ramp 120 --duration 600 --out result.json

Use a TEST class created in `/admin/` (it creates students named "Load 0001"...). Try `--mode screen --frame-kb 80 --frame-fps 2` to stress screen sharing, and `--lazy 0` to simulate the old browser behaviour for comparison. If the report says the load generator is SATURATED, split students over several machines with `--offset`. `tests/mock_server.js` is a tiny fake server for checking the script itself (`node tests/mock_server.js 8099 3000`).

---

## 11. Sharper board and screen share (student view)

Cause of the blur: students received a 1280x640 picture (the 1000x500 board stretched into it, a 1080p screen shrunk to fit), compressed hard, and when the instructor's uplink was slow the sender dropped to as low as half size/half quality and the last blurry frame stayed on screen.

Now (`js/lc-tx.js`, `js/lc-rx.js`, `js/recorder.js`):
* The stream canvas is 1920x960 and screen capture is requested at 1920x1080.
* **While the picture changes** (writing, scrolling, video) students get fast 1280x640 frames whose quality adapts to the uplink, as before.
* **About 0.7 s after it stops changing** the instructor's browser sends ONE sharp 1920x960 frame (WebP quality 0.9, re-compressed if over 520 KB). That frame is what late joiners see too. It costs bandwidth only on pauses. To tune: `SHARP.q` (0.8-0.95) and `SETTLE_MS` at the top of `lc-tx.js`; lower `SHARP.q` if your server port is tight.
* Change detection is more sensitive (256x128 sample), so small edits such as a few typed letters are noticed.
* The viewer canvas keeps a fixed size and scales with high-quality smoothing (no resize flicker).
* Recordings use the same 1920x960 canvas, so their bitrate was raised from 1.8 to 3 Mbps.
* The whiteboard itself is still a 1000x500 canvas: it cannot show more detail than is drawn on it, but it is no longer blurred by the stream.
* Load testing the sharper frames: `node tests/load_1000.js ... --frame-kb 120 --frame-fps 0.5`.

---

## 12. Whiteboard selection fix (pen strokes) and group select

* **Bug:** the pen hit-test measured the distance to the *infinite line* through each segment of a stroke, so the newest stroke "hit" a huge area around itself and won almost every click (clicking any of six handwritten letters always selected the last stroke written). Now the true distance to the ink is used, the CLOSEST stroke wins (ties: the topmost), and drawings are checked before images (they are painted on top, so annotations on a picture can be picked).
* **Group select:** with the Select tool, drag a rectangle on empty space to select everything fully inside it (strokes, text, shapes, images), e.g. a handwritten word. Drag any member (or inside the dashed box) to move the whole group; Delete key or the delete button removes the group; a click on empty space deselects. Moves and deletes are one undo step.
* Selection boxes and the rectangle are not shown to students.

---

## 13. Student zoom/save/help buttons, whiteboard tools, connection badge, send-out

All of these run in the browser or ride on requests that already exist; none adds a polling loop.

**Students**
* **Zoom and enlarge** (`js/lc-zoom.js`): pinch with two fingers, double-tap (or double-click) to zoom in/out, drag to move around, Ctrl+wheel, or the + / - / Fit buttons on the board. A single tap on a phone (or the enlarge button) opens the board full screen; Back, Esc or the button closes it. Because the board listens for touch gestures, dragging a finger on the board no longer scrolls the page (scroll from the chat area).
* **Save board:** the button on the board saves the picture as a PNG from the canvas already on screen. If you press it while the instructor is mid-stroke you get the fast frame; the sharp one arrives about 0.7 s after the pause.
* **Connection badge** (`LCViewer.quality()` in `js/lc-rx.js`): judged from the last 30 `head.json` polls (typical time, slow spikes, missed polls): Good / Weak / Poor / Offline, shown on phones too. "Instructor link" means the instructor's side stopped sending, not the student's connection. After 10 s of Weak/Poor the student gets one tip (at most every 5 minutes).
* **Help buttons** (Can't hear / Can't see / Slow down): pressing one sets a flag that rides on the normal 12-second heartbeat; the click also sends one immediate heartbeat (one request per click, 2.5 s cooldown). The flag fades after 2 minutes. The instructor sees anonymous counts only.

**Instructor**
* **Highlighter** (H): see-through marker with its own colour; it is a pen stroke with alpha, so select/move/delete/group all work on it. **Shift** while drawing with the pen or highlighter gives a straight line (snaps to 0/15/30/45... degrees).
* **Backgrounds** per page: Plain, Grid, Ruled, Graph paper, Dots (selector next to "Page").
* **Select all** (Ctrl+A), **copy / paste** (Ctrl+C / Ctrl+V), **duplicate** (Ctrl+D), **bring to front / send to back** (Ctrl+] / Ctrl+[ or the toolbar). Images always stay under drawings; front/back orders things within each of the two layers.
* **Download all pages (PDF)** (Studio panel): every page is rendered at 2x in this browser and packed into a PDF by `js/lc-pdf.js` (no library, nothing uploaded).
* **Help counts:** chips in the header ("Can't hear 12"), turning red at 3 students or 5% of the class, plus one notice per type every 90 s. The counts come back with the people list request that already runs every 6 s.
* **Send out** (button on each student in the People list, with confirmation): `api/kick.php` records the student in `kicks.json` and in `head.json` (`kk`). Their browser, which already polls `head.json`, sees its own id and logs itself out within about a fifth of a second; no extra requests from anyone. From then on that session cannot chat, vote, raise a hand, speak or send heartbeats, and the class page cannot be reopened. They can join again with the Meeting ID (the new session is newer than the kick). Limits by design: the audio/frame files are static and open to anyone holding the room token, so a technically skilled student could still listen with modified code; to lock someone out completely you would have to change the room token for everyone. `kk` entries are dropped from `head.json` after 10 minutes (`kicks.json` keeps the record).

**Load test additions:** `--help-pct 30 --help-at 40` (students pressing "can't hear") and `--kick 25 --kick-at 120` (instructor sends students out; the report shows how long they took to notice).

---

## 14. Lock / unlock the room

* **Instructor:** the **Lock** button in the left rail (padlock). Click to lock; it turns amber and reads **Locked**. Click again to unlock. The state survives a page reload.
* **While locked:** nobody new can join. Anyone who tries (including a student who left earlier or was sent out) sees: "This class is locked by the instructor, so no one new can join right now." Students who were already inside before the lock keep working and can reload the page or reconnect after a network drop (their session is older than the lock). Locking and then sending a student out therefore keeps that student out until you unlock.
* **How:** `api/lock.php` writes/removes one tiny file `locked` (holding the lock time in ms) in the room folder. `command.php` checks it once per join (one `is_file()`), `lc_require_viewer()` checks it when a class page is opened. Nothing is added to the work of students who are already inside. No database change.
* `kicks.json` and `locked` are denied to the web in `classroom/live/.htaccess` (nginx: add them to the deny rule next to `hands.json`).
