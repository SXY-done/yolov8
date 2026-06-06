from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class QualityDatabase:
    def __init__(self, db_path: str | Path = "data/pcb_quality.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inspection_id TEXT NOT NULL,
                    defect_type TEXT NOT NULL,
                    defect_cn TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    quantity INTEGER NOT NULL,
                    severity TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    snapshot_path TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(inspections)").fetchall()}
            if "inspection_id" not in columns:
                conn.execute("ALTER TABLE inspections ADD COLUMN inspection_id TEXT NOT NULL DEFAULT ''")
                conn.execute(
                    """
                    UPDATE inspections
                    SET inspection_id = source || '|' || created_at
                    WHERE inspection_id = ''
                    """
                )
            conn.commit()

    def add_inspection(
        self,
        inspection_id: str,
        defect_type: str,
        defect_cn: str,
        confidence: float,
        quantity: int,
        severity: str,
        decision: str,
        score: int,
        source: str,
        snapshot_path: str,
        created_at: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO inspections (
                    inspection_id, defect_type, defect_cn, confidence, quantity, severity, decision, score, source, snapshot_path, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    inspection_id,
                    defect_type,
                    defect_cn,
                    confidence,
                    quantity,
                    severity,
                    decision,
                    score,
                    source,
                    snapshot_path,
                    created_at,
                ),
            )
            conn.commit()

    def list_recent(self, limit: int = 200, keyword: str = "") -> list[dict[str, Any]]:
        sql = "SELECT * FROM inspections"
        params: list[Any] = []
        if keyword:
            sql += " WHERE defect_type LIKE ? OR defect_cn LIKE ? OR source LIKE ? OR decision LIKE ?"
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
        sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    def defect_counts(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT defect_cn, defect_type, SUM(quantity) AS total, AVG(confidence) AS avg_confidence
                FROM inspections
                WHERE defect_type != 'OK'
                GROUP BY defect_type, defect_cn
                ORDER BY total DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def quality_summary(self) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT decision, COUNT(DISTINCT COALESCE(NULLIF(inspection_id, ''), source || '|' || created_at)) AS total
                FROM inspections
                GROUP BY decision
                """
            ).fetchall()
        summary = {"合格": 0, "需复检": 0, "不合格": 0}
        for row in rows:
            summary[str(row["decision"])] = int(row["total"])
        return summary
