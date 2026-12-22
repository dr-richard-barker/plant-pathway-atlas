"""
NASA Open Science Data Repository (OSDR) API client & Atlas projection engine.

Fetches Arabidopsis thaliana RNA-seq and proteomics study metadata, sample
characteristics (tissue, age, hardware, illumination), and processed
differential expression/abundance tables from the NASA OSDR REST v2 API,
then projects every contrast onto all 16 Plant Pathway Atlas templates.
"""

from __future__ import annotations

import csv
import io
import json
import pathlib
import re
import subprocess
from typing import Any

from .maps import LaidOutMap, compile_map, load_map
from .project import AGI_PATTERN, ProjectionError, project_expression

OSDR_API_V2 = "https://visualization.osdr.nasa.gov/biodata/api/v2"
OSDR_STUDY_WEB = "https://osdr.nasa.gov/bio/repo/data/studies"

DEFAULT_ARABIDOPSIS_STUDIES = [
    "OSD-37",   # BRIC-19 RNA-seq (seedlings, SpaceX-4)
    "OSD-38",   # BRIC-19 RNA-seq (seedlings, dark-grown)
    "OSD-120",  # BRIC-20 RNA-seq (seedlings, SpaceX-5)
    "OSD-218",  # CARA / APEX RNA-seq (root/shoot)
    "OSD-427",  # Spaceflight Arabidopsis RNA-seq
]


def _http_get_text(url: str, timeout: int = 30) -> str:
    """Fetch URL content via curl (reliable macOS TLS & redirect handling)."""
    res = subprocess.run(
        ["curl", "-sSL", "--max-time", str(timeout), url],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout


def _http_get_json(url: str, timeout: int = 30) -> dict[str, Any]:
    return json.loads(_http_get_text(url, timeout=timeout))


def _flatten_text(obj: Any) -> str:
    if isinstance(obj, str):
        return obj
    if isinstance(obj, list):
        return " ".join(_flatten_text(x) for x in obj)
    if isinstance(obj, dict):
        return " ".join(_flatten_text(v) for v in obj.values())
    return str(obj or "")


def _extract_field_from_text(text: str, patterns: list[tuple[str, str]], default: str = "Not specified") -> str:
    low = text.lower()
    for pat, label in patterns:
        if re.search(pat, low):
            return label
    return default


def _extract_age(text: str) -> str:
    m = re.search(r"(\d+(?:\s*[-–to]+\s*\d+)?\s*[- ]?(?:day|week|hour)s?(?:[- ]old)?)", text, re.IGNORECASE)
    return m.group(1).strip() if m else "Not specified"


def _extract_hardware(text: str, project_id: str) -> str:
    hw_patterns = [
        (r"\bbric[-\s]?(?:led|pdfu|\d+)?\b", "BRIC (Biological Research in Canisters)"),
        (r"\badvanced plant habitat\b|\baph\b", "Advanced Plant Habitat (APH)"),
        (r"\bveggie\b", "Veggie"),
        (r"\bemcs\b|\beuropean modular cultivation\b", "EMCS"),
        (r"\bapex[-\s]?\d*\b", "APEX / Petri Plate"),
        (r"\bcubelab\b", "CubeLab"),
        (r"\bpetri\b", "Petri Plate"),
    ]
    combined = f"{project_id} {text}"
    return _extract_field_from_text(combined, hw_patterns, default="Spaceflight Hardware")


def _extract_tissue(text: str, material_type: str) -> str:
    combined = f"{material_type} {text}"
    tissue_patterns = [
        (r"\broot\s+tip\b|\bprimary\s+root\b|\broots?\b", "Root"),
        (r"\brosette\b|\bleaf\b|\bleaves\b", "Leaf / Rosette"),
        (r"\bshoot\b|\bhypocotyl\b", "Shoot / Hypocotyl"),
        (r"\bseedling\b|\bwhole\s+plant\b", "Whole Seedling"),
        (r"\bcallus\b|\bcell\s+suspension\b", "Cell Culture / Callus"),
        (r"\bsilique\b|\bflower\b|\binflorescence\b", "Floral / Silique"),
    ]
    return _extract_field_from_text(combined, tissue_patterns, default=material_type or "Whole Seedling")


def _extract_illumination(text: str) -> str:
    illum_patterns = [
        (r"\bcontinuous\s+dark\b|\bdark[-\s]?grown\b|\betiolated\b|\babsence\s+of\s+light\b|\bin\s+the\s+dark\b", "Dark (Etiolated)"),
        (r"\b16\s*h\s*(?:/|light)?\s*8\s*h\b|\b16:8\b", "16h Light / 8h Dark"),
        (r"\b12\s*h\s*(?:/|light)?\s*12\s*h\b|\b12:12\b", "12h Light / 12h Dark"),
        (r"\bcontinuous\s+light\b|\b24\s*h\s+light\b", "Continuous Light"),
        (r"\bled\b|\bred/blue\b|\bwhite\s+light\b|\bphotoperiod\b", "Controlled LED Photoperiod"),
    ]
    return _extract_field_from_text(text, illum_patterns, default="Standard Growth Lighting")


def extract_study_metadata(
    osd_id: str,
    dataset_payload: dict[str, Any],
    *,
    sample_count: int = 0,
    first_sample_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Normalize OSDR v2 dataset & sample JSON into structured study metadata."""
    root = dataset_payload.get(osd_id, dataset_payload)
    meta = root.get("metadata", {})

    title = str(meta.get("study title") or meta.get("project title") or osd_id).strip()
    description = str(meta.get("study description") or "").strip()
    protocols = _flatten_text(meta.get("study protocol description", ""))
    sample_blob = _flatten_text(first_sample_meta or {})
    full_text = f"{title} {description} {protocols} {sample_blob}"

    project_id = str(meta.get("project identifier") or "").strip()
    material_type = str(meta.get("material type") or "").strip()
    assay_tech = _flatten_text(meta.get("study assay technology type", "")).strip()
    assay_type = "Proteomics" if "proteom" in assay_tech.lower() or "mass spec" in assay_tech.lower() else "RNA-Seq"

    mission = meta.get("mission") or {}
    mission_name = mission.get("name", "") if isinstance(mission, dict) else str(mission)
    flight_program = str(meta.get("flight program") or "").strip()
    identifiers = str(meta.get("identifiers") or "").strip()
    glds_match = re.search(r"GLDS-\d+", f"{identifiers} {osd_id}", re.IGNORECASE)
    glds_id = glds_match.group(0).upper() if glds_match else ""

    organism = _flatten_text(meta.get("organism", "Arabidopsis thaliana")).strip() or "Arabidopsis thaliana"
    if "arabidopsis" in organism.lower():
        organism = "Arabidopsis thaliana"

    factors = meta.get("study factor name", [])
    if isinstance(factors, str):
        factors = [f.strip() for f in factors.split(",") if f.strip()]

    return {
        "osd_id": osd_id,
        "glds_id": glds_id,
        "title": title,
        "description": description[:600] + ("..." if len(description) > 600 else ""),
        "organism": organism,
        "assay_type": assay_type,
        "assay_technology": assay_tech or assay_type,
        "mission": mission_name or flight_program or "Spaceflight",
        "flight_program": flight_program,
        "project_id": project_id,
        "tissue": _extract_tissue(full_text, material_type),
        "age": _extract_age(full_text),
        "hardware": _extract_hardware(full_text, project_id),
        "illumination": _extract_illumination(full_text),
        "factors": factors,
        "sample_count": sample_count,
        "osdr_url": f"{OSDR_STUDY_WEB}/{osd_id}",
    }


def select_processed_de_file(files_dict: dict[str, Any]) -> tuple[str, str] | None:
    """Pick the best processed differential expression/proteomics CSV from OSDR files."""
    candidates: list[tuple[int, str, str]] = []
    for fname, info in files_dict.items():
        low = fname.lower()
        url = info.get("URL") if isinstance(info, dict) else None
        if not url:
            continue
        if not (low.endswith(".csv") or low.endswith(".tsv")):
            continue
        score = 0
        if "differential_expression" in low or "differential_abundance" in low:
            score += 100
        elif "de_" in low or "deseq" in low or "protein" in low:
            score += 50
        else:
            continue
        if "rrnarm" in low:
            score += 10
        if "glbulkrnaseq" in low:
            score += 5
        candidates.append((score, fname, url))

    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    _, best_name, best_url = candidates[0]
    return best_name, best_url


def parse_osdr_de_contrasts(csv_text: str) -> list[dict[str, Any]]:
    """Parse a multi-contrast GeneLab/OSDR DE CSV into per-contrast expression dicts.

    Returns a list of:
      {"id": "C1", "label": "...", "expression": {AGI: (log2fc, padj)}}
    """
    first_line = csv_text.lstrip("\ufeff").split("\n", 1)[0]
    delimiter = "\t" if "\t" in first_line and "," not in first_line else ","
    reader = csv.reader(io.StringIO(csv_text.lstrip("\ufeff")), delimiter=delimiter)
    rows = [r for r in reader if r]
    if len(rows) < 2:
        raise ValueError("Differential expression table is empty.")

    header = [h.strip() for h in rows[0]]
    body = rows[1:]

    # Find locus identifier column (prefer TAIR / AGI)
    locus_idx = None
    for preferred in ("TAIR", "AGI", "Locus", "ID", "Gene", "ENSEMBL", "SYMBOL"):
        for idx, col in enumerate(header):
            if col.upper() == preferred.upper():
                locus_idx = idx
                break
        if locus_idx is not None:
            break
    if locus_idx is None:
        locus_idx = 0

    # Detect multi-contrast GeneLab columns: Log2fc_(A)v(B) and Adj.p.value_(A)v(B)
    fc_cols: dict[str, int] = {}
    padj_cols: dict[str, int] = {}
    for idx, col in enumerate(header):
        m_fc = re.match(r"^Log2fc_(.+)$", col, re.IGNORECASE)
        if m_fc:
            fc_cols[m_fc.group(1)] = idx
            continue
        m_padj = re.match(r"^Adj\.p\.value_(.+)$", col, re.IGNORECASE)
        if m_padj:
            padj_cols[m_padj.group(1)] = idx

    contrasts: list[dict[str, Any]] = []
    if fc_cols:
        # Prioritize Space Flight vs Ground Control contrasts first
        ordered_keys = sorted(
            fc_cols.keys(),
            key=lambda k: (0 if ("space" in k.lower() or "flight" in k.lower() or "flt" in k.lower()) and "ground" in k.lower() else 1, k),
        )
        for c_idx, key in enumerate(ordered_keys[:12], start=1):
            fc_i = fc_cols[key]
            padj_i = padj_cols.get(key)
            expr: dict[str, tuple[float, float | None]] = {}
            for r in body:
                if len(r) <= fc_i:
                    continue
                raw_id = r[locus_idx].strip().upper()
                if not raw_id or raw_id in ("NA", "NAN", "NONE"):
                    continue
                # Extract first AGI locus if semicolon/comma separated
                agi_m = re.search(r"AT[1-5MC]G\d{5}", raw_id)
                gene_key = agi_m.group(0) if agi_m else raw_id
                try:
                    val = float(r[fc_i])
                except ValueError:
                    continue
                padj = None
                if padj_i is not None and len(r) > padj_i:
                    try:
                        padj = float(r[padj_i])
                    except ValueError:
                        padj = None
                expr[gene_key] = (val, padj)

            clean_label = key.replace(")v(", ") vs (").replace("_", " ")
            contrasts.append({"id": f"C{c_idx}", "label": clean_label, "expression": expr})
    else:
        # Fallback: single-contrast table (log2fc / padj)
        fc_i = next((i for i, c in enumerate(header) if any(k in c.lower() for k in ("log2fc", "logfc", "fc", "ratio"))), 1)
        padj_i = next((i for i, c in enumerate(header) if any(k in c.lower() for k in ("padj", "adj.p", "fdr", "qval"))), None)
        expr = {}
        for r in body:
            if len(r) <= fc_i:
                continue
            raw_id = r[locus_idx].strip().upper()
            agi_m = re.search(r"AT[1-5MC]G\d{5}", raw_id)
            gene_key = agi_m.group(0) if agi_m else raw_id
            if not gene_key or gene_key in ("NA", "NAN"):
                continue
            try:
                val = float(r[fc_i])
            except ValueError:
                continue
            padj = None
            if padj_i is not None and len(r) > padj_i:
                try:
                    padj = float(r[padj_i])
                except ValueError:
                    padj = None
            expr[gene_key] = (val, padj)
        contrasts.append({"id": "C1", "label": "Treated vs Control", "expression": expr})

    return contrasts


def project_study_to_atlas(
    study_meta: dict[str, Any],
    contrasts: list[dict[str, Any]],
    laid_out_maps: list[LaidOutMap],
    *,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Project all study contrasts onto all 16 PPA pathway maps."""
    projected_contrasts: list[dict[str, Any]] = []

    for c in contrasts:
        pathways_out: dict[str, Any] = {}
        for lom in laid_out_maps:
            try:
                proj = project_expression(
                    lom,
                    c["expression"],
                    study=study_meta["osd_id"],
                    contrast=c["label"],
                    organism=study_meta["organism"],
                    aggregator="mean",
                    alpha=alpha,
                )
            except ProjectionError:
                continue

            nodes_dict = {
                nid: {
                    "value": round(nv.value, 4),
                    "p_adj": round(nv.p_adj, 6) if nv.p_adj is not None else None,
                    "significant": nv.significant,
                    "n_loci": nv.n_loci,
                    "loci_used": list(nv.loci_used),
                }
                for nid, nv in proj.values.items()
            }
            sig_count = sum(1 for nv in proj.values.values() if nv.significant)
            mean_abs = (
                sum(abs(nv.value) for nv in proj.values.values()) / len(proj.values)
                if proj.values
                else 0.0
            )
            addressable = proj.nodes_total - len(proj.nodes_without_loci)
            pathways_out[lom.id] = {
                "title": lom.title,
                "nodes_covered": proj.nodes_with_data,
                "nodes_addressable": addressable,
                "fraction_covered": round(proj.fraction_covered, 4),
                "significant_nodes": sig_count,
                "mean_abs_log2fc": round(mean_abs, 4),
                "nodes": nodes_dict,
            }

        if pathways_out:
            projected_contrasts.append(
                {
                    "id": c["id"],
                    "label": c["label"],
                    "gene_count": len(c["expression"]),
                    "pathways": pathways_out,
                }
            )

    return {
        "metadata": study_meta,
        "contrasts": projected_contrasts,
    }


def fetch_and_project_study(osd_id: str, maps_dir: pathlib.Path) -> dict[str, Any]:
    """End-to-end fetch from NASA OSDR v2 API and projection onto all PPA maps."""
    osd_id = osd_id.upper()
    if not osd_id.startswith("OSD-"):
        osd_id = f"OSD-{osd_id}"

    dataset_json = _http_get_json(f"{OSDR_API_V2}/dataset/{osd_id}/")
    files_json = _http_get_json(f"{OSDR_API_V2}/dataset/{osd_id}/files/")
    files_dict = files_json.get(osd_id, {}).get("files", {})

    sample_count = 0
    first_sample_meta = None
    try:
        assays_json = _http_get_json(f"{OSDR_API_V2}/dataset/{osd_id}/assays/")
        assays = assays_json.get(osd_id, {}).get("assays", {})
        if assays:
            first_assay_url = next(iter(assays.values())).get("REST_URL")
            if first_assay_url:
                assay_data = _http_get_json(first_assay_url)
                samples_url = next(iter(assay_data.get(osd_id, {}).get("assays", {}).values())).get("samples", {}).get("REST_URL")
                if samples_url:
                    samples_data = _http_get_json(samples_url)
                    samples = next(iter(samples_data.get(osd_id, {}).get("assays", {}).values())).get("samples", {})
                    sample_count = len(samples)
                    if samples:
                        s_url = next(iter(samples.values())).get("REST_URL")
                        if s_url:
                            first_sample_meta = _http_get_json(s_url)
    except Exception:
        pass

    study_meta = extract_study_metadata(
        osd_id,
        dataset_json,
        sample_count=sample_count,
        first_sample_meta=first_sample_meta,
    )

    de_choice = select_processed_de_file(files_dict)
    if not de_choice:
        raise ValueError(f"No processed differential expression/abundance file found for {osd_id}.")
    de_filename, de_url = de_choice
    study_meta["source_file"] = de_filename
    study_meta["source_file_url"] = de_url

    csv_text = _http_get_text(de_url, timeout=90)
    contrasts = parse_osdr_de_contrasts(csv_text)

    laid_out_maps = [compile_map(load_map(yf)) for yf in sorted(maps_dir.glob("*.yaml"))]
    return project_study_to_atlas(study_meta, contrasts, laid_out_maps)
