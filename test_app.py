"""Smoke test: python test_app.py"""
import pandas as pd
from streamlit.testing.v1 import AppTest
import core

PAGES = ["1. Data", "2. Cleaning", "3. Explore", "4. Insights", "5. Decisions", "6. What-if"]

def run(raw, name, demo):
    at = AppTest.from_file("app.py", default_timeout=60)
    at.session_state.raw, at.session_state.name, at.session_state.demo = raw, name, demo
    at.session_state.df, at.session_state.log = core.clean(raw)
    at.run()
    for p in PAGES:
        at.sidebar.radio[0].set_value(p).run()
        assert not at.exception, (name, p, at.exception)
    print("OK", name)

run(core.load_demo(), "demo", True)
run(pd.DataFrame({"d date": ["2024-01-01", "2024-02-01", None, None], "v": ["1", " ", "3", "3"],
                  "empty": [None] * 4, "t": ["a", "b", "a", "a"]}), "messy", False)
run(pd.DataFrame({"only": [1]}), "tiny", False)
