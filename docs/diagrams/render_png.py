#!/usr/bin/env python3
"""Renders every SVG in ../images to PNG with headless Chromium (needs: pip install playwright && playwright install chromium)."""
import glob, os, re, sys
from playwright.sync_api import sync_playwright
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'images')
with sync_playwright() as p:
    b = p.chromium.launch()
    for f in sorted(glob.glob(os.path.join(d, '*.svg'))):
        s = open(f).read(); m = re.search(r'viewBox="0 0 (\d+) (\d+)"', s); w, h = int(m.group(1)), int(m.group(2))
        pg = b.new_page(viewport={'width': w, 'height': h}); pg.goto('file://' + os.path.abspath(f)); pg.screenshot(path=f[:-4] + '.png'); pg.close(); print('rendered', os.path.basename(f))
    b.close()
