"""Uji validasi penanda rig humanoid. Pakai: .venv/bin/python scripts/test_markers.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import _marker_problem  # noqa: E402

ok = {"chin": [0, 1.44], "groin": [0, 0.68], "elbow_l": [0.28, 1.09], "elbow_r": [-0.28, 1.09],
      "wrist_l": [0.35, 0.83], "wrist_r": [-0.35, 0.83], "knee_l": [0.14, 0.42], "knee_r": [-0.14, 0.42]}
chibi = {**ok, "chin": [0, 0.93], "groin": [0, 0.33], "knee_l": [0.2, 0.21], "knee_r": [-0.2, 0.21]}
assert _marker_problem(ok, 1.75) is None and _marker_problem(chibi, 1.75) is None
for bad in ({"knee_l": [0.2, 0.0134]}, {"knee_r": [-0.14, 0.7]}, {"chin": [0, 0.7]}, {"wrist_l": [0.28, 1.08]},
            {"knee_l": [-0.2, 0.42]}):
    assert _marker_problem({**ok, **bad}, 1.75), bad
print("OK")
