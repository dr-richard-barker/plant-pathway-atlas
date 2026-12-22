/**
 * Shared illustration toggle & figure export utilities (SVG & 2x PNG)
 * for Plant Pathway Atlas (index.html and explore.html).
 */

const STORAGE_KEY = 'ppa-illustrations';

export function getIllustrationState() {
  const saved = localStorage.getItem(STORAGE_KEY);
  return saved === 'off' ? 'off' : 'on';
}

export function setIllustrationState(state) {
  const normalized = state === 'off' ? 'off' : 'on';
  localStorage.setItem(STORAGE_KEY, normalized);
  return normalized;
}

/**
 * Apply illustration visibility & responsive viewBox framing to an <svg> element.
 */
export function applyIllustrationStateToSvg(svgEl, state) {
  if (!svgEl) return;
  const isOn = state !== 'off';
  svgEl.setAttribute('data-illustrations', isOn ? 'on' : 'off');

  // Cache original full width once
  if (!svgEl.dataset.fullWidth) {
    const attrW = svgEl.getAttribute('width');
    const vb = (svgEl.getAttribute('viewBox') || '').trim().split(/\s+/);
    const fullW = attrW || (vb.length === 4 ? vb[2] : '');
    if (fullW) svgEl.dataset.fullWidth = String(fullW);
  }

  const fullW = svgEl.dataset.fullWidth;
  const baseW = svgEl.getAttribute('data-base-width') || fullW;
  const h = svgEl.getAttribute('height') || (svgEl.getAttribute('viewBox') || '').split(/\s+/)[3];
  const targetW = isOn ? fullW : baseW;

  if (targetW && h) {
    svgEl.setAttribute('viewBox', `0 0 ${targetW} ${h}`);
    svgEl.setAttribute('width', targetW);
    const canvasRect = svgEl.querySelector('.ppa-canvas');
    if (canvasRect) {
      canvasRect.setAttribute('width', targetW);
    }
  }
}

/**
 * Prepare a standalone, serialized SVG string respecting `includeIllustrations`.
 * When `includeIllustrations` is false, `#ppa-illustrations` is stripped completely
 * and the canvas/viewBox is cropped to `data-base-width`.
 */
export function serializeSvgForExport(svgEl, includeIllustrations) {
  const clone = svgEl.cloneNode(true);
  applyIllustrationStateToSvg(clone, includeIllustrations ? 'on' : 'off');
  if (!includeIllustrations) {
    const illustLayer = clone.querySelector('#ppa-illustrations');
    if (illustLayer) illustLayer.remove();
  }
  if (!clone.getAttribute('xmlns')) {
    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  }
  const serializer = new XMLSerializer();
  return '<?xml version="1.0" encoding="UTF-8"?>\n' + serializer.serializeToString(clone);
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function exportSvgFile(svgEl, baseFilename, includeIllustrations) {
  if (!svgEl) return;
  const svgStr = serializeSvgForExport(svgEl, includeIllustrations);
  const suffix = includeIllustrations ? '_illustrated' : '_clean';
  const blob = new Blob([svgStr], { type: 'image/svg+xml;charset=utf-8' });
  triggerDownload(blob, `${baseFilename}${suffix}.svg`);
}

export function exportPngFile(svgEl, baseFilename, includeIllustrations, scale = 2) {
  if (!svgEl) return;
  const svgStr = serializeSvgForExport(svgEl, includeIllustrations);
  const parser = new DOMParser();
  const doc = parser.parseFromString(svgStr, 'image/svg+xml');
  const root = doc.documentElement;
  const w = parseFloat(root.getAttribute('width') || '920');
  const h = parseFloat(root.getAttribute('height') || '680');

  const img = new Image();
  const svgBlob = new Blob([svgStr], { type: 'image/svg+xml;charset=utf-8' });
  const url = URL.createObjectURL(svgBlob);

  img.onload = () => {
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    ctx.drawImage(img, 0, 0, w, h);
    URL.revokeObjectURL(url);

    canvas.toBlob((pngBlob) => {
      if (!pngBlob) return;
      const suffix = includeIllustrations ? '_illustrated' : '_clean';
      triggerDownload(pngBlob, `${baseFilename}${suffix}.png`);
    }, 'image/png');
  };
  img.onerror = () => {
    URL.revokeObjectURL(url);
  };
  img.src = url;
}
