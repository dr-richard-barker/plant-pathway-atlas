"""
Tailored subcellular vector illustrations for the Plant Pathway Atlas.

Generates crisp, theme-aware SVG illustrations (organelles, lipid bilayer
membrane surfaces, tissue barriers, and key protein surface complexes) placed
in dedicated flanking side-margin panels beside the pathway diagrams so they
never overlap node boxes, edges, or text labels.
"""

from __future__ import annotations

import html
from typing import Any

from .layout import Box


def _esc(s: str) -> str:
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------------------
# Reusable Biological Vector Primitives
# ---------------------------------------------------------------------------

def _panel_card(x: float, y: float, w: float, h: float, title: str) -> str:
    """Subtle flanking frame and micro-label inside the illustration panel."""
    cx = x + w / 2.0
    return (
        f'<g class="ppa-illust-card">'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10" '
        f'fill="var(--ppa-illust-panel-fill)" stroke="var(--ppa-illust-panel-stroke)" '
        f'stroke-width="1" stroke-dasharray="3 3" />'
        f'<text class="ppa-illust-caption" x="{cx:.1f}" y="{y + h - 8:.1f}">{_esc(title)}</text>'
        f"</g>"
    )


def _lipid_bilayer(x: float, y: float, w: float, count: int = 12, gap_range: tuple[float, float] | None = None) -> str:
    """Horizontal phospholipid bilayer ribbon with optional transmembrane protein gap."""
    parts = ['<g class="ppa-illust-bilayer">']
    step = w / max(1, count)
    r = min(3.2, step * 0.36)
    top_y = y
    bot_y = y + 16.0
    for i in range(count):
        hx = x + (i + 0.5) * step
        if gap_range and gap_range[0] <= hx <= gap_range[1]:
            continue
        # Top leaflet head + tails
        parts.append(
            f'<circle cx="{hx:.1f}" cy="{top_y:.1f}" r="{r:.1f}" '
            f'fill="var(--ppa-illust-membrane)" stroke="var(--ppa-illust-stroke)" stroke-width="0.7" />'
            f'<path d="M {hx - 1.2:.1f} {top_y + r:.1f} Q {hx - 2.0:.1f} {top_y + 5.5:.1f} {hx - 1.0:.1f} {top_y + 7.5:.1f} '
            f'M {hx + 1.2:.1f} {top_y + r:.1f} Q {hx + 2.0:.1f} {top_y + 5.5:.1f} {hx + 1.0:.1f} {top_y + 7.5:.1f}" '
            f'stroke="var(--ppa-illust-stroke)" stroke-width="0.7" fill="none" opacity="0.65" />'
        )
        # Bottom leaflet head + tails
        parts.append(
            f'<circle cx="{hx:.1f}" cy="{bot_y:.1f}" r="{r:.1f}" '
            f'fill="var(--ppa-illust-membrane)" stroke="var(--ppa-illust-stroke)" stroke-width="0.7" />'
            f'<path d="M {hx - 1.2:.1f} {bot_y - r:.1f} Q {hx - 2.0:.1f} {bot_y - 5.5:.1f} {hx - 1.0:.1f} {bot_y - 7.5:.1f} '
            f'M {hx + 1.2:.1f} {bot_y - r:.1f} Q {hx + 2.0:.1f} {bot_y - 5.5:.1f} {hx + 1.0:.1f} {bot_y - 7.5:.1f}" '
            f'stroke="var(--ppa-illust-stroke)" stroke-width="0.7" fill="none" opacity="0.65" />'
        )
    parts.append("</g>")
    return "".join(parts)


def _chloroplast_grana(cx: float, cy: float, rx: float = 54.0, ry: float = 30.0) -> str:
    """Chloroplast double-membrane envelope with stacked thylakoid grana and stroma lamellae."""
    parts = ['<g class="ppa-illust-organelle">']
    # Outer & inner envelope
    parts.append(
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="var(--ppa-illust-chloroplast)" stroke="var(--ppa-illust-green)" stroke-width="1.6" />'
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx - 4:.1f}" ry="{ry - 4:.1f}" '
        f'fill="none" stroke="var(--ppa-illust-green)" stroke-width="0.9" stroke-dasharray="3 2" opacity="0.7" />'
    )
    # Stroma lamellae
    parts.append(
        f'<line x1="{cx - 34:.1f}" y1="{cy:.1f}" x2="{cx + 34:.1f}" y2="{cy:.1f}" '
        f'stroke="var(--ppa-illust-green)" stroke-width="1.3" opacity="0.75" />'
        f'<line x1="{cx - 28:.1f}" y1="{cy - 8:.1f}" x2="{cx + 28:.1f}" y2="{cy + 6:.1f}" '
        f'stroke="var(--ppa-illust-green)" stroke-width="1.0" opacity="0.55" />'
    )
    # Three grana stacks
    for gx, discs in [(cx - 26, 4), (cx, 5), (cx + 26, 4)]:
        start_y = cy - (discs * 4.2) / 2.0
        for d in range(discs):
            dy = start_y + d * 4.4
            parts.append(
                f'<rect x="{gx - 9:.1f}" y="{dy:.1f}" width="18" height="3.2" rx="1.6" '
                f'fill="var(--ppa-illust-green)" opacity="0.72" />'
            )
    parts.append("</g>")
    return "".join(parts)


def _mitochondrion_cristae(cx: float, cy: float, rx: float = 52.0, ry: float = 28.0) -> str:
    """Mitochondrion outer membrane with folded inner cristae."""
    # Inner cristae path
    cristae = (
        f"M {cx - rx + 9:.1f} {cy} "
        f"C {cx - rx + 9:.1f} {cy - 16}, {cx - 26:.1f} {cy - 16}, {cx - 22:.1f} {cy - 4} "
        f"L {cx - 18:.1f} {cy + 10} C {cx - 16:.1f} {cy + 15}, {cx - 10:.1f} {cy + 15}, {cx - 10:.1f} {cy + 4} "
        f"L {cx - 6:.1f} {cy - 12} C {cx - 4:.1f} {cy - 17}, {cx + 4:.1f} {cy - 17}, {cx + 4:.1f} {cy - 4} "
        f"L {cx + 8:.1f} {cy + 10} C {cx + 10:.1f} {cy + 15}, {cx + 16:.1f} {cy + 15}, {cx + 16:.1f} {cy + 4} "
        f"L {cx + 20:.1f} {cy - 10} C {cx + 24:.1f} {cy - 16}, {cx + rx - 9:.1f} {cy - 14}, {cx + rx - 9:.1f} {cy} "
        f"C {cx + rx - 9:.1f} {cy + 15}, {cx + 26:.1f} {cy + 19}, {cx:.1f} {cy + 19} "
        f"C {cx - 26:.1f} {cy + 19}, {cx - rx + 9:.1f} {cy + 15}, {cx - rx + 9:.1f} {cy} Z"
    )
    return (
        f'<g class="ppa-illust-organelle">'
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="var(--ppa-illust-mito)" stroke="var(--ppa-illust-amber)" stroke-width="1.6" />'
        f'<path d="{cristae}" fill="var(--ppa-illust-mito-inner)" stroke="var(--ppa-illust-amber)" stroke-width="1.2" />'
        f"</g>"
    )


def _peroxisome_core(cx: float, cy: float, r: float = 24.0) -> str:
    """Peroxisome single-membrane vesicle with crystalline catalase core."""
    return (
        f'<g class="ppa-illust-organelle">'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" '
        f'fill="var(--ppa-illust-mito)" stroke="var(--ppa-illust-amber)" stroke-width="1.5" />'
        f'<rect x="{cx - 9:.1f}" y="{cy - 9:.1f}" width="18" height="18" rx="2" '
        f'transform="rotate(22 {cx:.1f} {cy:.1f})" '
        f'fill="var(--ppa-illust-amber)" opacity="0.35" stroke="var(--ppa-illust-amber)" stroke-width="1" />'
        f"</g>"
    )


def _nucleus_pores(cx: float, cy: float, rx: float = 44.0, ry: float = 28.0) -> str:
    """Nucleus with nuclear pore gaps, nucleolus, and chromatin helix."""
    return (
        f'<g class="ppa-illust-organelle">'
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="var(--ppa-illust-purple-fill)" stroke="var(--ppa-illust-purple)" stroke-width="1.6" stroke-dasharray="10 4" />'
        f'<circle cx="{cx + 12:.1f}" cy="{cy - 3:.1f}" r="9" fill="var(--ppa-illust-purple)" opacity="0.32" />'
        f'<path d="M {cx - 28:.1f} {cy + 4:.1f} Q {cx - 18:.1f} {cy - 10:.1f} {cx - 8:.1f} {cy + 4:.1f} '
        f'T {cx + 10:.1f} {cy + 4:.1f}" fill="none" stroke="var(--ppa-illust-purple)" stroke-width="1.3" opacity="0.75" />'
        f"</g>"
    )


def _er_cisternae(cx: float, cy: float) -> str:
    """Endoplasmic reticulum folded membrane sheets with ribosome dots."""
    parts = [
        '<g class="ppa-illust-organelle">',
        f'<path d="M {cx - 42:.1f} {cy - 12:.1f} Q {cx:.1f} {cy - 20:.1f} {cx + 42:.1f} {cy - 12:.1f} '
        f'M {cx - 46:.1f} {cy:.1f} Q {cx:.1f} {cy - 8:.1f} {cx + 46:.1f} {cy:.1f} '
        f'M {cx - 38:.1f} {cy + 12:.1f} Q {cx:.1f} {cy + 4:.1f} {cx + 38:.1f} {cy + 12:.1f}" '
        f'fill="none" stroke="var(--ppa-illust-stroke)" stroke-width="2.2" stroke-linecap="round" opacity="0.7" />',
    ]
    for dx in (-30, -14, 2, 18, 32):
        parts.append(
            f'<circle cx="{cx + dx:.1f}" cy="{cy - 16:.1f}" r="1.8" fill="var(--ppa-illust-accent)" opacity="0.85" />'
            f'<circle cx="{cx + dx - 3:.1f}" cy="{cy - 4:.1f}" r="1.8" fill="var(--ppa-illust-accent)" opacity="0.85" />'
        )
    parts.append("</g>")
    return "".join(parts)


def _vacuole_tonoplast(cx: float, cy: float, w: float = 86.0, h: float = 46.0) -> str:
    """Central vacuole enclosed by tonoplast with osmotic solute flecks."""
    return (
        f'<g class="ppa-illust-organelle">'
        f'<path d="M {cx - w/2 + 8:.1f} {cy - h/2:.1f} '
        f'C {cx + w/2:.1f} {cy - h/2 - 4:.1f}, {cx + w/2 + 4:.1f} {cy + h/2:.1f}, {cx + w/2 - 10:.1f} {cy + h/2:.1f} '
        f'C {cx - w/2:.1f} {cy + h/2 + 4:.1f}, {cx - w/2 - 4:.1f} {cy - h/2 + 6:.1f}, {cx - w/2 + 8:.1f} {cy - h/2:.1f} Z" '
        f'fill="var(--ppa-illust-blue-fill)" stroke="var(--ppa-illust-blue)" stroke-width="1.5" />'
        f'<circle cx="{cx - 16:.1f}" cy="{cy - 4:.1f}" r="2.2" fill="var(--ppa-illust-blue)" opacity="0.55" />'
        f'<circle cx="{cx + 14:.1f}" cy="{cy + 6:.1f}" r="2.5" fill="var(--ppa-illust-blue)" opacity="0.45" />'
        f'<circle cx="{cx + 2:.1f}" cy="{cy - 8:.1f}" r="1.8" fill="var(--ppa-illust-blue)" opacity="0.5" />'
        f"</g>"
    )


def _protein_atp_synthase(cx: float, cy: float) -> str:
    """F0F1 / CF0F1 ATP synthase transmembrane rotor + catalytic head surface."""
    return (
        f'<g class="ppa-illust-protein">'
        # F0 membrane rotor
        f'<rect x="{cx - 9:.1f}" y="{cy - 4:.1f}" width="18" height="22" rx="4" '
        f'fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-stroke)" stroke-width="1.1" />'
        # Central stalk
        f'<rect x="{cx - 3:.1f}" y="{cy + 17:.1f}" width="6" height="10" rx="2" '
        f'fill="var(--ppa-illust-accent)" opacity="0.75" />'
        # F1 hexameric catalytic crown (lobes)
        f'<circle cx="{cx - 7:.1f}" cy="{cy + 31:.1f}" r="7" fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-stroke)" stroke-width="1.0" />'
        f'<circle cx="{cx + 7:.1f}" cy="{cy + 31:.1f}" r="7" fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-stroke)" stroke-width="1.0" />'
        f'<circle cx="{cx:.1f}" cy="{cy + 34:.1f}" r="7.5" fill="var(--ppa-illust-accent)" opacity="0.35" stroke="var(--ppa-illust-stroke)" stroke-width="1.1" />'
        f"</g>"
    )


def _protein_channel_pore(cx: float, cy: float, label: str = "") -> str:
    """Transmembrane transporter / aquaporin / ion channel surface."""
    parts = [
        '<g class="ppa-illust-protein">',
        f'<path d="M {cx - 14:.1f} {cy - 12:.1f} C {cx - 16:.1f} {cy:.1f}, {cx - 16:.1f} {cy + 16:.1f}, {cx - 12:.1f} {cy + 26:.1f} '
        f'L {cx - 4:.1f} {cy + 26:.1f} L {cx - 4:.1f} {cy - 12:.1f} Z" '
        f'fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-stroke)" stroke-width="1.1" />',
        f'<path d="M {cx + 14:.1f} {cy - 12:.1f} C {cx + 16:.1f} {cy:.1f}, {cx + 16:.1f} {cy + 16:.1f}, {cx + 12:.1f} {cy + 26:.1f} '
        f'L {cx + 4:.1f} {cy + 26:.1f} L {cx + 4:.1f} {cy - 12:.1f} Z" '
        f'fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-stroke)" stroke-width="1.1" />',
        f'<path d="M {cx:.1f} {cy - 18:.1f} L {cx:.1f} {cy + 32:.1f}" stroke="var(--ppa-illust-accent)" stroke-width="1.5" stroke-dasharray="2 2" />',
        "</g>",
    ]
    if label:
        parts.append(f'<text class="ppa-illust-micro" x="{cx:.1f}" y="{cy + 41:.1f}">{_esc(label)}</text>')
    return "".join(parts)


def _protein_rubisco(cx: float, cy: float) -> str:
    """Rubisco L8S8 hexadecameric enzyme surface silhouette."""
    parts = ['<g class="ppa-illust-protein">']
    for dx, dy, r in [(-8, -6, 7), (8, -6, 7), (-10, 5, 7), (10, 5, 7), (0, -9, 6.5), (0, 8, 6.5)]:
        parts.append(
            f'<circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="{r}" '
            f'fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-green)" stroke-width="1.0" />'
        )
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="var(--ppa-illust-green)" opacity="0.45" />')
    parts.append("</g>")
    return "".join(parts)


def _protein_proteasome(cx: float, cy: float) -> str:
    """26S proteasome barrel + 19S regulatory cap."""
    return (
        f'<g class="ppa-illust-protein">'
        f'<rect x="{cx - 12:.1f}" y="{cy - 8:.1f}" width="24" height="24" rx="5" '
        f'fill="var(--ppa-illust-protein)" stroke="var(--ppa-illust-stroke)" stroke-width="1.2" />'
        f'<line x1="{cx - 11:.1f}" y1="{cy:.1f}" x2="{cx + 11:.1f}" y2="{cy:.1f}" stroke="var(--ppa-illust-stroke)" stroke-width="0.9" opacity="0.6" />'
        f'<line x1="{cx - 11:.1f}" y1="{cy + 8:.1f}" x2="{cx + 11:.1f}" y2="{cy + 8:.1f}" stroke="var(--ppa-illust-stroke)" stroke-width="0.9" opacity="0.6" />'
        f'<path d="M {cx - 14:.1f} {cy - 10:.1f} Q {cx:.1f} {cy - 22:.1f} {cx + 14:.1f} {cy - 10:.1f} Z" '
        f'fill="var(--ppa-illust-accent)" opacity="0.4" stroke="var(--ppa-illust-stroke)" stroke-width="1.0" />'
        f"</g>"
    )


def _stomata_guard_cells(cx: float, cy: float) -> str:
    """Paired kidney-shaped guard cells framing a stomatal pore."""
    return (
        f'<g class="ppa-illust-organelle">'
        # Left guard cell
        f'<path d="M {cx - 6:.1f} {cy - 24:.1f} C {cx - 34:.1f} {cy - 22:.1f}, {cx - 34:.1f} {cy + 22:.1f}, {cx - 6:.1f} {cy + 24:.1f} '
        f'C {cx - 12:.1f} {cy + 10:.1f}, {cx - 12:.1f} {cy - 10:.1f}, {cx - 6:.1f} {cy - 24:.1f} Z" '
        f'fill="var(--ppa-illust-chloroplast)" stroke="var(--ppa-illust-green)" stroke-width="1.5" />'
        # Right guard cell
        f'<path d="M {cx + 6:.1f} {cy - 24:.1f} C {cx + 34:.1f} {cy - 22:.1f}, {cx + 34:.1f} {cy + 22:.1f}, {cx + 6:.1f} {cy + 24:.1f} '
        f'C {cx + 12:.1f} {cy + 10:.1f}, {cx + 12:.1f} {cy - 10:.1f}, {cx + 6:.1f} {cy - 24:.1f} Z" '
        f'fill="var(--ppa-illust-chloroplast)" stroke="var(--ppa-illust-green)" stroke-width="1.5" />'
        # Pore opening
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="6.5" ry="15" fill="var(--ppa-bg)" stroke="var(--ppa-illust-stroke)" stroke-width="1" stroke-dasharray="2 2" />'
        f"</g>"
    )


def _casparian_strip_radial(cx: float, cy: float) -> str:
    """Root radial cross-section: epidermis -> cortex -> Casparian strip -> stele."""
    return (
        f'<g class="ppa-illust-organelle">'
        f'<rect x="{cx - 56:.1f}" y="{cy - 22:.1f}" width="26" height="44" rx="4" fill="var(--ppa-illust-panel-fill)" stroke="var(--ppa-illust-stroke)" stroke-width="1" />'
        f'<rect x="{cx - 26:.1f}" y="{cy - 22:.1f}" width="26" height="44" rx="4" fill="var(--ppa-illust-panel-fill)" stroke="var(--ppa-illust-stroke)" stroke-width="1" />'
        # Endodermis + Casparian lignin/suberin band
        f'<rect x="{cx + 4:.1f}" y="{cy - 22:.1f}" width="18" height="44" rx="3" fill="var(--ppa-illust-mito)" stroke="var(--ppa-illust-amber)" stroke-width="1.4" />'
        f'<rect x="{cx + 10:.1f}" y="{cy - 22:.1f}" width="6" height="44" fill="var(--ppa-illust-amber)" opacity="0.65" />'
        # Xylem stele
        f'<circle cx="{cx + 42:.1f}" cy="{cy - 9:.1f}" r="8" fill="var(--ppa-illust-blue-fill)" stroke="var(--ppa-illust-blue)" stroke-width="1.4" />'
        f'<circle cx="{cx + 42:.1f}" cy="{cy + 10:.1f}" r="6.5" fill="var(--ppa-illust-blue-fill)" stroke="var(--ppa-illust-blue)" stroke-width="1.4" />'
        f'<text class="ppa-illust-micro" x="{cx + 13:.1f}" y="{cy + 33:.1f}">Casparian</text>'
        f"</g>"
    )


def _plasmodesmata_channel(cx: float, cy: float) -> str:
    """Cell wall channel with ER desmotubule and callose neck sphincter."""
    return (
        f'<g class="ppa-illust-organelle">'
        # Upper & lower cell wall blocks
        f'<rect x="{cx - 48:.1f}" y="{cy - 24:.1f}" width="96" height="14" rx="3" fill="var(--ppa-illust-panel-fill)" stroke="var(--ppa-illust-stroke)" stroke-width="1.2" />'
        f'<rect x="{cx - 48:.1f}" y="{cy + 10:.1f}" width="96" height="14" rx="3" fill="var(--ppa-illust-panel-fill)" stroke="var(--ppa-illust-stroke)" stroke-width="1.2" />'
        # Callose sphincter collars
        f'<ellipse cx="{cx - 26:.1f}" cy="{cy - 9:.1f}" rx="7" ry="4" fill="var(--ppa-illust-amber)" opacity="0.55" />'
        f'<ellipse cx="{cx - 26:.1f}" cy="{cy + 9:.1f}" rx="7" ry="4" fill="var(--ppa-illust-amber)" opacity="0.55" />'
        f'<ellipse cx="{cx + 26:.1f}" cy="{cy - 9:.1f}" rx="7" ry="4" fill="var(--ppa-illust-amber)" opacity="0.55" />'
        f'<ellipse cx="{cx + 26:.1f}" cy="{cy + 9:.1f}" rx="7" ry="4" fill="var(--ppa-illust-amber)" opacity="0.55" />'
        # Desmotubule (appressed ER)
        f'<rect x="{cx - 52:.1f}" y="{cy - 3:.1f}" width="104" height="6" rx="3" fill="var(--ppa-illust-purple-fill)" stroke="var(--ppa-illust-purple)" stroke-width="1.2" />'
        f"</g>"
    )


def _phloem_sieve_element(cx: float, cy: float) -> str:
    """Companion cell + sieve tube element with sieve plate pores."""
    return (
        f'<g class="ppa-illust-organelle">'
        # Companion cell
        f'<rect x="{cx - 48:.1f}" y="{cy - 22:.1f}" width="30" height="44" rx="6" fill="var(--ppa-illust-chloroplast)" stroke="var(--ppa-illust-green)" stroke-width="1.3" />'
        # Sieve element tube
        f'<rect x="{cx - 12:.1f}" y="{cy - 24:.1f}" width="58" height="48" rx="6" fill="var(--ppa-illust-blue-fill)" stroke="var(--ppa-illust-blue)" stroke-width="1.3" />'
        # Sieve plate with pores
        f'<line x1="{cx - 12:.1f}" y1="{cy:.1f}" x2="{cx + 46:.1f}" y2="{cy:.1f}" stroke="var(--ppa-illust-blue)" stroke-width="3" stroke-dasharray="5 4" />'
        f'<path d="M {cx + 17:.1f} {cy - 15:.1f} L {cx + 17:.1f} {cy + 16:.1f}" stroke="var(--ppa-illust-accent)" stroke-width="1.6" stroke-dasharray="2 2" />'
        f"</g>"
    )


def _membrane_receptor_complex(cx: float, cy: float, label: str = "RLK / RBOHD") -> str:
    """Bilayer segment with transmembrane receptor / NADPH oxidase surface."""
    return (
        _lipid_bilayer(cx - 54, cy - 8, 108, count=14, gap_range=(cx - 14, cx + 14))
        + _protein_channel_pore(cx, cy - 2, label=label)
    )


# ---------------------------------------------------------------------------
# Compartment & Map-Specific Illustration Orchestration
# ---------------------------------------------------------------------------

def compute_illustration_panel_x(laid_out_map: Any) -> float:
    """Return the X coordinate where the flanking right-side illustration panel starts."""
    max_x2 = 0.0
    for c in laid_out_map.compartments:
        max_x2 = max(max_x2, c["box"].x2)
    for n in laid_out_map.nodes:
        max_x2 = max(max_x2, n.box.x2)
    return max_x2 + 18.0


PANEL_WIDTH = 176.0
PANEL_RIGHT_MARGIN = 18.0


def _render_compartment_illustration(map_id: str, comp_id: str, px: float, py: float, pw: float, ph: float) -> str:
    """Render a tailored vector illustration inside a compartment's flanking panel slot."""
    cx = px + pw / 2.0
    cy = py + ph / 2.0 - 4.0

    # Map-specific overrides for bespoke molecular narratives
    if map_id == "PPA-02":
        # Photosynthesis & Thylakoid Bioenergetics: thylakoid bilayer + PSII/Cyt b6f/PSI/CF0F1
        parts = [_panel_card(px, py, pw, ph, "Thylakoid Membrane Architecture")]
        parts.append(_chloroplast_grana(cx, py + 70, rx=58, ry=32))
        parts.append(_lipid_bilayer(px + 14, py + 150, pw - 28, count=16, gap_range=(cx - 46, cx + 46)))
        parts.append(_protein_channel_pore(cx - 32, py + 146, label="PSII"))
        parts.append(_protein_channel_pore(cx + 2, py + 146, label="PSI"))
        parts.append(_protein_atp_synthase(cx + 36, py + 146))
        parts.append(f'<text class="ppa-illust-micro" x="{cx + 36:.1f}" y="{py + 198:.1f}">CF0F1</text>')
        if ph > 280:
            parts.append(_protein_rubisco(cx, py + 275))
            parts.append(f'<text class="ppa-illust-micro" x="{cx:.1f}" y="{py + 302:.1f}">Stroma Rubisco</text>')
        return "".join(parts)

    if map_id == "PPA-04" and "inner_membrane" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Mitochondrial ETC & F0F1")]
        parts.append(_mitochondrion_cristae(cx, py + 72, rx=56, ry=30))
        parts.append(_lipid_bilayer(px + 14, py + 165, pw - 28, count=16, gap_range=(cx - 42, cx + 42)))
        parts.append(_protein_channel_pore(cx - 26, py + 162, label="I-IV"))
        parts.append(_protein_atp_synthase(cx + 24, py + 162))
        parts.append(f'<text class="ppa-illust-micro" x="{cx + 24:.1f}" y="{py + 214:.1f}">F0F1 ATPase</text>')
        return "".join(parts)

    if map_id == "PPA-05" and comp_id == "plasma_membrane":
        parts = [_panel_card(px, py, pw, ph, "RBOHD Oxidative Burst")]
        parts.append(_membrane_receptor_complex(cx, cy, label="RBOHD/F"))
        return "".join(parts)

    if map_id == "PPA-13" and "sieve" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Sieve Plate & Companion Cell")]
        parts.append(_phloem_sieve_element(cx, cy))
        return "".join(parts)

    if map_id == "PPA-14" and "endodermis" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Radial Casparian Barrier")]
        parts.append(_casparian_strip_radial(cx, cy - 4))
        return "".join(parts)

    if map_id == "PPA-15" and "guard_cell" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Guard Cell Stomatal Pore")]
        parts.append(_stomata_guard_cells(cx, cy))
        return "".join(parts)

    if map_id == "PPA-16" and "plasmodesmata" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Desmotubule & Callose Neck")]
        parts.append(_plasmodesmata_channel(cx, cy))
        return "".join(parts)

    # Compartment-based defaults tailored across all remaining compartments
    if "chloroplast" in comp_id or "thylakoid" in comp_id:
        title = "Rubisco & Stroma" if "stroma" in comp_id else "Plastid Envelope"
        parts = [_panel_card(px, py, pw, ph, title)]
        parts.append(_chloroplast_grana(cx, cy - (18 if ph > 210 else 0)))
        if ph > 210:
            parts.append(_protein_rubisco(cx, cy + 44))
            parts.append(f'<text class="ppa-illust-micro" x="{cx:.1f}" y="{cy + 68:.1f}">Rubisco L8S8</text>')
        return "".join(parts)

    if "mitochondri" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Mitochondrial Cristae")]
        parts.append(_mitochondrion_cristae(cx, cy))
        return "".join(parts)

    if "peroxisome" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Peroxisomal Core")]
        parts.append(_peroxisome_core(cx, cy))
        return "".join(parts)

    if "nucleus" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Nuclear Envelope & TF")]
        parts.append(_nucleus_pores(cx, cy))
        return "".join(parts)

    if "endoplasmic" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "ER Cisternae & CYP450")]
        parts.append(_er_cisternae(cx, cy))
        return "".join(parts)

    if "vacuol" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Tonoplast & Vacuole")]
        parts.append(_vacuole_tonoplast(cx, cy - (18 if ph > 190 else 0)))
        if ph > 190:
            parts.append(_membrane_receptor_complex(cx, cy + 44, label="V-ATPase"))
        return "".join(parts)

    if "plasma_membrane" in comp_id or "membrane" in comp_id:
        label = "PRR / RLK" if map_id == "PPA-10" else "H+-ATPase / SWEET"
        parts = [_panel_card(px, py, pw, ph, "Plasma Membrane Surface")]
        parts.append(_membrane_receptor_complex(cx, cy, label=label))
        return "".join(parts)

    # Cytosol / general fallback: proteasome for PPA-11, metabolic hub otherwise
    if map_id == "PPA-11" and comp_id == "cytosol":
        parts = [_panel_card(px, py, pw, ph, "26S Proteasome Complex")]
        parts.append(_protein_proteasome(cx, cy))
        return "".join(parts)

    if "root" in comp_id:
        parts = [_panel_card(px, py, pw, ph, "Root Radial Transport")]
        parts.append(_casparian_strip_radial(cx, cy - 4))
        return "".join(parts)

    parts = [_panel_card(px, py, pw, ph, "Cytosolic Enzyme Surface")]
    parts.append(_protein_rubisco(cx, cy))
    return "".join(parts)


def render_illustrations(laid_out_map: Any) -> tuple[str, list[Box]]:
    """Render the complete `<g id="ppa-illustrations">` layer and return (svg_str, bboxes).

    Every illustration element is placed inside the flanking right-side panel
    (`x >= panel_x`) so it never overlaps any pathway node, edge, or label.
    """
    panel_x = compute_illustration_panel_x(laid_out_map)
    parts: list[str] = [
        '<g id="ppa-illustrations" class="ppa-illustration-layer" aria-hidden="true">'
    ]
    bboxes: list[Box] = []

    for comp in laid_out_map.compartments:
        cb: Box = comp["box"]
        cid: str = comp["id"]
        # Connector bracket from compartment band right edge to illustration card
        conn_x1 = cb.x2 + 2.0
        conn_x2 = panel_x - 2.0
        mid_y = cb.cy
        parts.append(
            f'<line x1="{conn_x1:.1f}" y1="{mid_y:.1f}" x2="{conn_x2:.1f}" y2="{mid_y:.1f}" '
            f'stroke="var(--ppa-illust-panel-stroke)" stroke-width="1.2" stroke-dasharray="2 2" />'
        )
        parts.append(_render_compartment_illustration(laid_out_map.id, cid, panel_x, cb.y, PANEL_WIDTH, cb.h))
        bboxes.append(Box(panel_x, cb.y, PANEL_WIDTH, cb.h))

    parts.append("</g>")
    return "\n".join(parts), bboxes
