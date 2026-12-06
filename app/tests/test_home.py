"""The Home dashboard's numbers must match the v2 results report they were copied from."""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
from wheat_app import results as R  # noqa: E402


def test_counts_and_totals():
    assert R.train_total() == 607 + 591 + 745 + 6704 + 142 + 3650 + 79 + 153 + 223 + 183 + 67 + 134 + 60
    assert sum(n for _, n, *_ in R.LOCKED_TEST[:4]) == R.MEAN_SOURCE_TESTS["images"]
    assert [c for _, c, p, _ in R.WEB_BY_CLASS] == [4, 1, 4, 9] and sum(p for _, _, p, _ in R.WEB_BY_CLASS) == 35


def test_mean_of_source_tests_is_mean_of_the_four_sets():
    src = R.LOCKED_TEST[:4]
    assert round(sum(r[3] for r in src) / 4, 3) == R.MEAN_SOURCE_TESTS["v2_accuracy"]
    assert abs(sum(r[2] for r in src) / 4 - R.MEAN_SOURCE_TESTS["v1_accuracy"]) < 0.001


def test_numbers_match_report_if_present():
    rep = APP.parent / "reports/v2/RESULTS_v2_from_colab.md"
    if not rep.is_file():
        return  # the app can be installed without the report
    text = rep.read_text()
    for row in ["| test_kaggle | 2387 | 0.982 | 0.949 | 0.962 | 0.979 | 0.944",
                "| test_yellowrust19 | 817 | 0.010 | 0.178 | 0.129 | 0.956 | 0.788",
                "| test_ethiopia | 82 | 0.000 | 0.000 | 0.000 | 0.988 | 0.988",
                "| test_zenodo_jic | 74 | 0.730 | 0.689 | 0.697 | 0.973 | 0.975",
                "| external_web_photos_v1 | 35 | 0.371 | 0.258 | 0.357 | 0.486 | 0.484",
                "| ethiopia | test_ethiopia | 82 | 0.500", "| zenodo_jic | test_zenodo_jic | 74 | 0.757",
                "| kaggle | train | 607 | 591 | 745 | 6704 |", "| yellowrust19 | train | 142 | 3650 | 0 | 0 |",
                "| zenodo_jic | train | 79 | 153 | 223 | 183 |", "| ethiopia | train | 67 | 134 | 60 | 0 |"]:
        assert row in text, row
