# Presentation Outline (international audience)

A 12-slide structure using the three figures in `docs/images`. Suggested length: 15 to 20 minutes.

| # | Slide | Message | Visual |
|---|---|---|---|
| 1 | **LearnCast** | A live classroom that runs on plain HTTP | Logo, tagline |
| 2 | **The challenge** | Big classes, weak bandwidth, limited budgets | Three short problem statements |
| 3 | **The idea** | Publish once, read by many: a tiny pointer plus immutable files | Delivery flow (voice lane) |
| 4 | **Framework** | Four layers, three paths | `learncast-3d-framework.png` |
| 5 | **Architecture** | Who talks to whom and where state lives | `learncast-system-architecture.png` |
| 6 | **Teaching experience** | Whiteboard, screen, voice, sharp text on pause | Screenshot of studio plus board lane of the flow figure |
| 7 | **Student experience** | Zoom, enlarge, save, help signals, connection badge | Screenshot of the student room on a phone |
| 8 | **Classroom control** | Lock, send out, one student speaks at a time | Short list with icons |
| 9 | **Scale** | Zero PHP on the read path; interaction is event-driven; 1,000-viewer design target | Key figures panel; load-test report |
| 10 | **Evidence** | Measured: voice about 0.7 s, board about 0.9 s; original design 6 to 14 s or collapse | Table from ARCHITECTURE.md section 14 |
| 11 | **Security and ownership** | Self-hosted, CSRF, prepared statements, room tokens, rate limits | Short table |
| 12 | **Roadmap and invitation** | Pilot with your institution; next features | Roadmap list, contact |

**Speaker notes**
- Be explicit that 1,000 viewers is the *design target* and show the load-test result from your own server once you have it.
- Lead with the idea (slide 3), then show the figures: the audience understands the pictures once they know the principle.
- Demo suggestion: join as a student on a phone, pinch-zoom the board, press *can't hear* and show the instructor's counter, then lock the room and try to join from a second device.
