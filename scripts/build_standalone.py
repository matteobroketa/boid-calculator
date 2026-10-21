#!/usr/bin/env python3
"""Build a single-file offline version of the GitHub Pages application."""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DIST = ROOT / "dist"


def main() -> int:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    css = (SITE / "assets" / "styles.css").read_text(encoding="utf-8")
    model = (SITE / "assets" / "model.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    config = (SITE / "assets" / "config.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    app = (SITE / "assets" / "app.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    html = re.sub(r'\s*<link rel="icon"[^>]+>\s*', "\n", html)
    html = html.replace('<link rel="stylesheet" href="assets/styles.css">', f"<style>\n{css}\n</style>")
    html = html.replace('<script src="assets/model.js"></script>', f"<script>\n{model}\n</script>")
    html = html.replace('<script src="assets/config.js"></script>', f"<script>\n{config}\n</script>")
    html = html.replace('<script src="assets/app.js"></script>', f"<script>\n{app}\n</script>")
    DIST.mkdir(exist_ok=True)
    output = DIST / "boid-calculator.html"
    output.write_text(html, encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
