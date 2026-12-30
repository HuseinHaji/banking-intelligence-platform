"""Run from the repository root with the hosted dependencies installed."""
from pathlib import Path
import tempfile
import pandas as pd
from streamlit.testing.v1 import AppTest

data = pd.read_csv("hosted/fdic.csv.gz")
assert data.shape == (244615, 16)
assert data.cert.nunique() == 6600 and data.report_date.nunique() == 47
assert not data.duplicated(["report_date", "cert"]).any()
latest = data.query("report_date == '2026-09-30'")
assert len(latest) == 4284
insured = latest.query("population == 'insured_candidate'")
assert len(insured) == 4205
assert round(insured.total_assets.sum()/1e9, 2) == 26.65
assert round(insured.roa_pct.median(), 2) == 1.29
cap = pd.read_csv("docs/phase64/capacity.csv")
row = cap.query("period=='reserved' and model=='boost_compact' and k==0.1").iloc[0]
assert (row.hits, row.reviews, row.unknown, row.events) == (268, 2614, 151, 859)
assert round(row.lift, 2) == 3.25

app = AppTest.from_file("hosted/app.py", default_timeout=30).run()
assert not app.exception and app.metric[0].value == "4,205"

# Simulate a missing extract without moving or touching the packaged file.
import os
import streamlit as st
st.cache_data.clear()
with tempfile.TemporaryDirectory() as tmp:
    os.environ["BANK_DASHBOARD_SNAPSHOT"] = str(Path(tmp) / "missing.csv.gz")
    app = AppTest.from_file("dashboard/app.py", default_timeout=30).run()
    assert app.error and not app.exception
    app.radio[0].set_value("Model evaluation").run()
    assert not app.exception and app.metric[0].value == "2,614"
print("Snapshot, metrics and missing-file fallback passed")
