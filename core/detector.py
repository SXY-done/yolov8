from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np

from core.pcb_catalog import normalize_defect
from core.runtime_env import configure_ultralytics_env


@dataclass
class Detection:
    class_name: str
    confidence: float
    box: tuple[int, int, int, int]


class PCBDetector:
    def __init__(self, model_path: str | Path = "models/best.pt", conf_threshold: float = 0.35) -> None:
        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.model = None
        self.demo_mode = True
        self.load_error: str | None = None
        self.names: dict[int, str] = {
            0: "Missing_hole",
            1: "Mouse_bite",
            2: "Open_circuit",
            3: "Short",
            4: "Spur",
            5: "Spurious_copper",
        }
        self.load_model(self.model_path)

    def load_model(self, model_path: str | Path) -> bool:
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            self.model = None
            self.demo_mode = True
            self.load_error = None
            return False

        try:
            configure_ultralytics_env(Path(__file__).resolve().parents[1])
            from ultralytics import YOLO

            self.model = YOLO(str(self.model_path))
            if hasattr(self.model, "names") and isinstance(self.model.names, dict):
                self.names = {int(key): normalize_defect(str(value)) for key, value in self.model.names.items()}
            self.demo_mode = False
            self.load_error = None
            return True
        except Exception as exc:
            self.model = None
            self.demo_mode = True
            self.load_error = str(exc)
            return False

    def detect(self, frame: np.ndarray) -> list[Detection]:
        if frame is None or frame.size == 0:
            return []
        if self.demo_mode or self.model is None:
            return self._demo_detect(frame)
        return self._yolo_detect(frame)

    def draw(self, frame: np.ndarray, detections: Iterable[Detection]) -> np.ndarray:
        annotated = frame.copy()
        for det in detections:
            x1, y1, x2, y2 = det.box
            label = f"{det.class_name} {det.confidence:.2f}"
            color = self._box_color(det.class_name)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            label_width = max(160, min(260, len(label) * 11))
            cv2.rectangle(annotated, (x1, max(0, y1 - 26)), (x1 + label_width, y1), color, -1)
            cv2.putText(
                annotated,
                label,
                (x1 + 5, max(18, y1 - 7)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )
        return annotated

    def _yolo_detect(self, frame: np.ndarray) -> list[Detection]:
        results = self.model.predict(frame, conf=self.conf_threshold, verbose=False)
        detections: list[Detection] = []
        for result in results:
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue
            for box in boxes:
                confidence = float(box.conf[0])
                if confidence < self.conf_threshold:
                    continue
                class_id = int(box.cls[0])
                x1, y1, x2, y2 = [int(value) for value in box.xyxy[0].tolist()]
                detections.append(
                    Detection(
                        class_name=normalize_defect(self.names.get(class_id, f"class_{class_id}")),
                        confidence=confidence,
                        box=(x1, y1, x2, y2),
                    )
                )
        return detections

    def _demo_detect(self, frame: np.ndarray) -> list[Detection]:
        height, width = frame.shape[:2]
        if width < 80 or height < 80:
            return []

        mean_value = int(np.mean(frame))
        first = ["Mouse_bite", "Spur", "Spurious_copper"][mean_value % 3]
        detections = [
            Detection(
                class_name=first,
                confidence=0.72 + (mean_value % 12) / 100,
                box=(
                    max(8, width // 5),
                    max(8, height // 4),
                    min(width - 8, width // 5 + width // 4),
                    min(height - 8, height // 4 + height // 5),
                ),
            )
        ]
        if mean_value % 2 == 0:
            detections.append(
                Detection(
                    class_name="Short",
                    confidence=0.81,
                    box=(
                        max(8, width // 2),
                        max(8, height // 2),
                        min(width - 8, width // 2 + width // 5),
                        min(height - 8, height // 2 + height // 6),
                    ),
                )
            )
        return detections

    @staticmethod
    def _box_color(label: str) -> tuple[int, int, int]:
        label = normalize_defect(label)
        if label in {"Short", "Open_circuit", "Missing_hole"}:
            return (36, 36, 220)
        if label in {"Mouse_bite", "Spur", "Spurious_copper"}:
            return (0, 140, 255)
        return (46, 204, 113)
