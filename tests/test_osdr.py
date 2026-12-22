import pathlib

from plantpath.maps import compile_map, load_map
from plantpath.osdr import (
    extract_study_metadata,
    parse_osdr_de_contrasts,
    project_study_to_atlas,
    select_processed_de_file,
)

MAPS_DIR = pathlib.Path(__file__).resolve().parent.parent / "maps" / "src"


def test_extract_study_metadata():
    payload = {
        "OSD-37": {
            "metadata": {
                "study title": "BRIC-19: Spaceflight transcriptional profiling of Arabidopsis seedlings",
                "study description": "10-day-old Arabidopsis thaliana seedlings grown in BRIC-19 in continuous dark on ISS.",
                "project identifier": "BRIC-19",
                "identifiers": "GLDS-37",
                "material type": "Seedlings",
                "organism": "Arabidopsis thaliana",
                "study assay technology type": "RNA Sequencing (RNA-Seq)",
                "mission": {"name": "SpaceX-4"},
                "study factor name": ["Spaceflight", "Ecotype"],
            }
        }
    }
    meta = extract_study_metadata("OSD-37", payload, sample_count=56)
    assert meta["osd_id"] == "OSD-37"
    assert meta["glds_id"] == "GLDS-37"
    assert meta["assay_type"] == "RNA-Seq"
    assert "BRIC" in meta["hardware"]
    assert meta["illumination"] == "Dark (Etiolated)"
    assert meta["age"] == "10-day-old"
    assert meta["sample_count"] == 56


def test_select_processed_de_file():
    files = {
        "raw_counts.csv": {"URL": "https://example.org/raw.csv"},
        "GLDS-37_rna_seq_differential_expression_GLbulkRNAseq.csv": {"URL": "https://example.org/de1.csv"},
        "GLDS-37_rna_seq_differential_expression_rRNArm_GLbulkRNAseq.csv": {"URL": "https://example.org/de2.csv"},
    }
    name, url = select_processed_de_file(files)
    assert name == "GLDS-37_rna_seq_differential_expression_rRNArm_GLbulkRNAseq.csv"
    assert url == "https://example.org/de2.csv"


def test_parse_and_project_osdr_contrasts():
    csv_text = (
        "TAIR,SYMBOL,Log2fc_(Space Flight & Col-0)v(Ground Control & Col-0),Adj.p.value_(Space Flight & Col-0)v(Ground Control & Col-0)\n"
        "AT5G47910,RBOHD,1.85,0.001\n"
        "AT1G64060,RBOHF,1.20,0.02\n"
        "AT1G07890,APX1,0.95,0.01\n"
    )
    contrasts = parse_osdr_de_contrasts(csv_text)
    assert len(contrasts) == 1
    assert "Space Flight" in contrasts[0]["label"]
    assert "AT5G47910" in contrasts[0]["expression"]

    meta = {
        "osd_id": "OSD-TEST",
        "organism": "Arabidopsis thaliana",
        "title": "Test Study",
    }
    ros_map = compile_map(load_map(MAPS_DIR / "PPA-05_ros_redox.yaml"))
    bundle = project_study_to_atlas(meta, contrasts, [ros_map])
    assert len(bundle["contrasts"]) == 1
    p05 = bundle["contrasts"][0]["pathways"]["PPA-05"]
    assert p05["nodes_covered"] >= 2
    assert p05["significant_nodes"] >= 2
