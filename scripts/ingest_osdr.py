#!/usr/bin/env python3
"""
Ingest Arabidopsis RNA-seq and proteomics studies from the NASA OSDR v2 API,
project all contrasts onto the 16 Plant Pathway Atlas templates, and write
compact JSON bundles to catalog/osdr/.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plantpath.osdr import DEFAULT_ARABIDOPSIS_STUDIES, fetch_and_project_study


def main():
    parser = argparse.ArgumentParser(description="Ingest NASA OSDR studies into Plant Pathway Atlas.")
    parser.add_argument(
        "--studies",
        nargs="+",
        default=DEFAULT_ARABIDOPSIS_STUDIES,
        help="List of OSD accessions (e.g. OSD-37 OSD-120)",
    )
    args = parser.parse_args()

    maps_dir = ROOT / "maps" / "src"
    out_dir = ROOT / "catalog" / "osdr"
    out_dir.mkdir(parents=True, exist_ok=True)

    index_entries = []
    for osd_id in args.studies:
        osd_norm = osd_id.upper()
        if not osd_norm.startswith("OSD-"):
            osd_norm = f"OSD-{osd_norm}"
        print(f"Fetching & projecting {osd_norm} from NASA OSDR API...")
        try:
            bundle = fetch_and_project_study(osd_norm, maps_dir)
        except Exception as exc:
            print(f"  WARNING: Skipping {osd_norm}: {exc}")
            continue

        out_path = out_dir / f"{osd_norm}.json"
        out_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

        meta = bundle["metadata"]
        contrasts = bundle["contrasts"]
        top_pathways = []
        if contrasts:
            ranked = sorted(
                contrasts[0]["pathways"].items(),
                key=lambda kv: (kv[1]["significant_nodes"], kv[1]["mean_abs_log2fc"]),
                reverse=True,
            )
            top_pathways = [
                {
                    "id": pid,
                    "title": pinfo["title"],
                    "significant_nodes": pinfo["significant_nodes"],
                    "mean_abs_log2fc": pinfo["mean_abs_log2fc"],
                }
                for pid, pinfo in ranked[:3]
            ]

        index_entries.append(
            {
                **meta,
                "num_contrasts": len(contrasts),
                "top_pathways": top_pathways,
                "bundle_path": f"catalog/osdr/{osd_norm}.json",
                "page_path": f"osdr/{osd_norm}.html",
            }
        )
        print(
            f"  OK: {osd_norm} ({meta['assay_type']}, {meta['hardware']}, "
            f"{meta['tissue']}, {len(contrasts)} contrasts) -> {out_path.relative_to(ROOT)}"
        )

    index_path = out_dir / "index.json"
    index_path.write_text(json.dumps({"studies": index_entries}, indent=2), encoding="utf-8")
    print(f"Wrote {len(index_entries)} studies to {index_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
