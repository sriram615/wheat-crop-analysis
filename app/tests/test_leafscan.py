import numpy as np
from wheat_app import leafscan

C = ["healthy", "yellow_rust", "septoria", "other_wheat_condition"]


def test_boxes_inside_and_capped():
    for w, h in [(640, 480), (3000, 400), (320, 320)]:
        b = leafscan.piece_boxes(w, h)
        assert 0 < len(b) <= leafscan.MAX_PIECES
        assert all(0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h for x0, y0, x1, y1 in b)


def test_no_strong_pieces_keeps_full_label():
    p = np.tile([0.1, 0.2, 0.1, 0.6], (10, 1))
    assert leafscan.combine("other_wheat_condition", p, C)[0] == "other_wheat_condition"


def test_one_strong_piece_is_not_enough():
    p = np.tile([0.1, 0.1, 0.1, 0.7], (10, 1)); p[0] = [0, 0.9, 0, 0.1]
    assert leafscan.combine("healthy", p, C)[0] == "healthy"


def test_two_strong_pieces_switch_and_majority_wins():
    p = np.tile([0.1, 0.1, 0.1, 0.7], (10, 1))
    p[0] = p[1] = [0, 0.9, 0, 0.1]
    assert leafscan.combine("other_wheat_condition", p, C)[0] == "yellow_rust"
    p[2] = p[3] = p[4] = [0, 0, 0.95, 0.05]
    assert leafscan.combine("other_wheat_condition", p, C)[0] == "septoria"


def test_batch_label_uses_scan_when_it_changed():
    from types import SimpleNamespace
    from wheat_app.scoring import ImageResult, status_label
    four = SimpleNamespace(display_names={"yellow_rust": "Yellow rust", "other_wheat_condition": "Other"})
    r = ImageResult(name="x", decision={"label": "other_wheat_condition", "not_sure": False})
    assert status_label(r, four) == "Other"
    r.scan = SimpleNamespace(label="yellow_rust", changed=True)
    assert status_label(r, four) == "Yellow rust"
