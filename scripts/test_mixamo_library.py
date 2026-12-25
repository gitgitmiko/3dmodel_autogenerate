"""Uji pustaka Mixamo tanpa Blender & tanpa menyentuh data asli. Pakai: .venv/bin/python scripts/test_mixamo_library.py"""

import os
import sys
import tempfile
from pathlib import Path

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import HTTPException  # noqa: E402

from app import main, store, worker  # noqa: E402
from app.config import MAX_CUSTOM_ANIMS, MIXAMO_DIR  # noqa: E402

store.init()
MIXAMO_DIR.mkdir()
for n in ["Sitting Laughing", "Talking", *(f"Klip {i}" for i in range(MAX_CUSTOM_ANIMS))]:
    (MIXAMO_DIR / f"{n}.fbx").write_bytes(b"x")
aid = store.create_asset("uji", {})["id"]
store.update_asset(aid, status="ready")


def add(*names):
    try:
        return main.add_library_animations(aid, main.LibraryBody(names=list(names)))["saved"]
    except HTTPException as e:
        return e.status_code


assert "Talking" in main.mixamo_library()
assert add("Sitting Laughing", "Talking") == ["Sitting_Laughing.fbx", "Talking.fbx"]
assert (worker.asset_dir(aid) / "rig/custom/Talking.fbx").exists()
assert add("Talking") == ["Talking.fbx"]  # diulang: tidak menggandakan
assert add("../../gitgit3d") == 404 and add("Tidak Ada") == 404
assert add(*(f"Klip {i}" for i in range(MAX_CUSTOM_ANIMS - 1))) == 400
print("OK")
