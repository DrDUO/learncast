# LearnCast: Descriptive Analysis and Feature Catalogue

## 1. What LearnCast is

LearnCast is a **self-hosted live classroom platform** for teaching at scale. One instructor teaches with voice, a whiteboard and screen sharing; students join from any modern browser with a Meeting ID, hear and see the lesson in near real time, and take part through chat, raised hands, reactions and live polls. Attendance is recorded automatically.

Its defining characteristic is **how it delivers the lesson**: instead of video-conferencing infrastructure (media servers, relay servers, heavy per-viewer bandwidth), LearnCast publishes each piece of the lesson once as a small static file and lets every student's browser read only what is new. The result is a classroom that runs on ordinary PHP and MySQL hosting, tolerates weak internet connections, and is designed to grow from a small class to hundreds of students, with a design target of **1,000 viewers per class**.

### The problem it addresses

| Reality in many teaching environments | Why common tools struggle | LearnCast's answer |
|---|---|---|
| Limited, expensive or unstable bandwidth | Video-first platforms assume strong connections | Voice at about 65 kbps, adaptive picture quality, sound can be switched off |
| One teacher, hundreds of learners | Cost and load grow with every viewer | Write once, read as static files; no PHP worker per viewer |
| Teachers want classroom control | Open meetings are easy to disrupt | Lock the room, send a student out, grant the microphone to one student at a time |
| Institutions want their own data and low running cost | Hosted platforms are subscription-based | Self-hosted, PHP and MySQL, one folder to deploy |
| Teaching is visual (boards, diagrams, small text) | Compressed video blurs writing | Board frames sharpen automatically when the teacher pauses |

### Who it is for

Universities and colleges, secondary schools, training centres and professional-development providers, NGOs and public-sector trainers, and corporate learning teams. It is a particularly good fit where bandwidth is limited or costly and where a single teacher addresses a large cohort.

## 2. Unique features

| # | Feature | What it is | Why it matters |
|---|---|---|---|
| 1 | **Plain-HTTP delivery** | No WebSocket server, no media server, no plug-ins. | Deploys on ordinary hosting; far less to operate and secure. |
| 2 | **Head-pointer delivery model** | The instructor publishes immutable audio and picture files, then moves one ~300-byte pointer. Students read the pointer and fetch only what is new. | Viewers never hold a PHP worker; cost follows the number of files, not the number of viewers; files are CDN-friendly. |
| 3 | **Bounded delay by design** | One upload in flight, the latest frame wins, quality adapts to measured upload time. | Delay does not pile up on a weak uplink. Measured in development at about 0.7 s for voice and 0.9 s for the board. |
| 4 | **Progressive sharpening** | Fast, lighter frames while the teacher writes or scrolls; one full-resolution frame about 0.7 s after the picture settles. | Small text and diagrams become readable without a constant high-bandwidth stream. |
| 5 | **Compact voice with drift control** | IMA-ADPCM at about 65 kbps in self-contained 200 ms packets; jitter-buffer player with adaptive rate and loss concealment. | Clear speech on modest connections, no growing lag across a long lesson. |
| 6 | **Event-driven interaction** | Chat, hands and polls are fetched only when a counter changes, in spread-out, incremental reads. | An idle room costs the server almost nothing; bursts do not stampede the API. |
| 7 | **Instructor-granted student microphone** | One student at a time, time-boxed, server-enforced. | Students can ask and answer aloud without losing control of the room. |
| 8 | **Classroom control** | Lock room, send a student out (with immediate effect), help-button signals. | Keeps classes orderly and gives the teacher live feedback. |
| 9 | **Complete teaching whiteboard** | Pen, highlighter, shapes, text, images, grouped selection, copy and paste, stacking order, page backgrounds (plain, grid, ruled, graph, dots), multiple pages. | Teachers can prepare and annotate naturally; students see the result live. |
| 10 | **One-click PDF of the whole board** | Every page rendered at high quality in the browser and packaged as a PDF. | Instant lecture notes, nothing uploaded anywhere. |
| 11 | **Student viewing comforts** | Pinch-zoom, double-tap zoom, full-screen enlarge, save the board as a picture, connection badge (Good / Weak / Poor / Instructor link). | Phones and small screens are first-class; students know whether the problem is their connection or the teacher's. |
| 12 | **Anonymous help signals** | Students flag *can't hear*, *can't see* or *slow down*; the instructor sees counts and gets one notice per type. | Early warning without interrupting the lesson or exposing students. |
| 13 | **Automatic attendance and exports** | Join and leave times per student; Excel and CSV exports; poll results to Excel. | Records ready for registers and assessments. |
| 14 | **Easy class administration** | Schedule with generated Meeting ID and lecturer code; share by link, QR code or WhatsApp; overview dashboard. | Low overhead for administrators. |
| 15 | **Security by default** | Prepared statements, CSRF protection, unguessable room tokens, bcrypt, rate limits, server-side authority checks. | Safe to expose to the internet with normal hosting hygiene. |
| 16 | **Built-in load-test harness** | `tests/load_1000.js` simulates a full class including joins, chat, polls, help buttons and send-out. | Capacity is something you can verify, not guess. |

## 3. Feature catalogue by role

### Instructor
- **Stage**: whiteboard or screen share; voice on and off for the whole class.
- **Board tools**: pen, highlighter (Shift for straight lines), eraser, line, arrow, rectangle, ellipse, triangle, text, images; select, move, resize, group-select, select all, copy, paste, duplicate, bring to front and send to back; per-page backgrounds; multiple pages.
- **Interaction**: live polls with results; raised-hand queue; give the microphone to one student; reactions and chat.
- **Control**: lock and unlock the room; send a student out; people list showing online, away and left.
- **Feedback**: help-button counts with alerts when many students need attention.
- **Output**: lecture recording; PDF of all board pages.

### Student
- **Join** with a Meeting ID and name (or an invite link or QR code).
- **Hear and see** the lesson; adjust volume; switch sound off to save data.
- **View comfortably**: zoom, enlarge, save the board.
- **Participate**: chat, raise a hand, react, vote in polls, speak when granted.
- **Signal**: can't hear, can't see, slow down.
- **Know the connection**: a simple quality badge with tips.

### Administrator
- Overview dashboard with key figures and charts.
- Schedule, edit, end and delete classes; open the studio directly.
- Per-class attendance with search; Excel and CSV exports; poll-result exports.
- Manage administrator accounts and profile.

## 4. How LearnCast compares in approach

| Aspect | Typical web-conferencing platform | LearnCast |
|---|---|---|
| Transport | Real-time media servers and relays | Static files over HTTP(S) |
| Infrastructure to run | Specialised media infrastructure | PHP, MySQL and a web server |
| Load per added viewer | Media-server capacity | Small static reads, CDN-friendly |
| Typical delay | Sub-second to about one second | About 0.7 s one way |
| Interaction model | Many-to-many audio and video | One teacher, one student speaker, chat, polls |
| Bandwidth sensitivity | Video-heavy | Voice-first, adaptive picture |
| Ownership | Usually hosted, subscription | Self-hosted, you hold the data |

LearnCast is **not** a general meeting tool. Choose a conferencing platform when you need many people on camera, breakout rooms, or free-flowing group conversation.

## 5. Strengths

- **Operational simplicity**: nothing to install for users; one folder and one database to deploy; the database upgrades itself.
- **Efficiency under constraint**: designed around weak uplinks and limited bandwidth.
- **Teaching-first features**: sharp readable boards, polls, attendance and classroom control rather than generic meeting features.
- **Transparent capacity engineering**: measured development results, an explicit design target, and a tool to test it.
- **Security hygiene**: the issues found in the original codebase (injection, missing authorisation, weak identifiers) were fixed and are covered by automated checks.

## 6. Limits to state plainly

- One-way delay is about 0.7 s: excellent for lectures and questions, not for rapid conversation.
- One student speaker at a time; no student video.
- Voice and picture files are readable by anyone holding the room token; removal of a student is enforced for every interactive feature, but not by changing the token.
- The 1,000-viewer figure is a **design target** until you run the included load test on your own server. Plan for a dedicated server, a 1 Gbps unmetered port, tuned PHP workers and, for headroom, a CDN.
- Verified in Chromium; Firefox, Safari and iOS should be checked in your own pilot.

## 7. Maturity and roadmap ideas

| Area | Status |
|---|---|
| Core live engine (voice, board, screen) | Implemented and measured in development |
| Classroom features (hands, polls, mic grant, lock, send-out, help signals) | Implemented, covered by automated and simulated checks |
| 1,000-viewer operation | Designed for and instrumented; to be validated on target hardware |
| Cross-browser and mobile pilot | Recommended next step |

Ideas that fit the architecture without adding load to the live path: chat controls (slow mode, mute, pinned message), PDF or slide import as board pages, timed and scored polls, a countdown timer, optional live captions, and a Telegram or WhatsApp bot that posts join links and reminders.
