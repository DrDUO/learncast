# Diagram sources

The three architecture figures in `../images` are generated from code so they can be updated when the system changes.

```bash
python3 generate_diagrams.py     # writes the SVG files into ../images
pip install playwright && playwright install chromium
python3 render_png.py            # renders every SVG to PNG (for slides and the README)
```

- `iso.py` isometric drawing helpers (3D boxes, text on faces)
- `generate_diagrams.py` Figure 1: 3D framework
- `fig2d.py` Figures 2 and 3: system architecture and delivery flow
- `logo_white_small.png` logo embedded in the figures

SVG files are self-contained (logo embedded) and scale without loss for posters and slides.
