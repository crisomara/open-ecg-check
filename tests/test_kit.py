import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from open_ecg_check import Refused, checks, cli, data, metrics, report
from open_ecg_check.model import ask, load_model
from open_ecg_check.signals import DAMAGE, NO_HEART, synthetic_ecg

ROOT = Path(__file__).resolve().parents[1]
TOY = ROOT / "examples" / "toy_models.py"


def rng():
    return np.random.default_rng(0)


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    folder = tmp_path_factory.mktemp("demo")
    spec = importlib.util.spec_from_file_location("make_demo_data", ROOT / "examples" / "make_demo_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main(folder)
    return folder


def test_auc_matches_scikit_learn_with_ties():
    sk = pytest.importorskip("sklearn.metrics")
    r = rng()
    for _ in range(20):
        y, s = r.integers(0, 2, 80), np.round(r.random(80), 1)
        assert metrics.auc(y, s) == pytest.approx(sk.roc_auc_score(y, s))


def test_wilson_known_value():
    lo, hi = metrics.wilson(45, 50)
    assert (round(lo, 3), round(hi, 3)) == (0.786, 0.957)


def test_cutoff_keeps_the_target():
    y = np.array([1] * 10 + [0] * 5)
    s = np.r_[np.arange(10) / 10, np.zeros(5)]
    assert (s[:10] >= metrics.cutoff_for_sensitivity(y, s, 0.9)).sum() == 9


def test_arm_swap_is_what_the_cables_would_do():
    """Rebuild the limb leads from electrode voltages with the arms exchanged."""
    ra, la, ll = rng().standard_normal((3, 50))

    def limb(ra, la, ll):
        return np.vstack([la - ra, ll - ra, ll - la, ra - (la + ll) / 2, la - (ra + ll) / 2, ll - (ra + la) / 2])

    x = np.vstack([limb(ra, la, ll), np.zeros((6, 50))])
    assert np.allclose(DAMAGE["arm cables swapped"](x, rng(), 500.0)[:6], limb(la, ra, ll))


def test_noise_level():
    x = synthetic_ecg(rng())
    for name, ratio in (("heavy noise (0 dB)", 1.0), ("light noise (12 dB)", 10 ** (-12 / 20))):
        added = DAMAGE[name](x, rng(), 500.0) - x
        assert np.sqrt((added**2).mean()) == pytest.approx(ratio * np.sqrt(x.var(axis=1).mean()))


def test_made_up_noise_keeps_the_limb_leads_consistent():
    for make in NO_HEART.values():
        x = make(rng(), 1000, 500.0)
        assert x.shape == (12, 1000)
        assert np.allclose(x[1] - x[0], x[2])
        assert np.allclose(x[3] + x[4] + x[5], 0)


def test_careless_model_is_caught_and_careful_one_refuses():
    careless = checks.no_heart(load_model(f"{TOY}:careless"), rng(), repeats=10)
    careful = checks.no_heart(load_model(f"{TOY}:careful"), rng(), repeats=10)
    assert sum(r["disease_reported"] for r in careless) > 20
    assert all(r["refused"] == 10 and r["disease_reported"] == 0 for r in careful)


def test_local_accuracy_is_counted_correctly(demo):
    d = data.load(demo)
    truth = iter(d.labels["AFIB"])
    (row,) = checks.local(lambda s, fs: {"AFIB": float(next(truth))}, d, rng())
    assert (row["cases"], row["others"]) == (80, 80)
    assert row["sensitivity"] == row["specificity"] == row["auc"] == 1.0
    assert set(row["by_sex"]) == {"F", "M"}
    assert row["local_cutoff"]["sensitivity"] == 1.0


def test_refused_cases_and_blank_labels(demo):
    d = data.load(demo)
    d.labels["AFIB"][0] = np.nan
    count = iter(range(len(d.paths)))

    def refuses_first_ten(signal, fs):
        if next(count) < 10:
            raise Refused
        return {"AFIB": 0.1}

    (row,) = checks.local(refuses_first_ten, d, rng())
    assert (row["refused"], row["refused_cases"]) == (9, 4)
    assert (row["cases"], row["others"]) == (75, 75)


def test_few_cases_give_no_accuracy(demo):
    d = data.load(demo)
    d.labels["AFIB"][:] = 0
    d.labels["AFIB"][:19] = 1
    (row,) = checks.local(lambda s, fs: {"AFIB": 0.1}, d, rng())
    assert "too few" in row["status"] and "sensitivity" not in row


def test_bad_probability_is_an_error():
    with pytest.raises(ValueError):
        ask(lambda s, fs: {"MI": 1.4}, np.zeros((12, 10)), 500.0)


def test_labels_cannot_point_outside_the_folder(tmp_path):
    (tmp_path / "in").mkdir()
    np.save(tmp_path / "x.npy", np.zeros((12, 10)))
    (tmp_path / "in" / "labels.csv").write_text("file,fs,MI\n../x.npy,500,1\n")
    with pytest.raises(FileNotFoundError):
        data.load(tmp_path / "in")


def test_csv_with_header(tmp_path):
    x = synthetic_ecg(rng(), seconds=1)
    np.savetxt(tmp_path / "a.csv", x.T, delimiter=",", header=",".join("abcdefghijkl"), comments="")
    assert np.allclose(data.read_signal(tmp_path / "a.csv"), x)


def test_report_has_totals_only_and_repeats(demo, tmp_path):
    for name in ("one", "two"):
        assert cli.main(["--model", f"{TOY}:careless", "--data", str(demo), "--out", str(tmp_path / name)]) == 0
    one, two = ((tmp_path / f"{n}.html").read_text(encoding="utf-8") for n in ("one", "two"))
    assert one == two
    numbers = (tmp_path / "one.json").read_text(encoding="utf-8")
    json.loads(numbers)
    for text in (one, numbers):
        assert "ecg0" not in text and ".npy" not in text and demo.name not in text


def test_report_escapes_names():
    result = cli.run(f"{TOY}:careful", None, repeats=1)
    assert "<b>x" not in report.render({**result, "model": "<b>x"})
