from __future__ import annotations

import csv
from pathlib import Path


def export_quality_csv(records: list[dict], target_path: str | Path) -> Path:
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "id",
        "defect_type",
        "defect_cn",
        "confidence",
        "quantity",
        "severity",
        "decision",
        "score",
        "source",
        "snapshot_path",
        "created_at",
    ]
    with target.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        for record in records:
            writer.writerow({key: record.get(key, "") for key in headers})
    return target


def pass_rate(summary: dict[str, int]) -> float:
    passed = int(summary.get("合格", 0))
    review = int(summary.get("需复检", 0))
    failed = int(summary.get("不合格", 0))
    total = passed + review + failed
    if total == 0:
        return 0.0
    return passed / total * 100


export_csv = export_quality_csv
