import pathlib
import pytest

from plantpath.illustrations import render_illustrations
from plantpath.maps import compile_map, load_map
from plantpath.render import render_svg

MAPS_DIR = pathlib.Path(__file__).resolve().parent.parent / "maps" / "src"
ALL_MAP_FILES = sorted(MAPS_DIR.glob("*.yaml"))


@pytest.mark.parametrize("map_path", ALL_MAP_FILES, ids=lambda p: p.stem)
def test_illustrations_present_and_non_overlapping(map_path):
    laid_out = compile_map(load_map(map_path))
    illust_svg, illust_boxes = render_illustrations(laid_out)

    assert 'id="ppa-illustrations"' in illust_svg
    assert len(illust_boxes) == len(laid_out.compartments)

    # Every illustration card must sit cleanly outside all compartment & node boxes
    for ibox in illust_boxes:
        for comp in laid_out.compartments:
            assert not ibox.overlaps(comp["box"]), (
                f"{laid_out.id}: illustration {ibox} overlaps compartment {comp['id']} {comp['box']}"
            )
        for node in laid_out.nodes:
            assert not ibox.overlaps(node.box), (
                f"{laid_out.id}: illustration {ibox} overlaps node {node.id} {node.box}"
            )


def test_render_svg_toggle_illustrations():
    laid_out = compile_map(load_map(MAPS_DIR / "PPA-02_photosynthesis.yaml"))

    svg_on = render_svg(laid_out, theme="light", include_illustrations=True)
    assert 'data-illustrations="on"' in svg_on
    assert 'id="ppa-illustrations"' in svg_on
    assert "Thylakoid Membrane Architecture" in svg_on

    svg_off = render_svg(laid_out, theme="light", include_illustrations=False)
    assert 'data-illustrations="off"' in svg_off
    assert 'id="ppa-illustrations"' not in svg_off
