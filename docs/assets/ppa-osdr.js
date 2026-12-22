/**
 * Interactive NASA OSDR Study Summary & Pathway Atlas Projection Viewer
 * Powers docs/osdr/<OSD-ID>.html
 */

import {
  getIllustrationState,
  setIllustrationState,
  applyIllustrationStateToSvg,
  exportSvgFile,
  exportPngFile,
} from './ppa-export.js';

function colorForValue(val, maxFc = 2.5) {
  if (val === null || val === undefined || isNaN(val)) return '#f8fafc';
  const clamped = Math.max(-maxFc, Math.min(maxFc, val));
  const ratio = Math.abs(clamped) / maxFc;
  let r, g, b;
  if (clamped > 0) {
    r = Math.round(255 - ratio * (255 - 213));
    g = Math.round(255 - ratio * (255 - 94));
    b = Math.round(255 - ratio * (255 - 0));
  } else if (clamped < 0) {
    r = Math.round(255 - ratio * (255 - 0));
    g = Math.round(255 - ratio * (255 - 114));
    b = Math.round(255 - ratio * (255 - 178));
  } else {
    return '#f8fafc';
  }
  return `rgb(${r}, ${g}, ${b})`;
}

function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export async function initOsdrStudyPage(osdId) {
  const metaGrid = document.getElementById('osdr-meta-grid');
  const titleEl = document.getElementById('osdr-title');
  const descEl = document.getElementById('osdr-desc');
  const badgesEl = document.getElementById('osdr-badges');
  const contrastSel = document.getElementById('osdr-contrast-select');
  const summaryEl = document.getElementById('osdr-pathway-summary');
  const viewportEl = document.getElementById('osdr-svg-viewport');
  const activeTitleEl = document.getElementById('osdr-active-pathway-title');
  const btnIllust = document.getElementById('btn-osdr-illust-toggle');
  const btnExportSvg = document.getElementById('btn-osdr-export-svg');
  const btnExportPng = document.getElementById('btn-osdr-export-png');
  const btnExplorer = document.getElementById('btn-osdr-explorer');

  const svgCache = new Map();
  let illustState = getIllustrationState();
  let bundle = null;
  let currentContrastIdx = 0;
  let currentMapId = 'PPA-01';

  function syncIllustBtn() {
    const isOn = illustState === 'on';
    if (btnIllust) {
      btnIllust.classList.toggle('is-on', isOn);
      btnIllust.setAttribute('aria-pressed', String(isOn));
      const lbl = btnIllust.querySelector('.illust-label');
      if (lbl) lbl.textContent = isOn ? 'Illustrations: On' : 'Illustrations: Off';
    }
    const svgEl = viewportEl.querySelector('svg');
    if (svgEl) applyIllustrationStateToSvg(svgEl, illustState);
  }

  if (btnIllust) {
    btnIllust.addEventListener('click', () => {
      illustState = setIllustrationState(illustState === 'on' ? 'off' : 'on');
      syncIllustBtn();
    });
  }
  syncIllustBtn();

  if (btnExportSvg) {
    btnExportSvg.addEventListener('click', () => {
      const svgEl = viewportEl.querySelector('svg');
      if (svgEl) exportSvgFile(svgEl, `${osdId}_${currentMapId}`, illustState === 'on');
    });
  }
  if (btnExportPng) {
    btnExportPng.addEventListener('click', () => {
      const svgEl = viewportEl.querySelector('svg');
      if (svgEl) exportPngFile(svgEl, `${osdId}_${currentMapId}`, illustState === 'on', 2);
    });
  }

  try {
    const resp = await fetch(`../catalog/osdr/${osdId}.json`);
    if (!resp.ok) throw new Error(`Failed to load ${osdId}.json`);
    bundle = await resp.json();
  } catch (err) {
    viewportEl.innerHTML = `<div class="msg err">Error loading OSDR bundle: ${esc(err.message)}</div>`;
    return;
  }

  const m = bundle.metadata;
  titleEl.textContent = m.title || osdId;
  descEl.textContent = m.description || '';

  const badges = [
    m.osd_id,
    m.glds_id,
    m.assay_type,
    m.project_id,
    m.mission,
  ].filter(Boolean);
  badgesEl.innerHTML =
    badges.map(b => `<span class="ppa-badge">${esc(b)}</span>`).join('') +
    `<a href="${esc(m.osdr_url)}" target="_blank" rel="noopener" class="btn" style="font-size:0.78rem; padding:3px 10px;">View on NASA OSDR ↗</a>`;

  const metaCards = [
    ['Organism', m.organism],
    ['Tissue / Organ', m.tissue],
    ['Age / Stage', m.age],
    ['Hardware', m.hardware],
    ['Illumination', m.illumination],
    ['Assay Technology', m.assay_technology],
    ['Samples', m.sample_count ? `${m.sample_count} samples` : 'See OSDR'],
    ['Factors', (m.factors && m.factors.length) ? m.factors.join(', ') : 'Spaceflight vs Ground Control'],
  ];
  metaGrid.innerHTML = metaCards
    .map(
      ([k, v]) => `
      <div class="osdr-meta-card">
        <div class="osdr-meta-label">${esc(k)}</div>
        <div class="osdr-meta-val">${esc(v)}</div>
      </div>`
    )
    .join('');

  const contrasts = bundle.contrasts || [];
  if (contrasts.length === 0) {
    summaryEl.innerHTML = '<div class="msg warn">No contrasts available for this study.</div>';
    return;
  }

  contrastSel.innerHTML = contrasts
    .map((c, idx) => `<option value="${idx}">${esc(c.label)} (${c.gene_count} loci)</option>`)
    .join('');

  async function renderPathwayMap(mapId) {
    currentMapId = mapId;
    if (btnExplorer) {
      btnExplorer.href = `../explore.html?map=${encodeURIComponent(mapId)}`;
    }
    const contrast = contrasts[currentContrastIdx];
    const pData = contrast.pathways[mapId];
    if (!pData) return;

    activeTitleEl.textContent = `${mapId}: ${pData.title} — ${pData.significant_nodes}/${pData.nodes_addressable} significant nodes (${Math.round(pData.fraction_covered * 100)}% coverage)`;

    if (!svgCache.has(mapId)) {
      const svgText = await fetch(`../maps/svg/${mapId}.svg`).then(r => r.text());
      svgCache.set(mapId, svgText);
    }
    viewportEl.innerHTML = svgCache.get(mapId);
    const svgEl = viewportEl.querySelector('svg');
    if (!svgEl) return;

    applyIllustrationStateToSvg(svgEl, illustState);

    for (const [nid, nval] of Object.entries(pData.nodes || {})) {
      const gNode = svgEl.querySelector(`#node-${nid}`);
      if (!gNode) continue;
      const rect = gNode.querySelector('rect');
      if (rect) {
        rect.style.fill = colorForValue(nval.value);
        if (nval.significant === true) {
          rect.style.stroke = 'var(--ppa-ink)';
          rect.style.strokeWidth = '2.5px';
          rect.style.strokeDasharray = 'none';
        } else if (nval.significant === false) {
          rect.style.stroke = 'var(--ppa-hairline)';
          rect.style.strokeWidth = '1.0px';
          rect.style.strokeDasharray = '3 2';
        }
      }
      gNode.setAttribute('data-projected-val', nval.value.toFixed(3));
    }

    summaryEl.querySelectorAll('.osdr-pathway-row').forEach(row => {
      row.classList.toggle('active', row.dataset.mapId === mapId);
    });
  }

  function renderSummary() {
    const contrast = contrasts[currentContrastIdx];
    const entries = Object.entries(contrast.pathways || {}).sort(
      (a, b) => (b[1].significant_nodes - a[1].significant_nodes) || (b[1].mean_abs_log2fc - a[1].mean_abs_log2fc)
    );
    if (!contrast.pathways[currentMapId] && entries.length > 0) {
      currentMapId = entries[0][0];
    }

    const maxMean = Math.max(...entries.map(([, p]) => p.mean_abs_log2fc), 0.5);
    summaryEl.innerHTML = entries
      .map(([pid, p]) => {
        const pct = Math.min(100, Math.round((p.mean_abs_log2fc / maxMean) * 100));
        return `
          <button type="button" class="osdr-pathway-row ${pid === currentMapId ? 'active' : ''}" data-map-id="${esc(pid)}">
            <div class="osdr-pw-head">
              <span class="ppa-badge">${esc(pid)}</span>
              <span class="osdr-pw-title">${esc(p.title)}</span>
              <span class="osdr-pw-stat">${p.significant_nodes} sig · |log2FC| ${p.mean_abs_log2fc.toFixed(2)}</span>
            </div>
            <div class="osdr-pw-bar-bg"><div class="osdr-pw-bar-fill" style="width:${pct}%"></div></div>
          </button>`;
      })
      .join('');

    summaryEl.querySelectorAll('.osdr-pathway-row').forEach(btn => {
      btn.addEventListener('click', () => renderPathwayMap(btn.dataset.mapId));
    });

    renderPathwayMap(currentMapId);
  }

  contrastSel.addEventListener('change', () => {
    currentContrastIdx = parseInt(contrastSel.value, 10) || 0;
    renderSummary();
  });

  renderSummary();
}
