import joblib
import numpy as np
import pandas as pd
import pytest

from research.ml.core import ALL, SETS, fold, features, pipeline
from research.ml.evaluate import capacity, classification, regression
from research.ml.train import threshold


def test_allowlist_is_enforced():
    frame = pd.DataFrame({"total_assets": [1.0], "future_secret": [1.0]})
    with pytest.raises(ValueError):
        features(frame, ["total_assets", "future_secret"])
    assert set(SETS["full"]) == set(ALL)


def test_reserved_test_loader_is_blocked():
    from research.ml.core import load
    with pytest.raises(ValueError):
        load("test")


def test_chronological_fold_purges_overlap():
    frame = pd.DataFrame({
        "report_date": pd.to_datetime(["2018-03-31", "2018-06-30", "2019-03-31"]),
        "outcome_date": pd.to_datetime(["2018-06-30", "2018-09-30", "2019-06-30"]),
        "both_down": [0, 1, 0],
    })
    train, val = fold(frame, "both_down", 2019)
    assert train.report_date.max() < val.report_date.min()
    assert train.outcome_date.max() < val.report_date.min()


def test_missing_outcome_exclusion():
    frame = pd.DataFrame({
        "report_date": pd.to_datetime(["2018-03-31", "2019-03-31", "2019-06-30"]),
        "outcome_date": pd.to_datetime(["2018-06-30", "2019-06-30", pd.NaT]),
        "both_down": [1, 0, np.nan],
    })
    train, val = fold(frame, "both_down", 2019)
    assert len(train) == 1
    assert len(val) == 1


def test_rolling_fold_is_time_bounded():
    frame = pd.DataFrame({
        "report_date": pd.date_range("2015-03-31", periods=24, freq="3ME"),
        "outcome_date": pd.date_range("2015-06-30", periods=24, freq="3ME"),
        "both_down": [0] * 24,
    })
    train, val = fold(frame, "both_down", 2020, rolling=True)
    assert train.report_date.max() < val.report_date.min()


def test_preprocessing_is_training_only_clipping(tmp_path):
    x = pd.DataFrame({"x": [0.0, 1.0, 100.0, 101.0]})
    y = np.array([0, 0, 1, 1])
    model = pipeline("weighted", True).fit(x, y)
    probability = model.predict_proba(x)[:, 1]
    assert np.isfinite(probability).all()
    assert probability.min() >= 0 and probability.max() <= 1
    path = tmp_path / "pipeline.joblib"
    joblib.dump(model, path)
    restored = joblib.load(path)
    np.testing.assert_allclose(restored.predict_proba(x)[:, 1], probability)


def test_probability_validity_and_threshold():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.2, 0.8, 0.9])
    t = threshold(y, p)
    assert 0 <= t <= 1
    row = classification(y, p, t)
    assert row["n"] == 4
    assert 0 <= row["brier"] <= 1


def test_confusion_and_regression_metrics():
    y = np.array([0, 1, 1, 0])
    p = np.array([0.1, 0.8, 0.7, 0.9])
    row = classification(y, p, 0.5)
    assert row["tp"] == 2
    assert row["tn"] == 1
    assert row["fp"] == 1
    assert row["fn"] == 0
    actual = np.array([1.0, 2.0, 3.0])
    predicted = np.array([1.5, 2.5, 2.0])
    row = regression(actual, predicted, np.array([1.0, 1.0, 4.0]), np.array([1.5, 1.5, 1.5]))
    assert row["n"] == 3
    assert row["mae"] == pytest.approx(0.6666666666666666)


def test_precision_at_k():
    frame = pd.DataFrame({
        "score": [0.9, 0.8, 0.7, 0.6],
        "tie": [1, 2, 3, 4],
        "both_down": [1, 0, 1, 0],
    })
    frame["target"] = frame["both_down"]
    row = capacity(frame, "both_down", 0.5)
    assert row["reviews"] == 2
    assert row["hits"] == 1
    assert row["false_alerts"] == 1
