#!/usr/bin/env python3
"""
Build the self-contained GitHub Pages site in docs/.

Synchronizes:
- maps/svg/ -> docs/maps/svg/
- maps/sbgn/ -> docs/maps/sbgn/
- catalog/ -> docs/catalog/
- spatial/data/ -> docs/spatial/data/
- CITATION.cff -> docs/CITATION.cff
"""

from __future__ import annotations

import html
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


OSDR_PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{osd_id} — NASA OSDR Pathway Summary — Plant Pathway Atlas</title>
<meta name="description" content="{title}">
<meta name="color-scheme" content="light dark">
<script>
  (function() {{
    var saved = localStorage.getItem('cose-theme');
    var pref = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', saved || pref);
  }})();
</script>
<link rel="stylesheet" href="https://dr-richard-barker.github.io/Plant_response_to_radiation/cose/cose-map.css">
<link rel="stylesheet" href="../assets/ppa-core.css">
</head>
<body data-site-id="plant-pathway-atlas">
<div class="wrap">
  <div class="cose-topbar">
    <a href="../index.html" class="cose-brand">
      <img src="https://dr-richard-barker.github.io/Plant_response_to_radiation/cose/cose-logo.png" alt="CoSE logo" width="28" height="28">
      <span>Plant Pathway Atlas</span>
    </a>
    <button id="cose-theme-toggle" class="cose-theme-btn" type="button" aria-label="Toggle theme">
      <span class="theme-icon"></span>
      <span class="theme-label">Theme</span>
    </button>
  </div>

  <nav class="cose-tab-bar" aria-label="Atlas Navigation">
    <a href="../index.html" class="btn">Atlas Maps</a>
    <a href="../explore.html" class="btn">Explore Your Data</a>
    <a href="../osdr.html" class="btn active">NASA OSDR Studies</a>
    <a href="../spatial.html" class="btn">ggPlant Spatial Anatomy</a>
    <span class="tab-label">Study:</span>
    <a href="../osdr.html" class="btn">← All OSDR Studies</a>
  </nav>

  <header class="hero">
    <div id="osdr-badges" style="display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px;">
      <span class="ppa-badge">{osd_id}</span>
    </div>
    <h1 id="osdr-title">{title}</h1>
    <p class="lede" id="osdr-desc"></p>
  </header>

  <h2>Experimental & Sample Metadata</h2>
  <div class="osdr-meta-grid" id="osdr-meta-grid"></div>

  <div class="toolbar">
    <div style="flex:1; min-width:260px;">
      <label for="osdr-contrast-select">Experimental Contrast</label>
      <select id="osdr-contrast-select" style="width:100%;"></select>
    </div>
    <div>
      <button id="btn-osdr-illust-toggle" class="ppa-illust-toggle is-on" type="button" aria-pressed="true">
        <span class="ppa-illust-dot"></span>
        <span class="illust-label">Illustrations: On</span>
      </button>
    </div>
    <div class="ppa-export-group">
      <button id="btn-osdr-export-svg" class="btn" type="button">Export SVG</button>
      <button id="btn-osdr-export-png" class="btn" type="button">Export PNG (2x)</button>
      <a id="btn-osdr-explorer" href="../explore.html" class="btn primary">Open in Omics Explorer →</a>
    </div>
  </div>

  <h2>16-Pathway Perturbation Summary</h2>
  <p style="color:var(--ppa-soft); font-size:0.9rem; margin-top:-6px;">
    Click any pathway below to project this study's measured log2 fold-change and FDR significance onto the interactive map:
  </p>
  <div class="osdr-pathway-summary" id="osdr-pathway-summary"></div>

  <h3 id="osdr-active-pathway-title" style="margin:12px 0;">Loading pathway diagram...</h3>
  <div class="svg-viewport" id="osdr-svg-viewport">
    <div style="text-align:center; padding:40px; color:var(--ppa-soft);">Loading vector diagram...</div>
  </div>

  <footer>
    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; align-items:center; gap:12px;">
      <div>
        <a href="https://astrobotany.com" class="cose-foot">
          <img src="https://dr-richard-barker.github.io/Plant_response_to_radiation/cose/cose-logo.png" alt="CoSE logo" width="20" height="20">
          <span>Council of Space Entomologists (CoSE)</span>
        </a>
        <span>· Plant Pathway Atlas v0.1.0 · NASA OSDR API v2</span>
      </div>
      <div><span>Licence: MIT (code) / CC-BY-4.0 (data & maps)</span></div>
    </div>
  </footer>
</div>

<script type="module">
  import {{ initOsdrStudyPage }} from '../assets/ppa-osdr.js';
  initOsdrStudyPage('{osd_id}');

  (function() {{
    var btn = document.getElementById('cose-theme-toggle');
    if (!btn) return;
    function update(theme) {{
      document.documentElement.setAttribute('data-theme', theme);
      localStorage.setItem('cose-theme', theme);
      var label = btn.querySelector('.theme-label');
      if (label) label.textContent = theme === 'dark' ? 'Light' : 'Dark';
    }}
    var curr = document.documentElement.getAttribute('data-theme') || 'light';
    update(curr);
    btn.addEventListener('click', function() {{
      update(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
    }});
  }})();
</script>
</body>
</html>
"""


def build_osdr_pages():
    index_path = ROOT / "catalog" / "osdr" / "index.json"
    if not index_path.exists():
        return
    data = json.loads(index_path.read_text(encoding="utf-8"))
    out_dir = DOCS / "osdr"
    out_dir.mkdir(parents=True, exist_ok=True)
    for study in data.get("studies", []):
        osd_id = study["osd_id"]
        page_html = OSDR_PAGE_TEMPLATE.format(
            osd_id=html.escape(osd_id, quote=True),
            title=html.escape(study.get("title", osd_id), quote=True),
        )
        (out_dir / f"{osd_id}.html").write_text(page_html, encoding="utf-8")
    print(f"Generated {len(data.get('studies', []))} OSDR study pages in {out_dir}")


def sync_tree(src: pathlib.Path, dst: pathlib.Path):
    if not src.exists():
        return
    dst.mkdir(parents=True, exist_ok=True)
    for p in src.rglob("*"):
        if p.is_file():
            rel = p.relative_to(src)
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)


def main():
    print("Building self-contained GitHub Pages site in docs/...")

    # 1. Sync maps
    sync_tree(ROOT / "maps" / "svg", DOCS / "maps" / "svg")
    sync_tree(ROOT / "maps" / "sbgn", DOCS / "maps" / "sbgn")

    # 2. Sync catalog
    sync_tree(ROOT / "catalog", DOCS / "catalog")

    # 3. Sync spatial data
    sync_tree(ROOT / "spatial" / "data", DOCS / "spatial" / "data")

    # 4. Copy CITATION.cff and LICENSE
    shutil.copy2(ROOT / "CITATION.cff", DOCS / "CITATION.cff")
    shutil.copy2(ROOT / "LICENSE", DOCS / "LICENSE")
    shutil.copy2(ROOT / "LICENSE-DATA", DOCS / "LICENSE-DATA")

    # 5. Ensure .nojekyll exists
    (DOCS / ".nojekyll").write_text("# Disable Jekyll\n", encoding="utf-8")

    # 6. Generate per-study NASA OSDR pages
    build_osdr_pages()

    print(f"Successfully assembled self-contained docs/ site at {DOCS}")


if __name__ == "__main__":
    main()
