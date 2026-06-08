from __future__ import annotations

import os
from pathlib import Path


def configure_ultralytics_env(base_dir: str | Path) -> Path:
    base_path = Path(base_dir)
    config_dir = base_path / "runs" / "ultralytics_config"
    config_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("YOLO_CONFIG_DIR", "runs/ultralytics_config")
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    return config_dir
