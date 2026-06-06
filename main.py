from __future__ import annotations

import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets

from core.database import QualityDatabase
from core.detector import Detection, PCBDetector
from core.pcb_catalog import display_defect, get_defect_info, normalize_defect, score_inspection
from core.report import export_quality_csv, pass_rate
from ui.main_window_ui import Ui_MainWindow


BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs"
SCREENSHOT_DIR = RUNS_DIR / "pcb_screenshots"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def read_image(path: str | Path):
    data = np.fromfile(str(path), dtype=np.uint8)
    if data.size == 0:
        return None
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def write_image(path: str | Path, image) -> bool:
    ok, encoded = cv2.imencode(".jpg", image)
    if ok:
        encoded.tofile(str(path))
        return True
    return cv2.imwrite(str(path), image)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.detector = PCBDetector(BASE_DIR / "models" / "best.pt")
        self.database = QualityDatabase(BASE_DIR / "data" / "pcb_quality.db")
        self.capture: cv2.VideoCapture | None = None
        self.timer = QtCore.QTimer(self)
        self.current_source = "未选择"
        self.frame_index = 0
        self.last_annotated = None

        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        self._configure_ui()
        self._connect_signals()
        self._refresh_all()

    def _configure_ui(self) -> None:
        self.ui.resultTable.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.ui.resultTable.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.ui.resultTable.horizontalHeader().setStretchLastSection(True)

        self.ui.historyTable.setColumnCount(10)
        self.ui.historyTable.setHorizontalHeaderLabels(
            ["ID", "缺陷", "英文类别", "置信度", "数量", "等级", "结论", "评分", "来源", "时间"]
        )
        self.ui.historyTable.horizontalHeader().setStretchLastSection(True)

        self.ui.statsTable.setColumnCount(4)
        self.ui.statsTable.setHorizontalHeaderLabels(["缺陷", "英文类别", "总数量", "平均置信度"])
        self.ui.statsTable.horizontalHeader().setStretchLastSection(True)

        self.ui.statusLabel.setText(self._model_status_text())
        self.ui.alertLabel.setStyleSheet("color:#b91c1c;font-weight:bold;")
        self.ui.scoreLabel.setStyleSheet("font-size:18px;font-weight:bold;color:#0f172a;")
        self.ui.rateLabel.setStyleSheet("color:#0369a1;font-weight:bold;")
        self.ui.titleLabel.setStyleSheet("font-size:22px;font-weight:bold;color:#0f172a;")

    def _connect_signals(self) -> None:
        self.ui.loadModelButton.clicked.connect(self.load_model)
        self.ui.imageButton.clicked.connect(self.open_image)
        self.ui.batchButton.clicked.connect(self.open_batch)
        self.ui.videoButton.clicked.connect(self.open_video)
        self.ui.cameraButton.clicked.connect(self.open_camera)
        self.ui.stopButton.clicked.connect(self.stop_stream)
        self.ui.exportButton.clicked.connect(self.export_report)
        self.ui.refreshButton.clicked.connect(self._refresh_all)
        self.ui.searchEdit.returnPressed.connect(self._refresh_history)
        self.ui.resultTable.itemSelectionChanged.connect(self._show_selected_catalog)
        self.timer.timeout.connect(self._next_frame)

    def load_model(self) -> None:
        model_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "选择 YOLOv8 PCB 模型",
            str(BASE_DIR / "models"),
            "Model (*.pt)",
        )
        if not model_path:
            return
        loaded = self.detector.load_model(model_path)
        if loaded:
            self.ui.statusLabel.setText(f"模型状态：YOLOv8 已加载 - {Path(model_path).name}")
            QtWidgets.QMessageBox.information(self, "模型加载成功", f"已加载模型：{model_path}")
        else:
            self.ui.statusLabel.setText(self._model_status_text())
            reason = f"\n原因：{self.detector.load_error}" if self.detector.load_error else ""
            QtWidgets.QMessageBox.warning(self, "模型加载失败", f"模型无法加载，系统已切换为演示模式。{reason}")

    def _model_status_text(self) -> str:
        if not self.detector.demo_mode:
            return "模型状态：YOLOv8 已加载"
        if self.detector.model_path.exists() and self.detector.load_error:
            return f"模型状态：演示模式（模型加载失败：{self.detector.load_error}）"
        return "模型状态：演示模式（未找到 models/best.pt）"

    def open_image(self) -> None:
        self.stop_stream()
        image_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "选择 PCB 图片",
            str(BASE_DIR),
            "Images (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)",
        )
        if not image_path:
            return
        frame = read_image(image_path)
        if frame is None:
            QtWidgets.QMessageBox.warning(self, "读取失败", "无法读取该 PCB 图片。")
            return
        self.current_source = Path(image_path).name
        self._process_frame(frame, save_record=True)

    def open_batch(self) -> None:
        self.stop_stream()
        directory = QtWidgets.QFileDialog.getExistingDirectory(self, "选择 PCB 图片目录", str(BASE_DIR))
        if not directory:
            return

        paths = [path for path in sorted(Path(directory).iterdir()) if path.suffix.lower() in IMAGE_SUFFIXES]
        if not paths:
            QtWidgets.QMessageBox.warning(self, "批量质检", "该目录下没有可识别的图片文件。")
            return

        processed = 0
        for path in paths:
            frame = read_image(path)
            if frame is None:
                continue
            self.current_source = path.name
            self._process_frame(frame, save_record=True)
            processed += 1
            QtWidgets.QApplication.processEvents()

        self._refresh_all()
        QtWidgets.QMessageBox.information(self, "批量质检完成", f"已处理 {processed} 张 PCB 图片。")

    def open_video(self) -> None:
        self.stop_stream()
        video_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "选择 PCB 检测视频",
            str(BASE_DIR),
            "Videos (*.mp4 *.avi *.mov *.mkv)",
        )
        if not video_path:
            return
        self.capture = cv2.VideoCapture(video_path)
        if not self.capture.isOpened():
            QtWidgets.QMessageBox.warning(self, "读取失败", "无法打开该视频。")
            self.capture = None
            return
        self.current_source = Path(video_path).name
        self.frame_index = 0
        self.timer.start(40)

    def open_camera(self) -> None:
        self.stop_stream()
        self.capture = cv2.VideoCapture(0)
        if not self.capture.isOpened():
            QtWidgets.QMessageBox.warning(self, "摄像头失败", "无法打开本机摄像头。")
            self.capture = None
            return
        self.current_source = "工业相机/摄像头"
        self.frame_index = 0
        self.timer.start(60)

    def stop_stream(self) -> None:
        self.timer.stop()
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def export_report(self) -> None:
        target, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "导出 PCB 质检 CSV 报告",
            str(BASE_DIR / "runs" / f"pcb_quality_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"),
            "CSV (*.csv)",
        )
        if not target:
            return
        records = self.database.list_recent(limit=10000)
        export_quality_csv(records, target)
        QtWidgets.QMessageBox.information(self, "导出完成", f"质检报告已导出：{target}")

    def _next_frame(self) -> None:
        if self.capture is None:
            return
        ok, frame = self.capture.read()
        if not ok:
            self.stop_stream()
            return
        self.frame_index += 1
        save_record = self.frame_index % 25 == 1
        self._process_frame(frame, save_record=save_record)

    def _process_frame(self, frame, save_record: bool) -> None:
        detections = self.detector.detect(frame)
        annotated = self.detector.draw(frame, detections)
        self.last_annotated = annotated
        self._show_frame(annotated)
        self._show_results(detections)
        self._show_alerts(detections)
        if save_record:
            self._save_inspection_records(detections, annotated)
            self._refresh_all()

    def _save_inspection_records(self, detections: list[Detection], annotated) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        inspection_id = uuid4().hex
        snapshot_path = SCREENSHOT_DIR / f"pcb_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.jpg"
        write_image(snapshot_path, annotated)

        if not detections:
            score, decision, _grade = score_inspection([])
            info = get_defect_info("OK")
            self.database.add_inspection(
                inspection_id=inspection_id,
                defect_type="OK",
                defect_cn=info["name_cn"],
                confidence=1.0,
                quantity=0,
                severity=info["severity"],
                decision=decision,
                score=score,
                source=self.current_source,
                snapshot_path=str(snapshot_path),
                created_at=timestamp,
            )
            return

        labels = [det.class_name for det in detections]
        score, decision, _grade = score_inspection(labels)
        grouped: dict[str, list[float]] = {}
        for det in detections:
            grouped.setdefault(normalize_defect(det.class_name), []).append(det.confidence)

        for defect_type, confidences in grouped.items():
            info = get_defect_info(defect_type)
            self.database.add_inspection(
                inspection_id=inspection_id,
                defect_type=defect_type,
                defect_cn=info["name_cn"],
                confidence=sum(confidences) / len(confidences),
                quantity=len(confidences),
                severity=info["severity"],
                decision=decision,
                score=score,
                source=self.current_source,
                snapshot_path=str(snapshot_path),
                created_at=timestamp,
            )

    def _show_frame(self, frame) -> None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb.shape
        bytes_per_line = channels * width
        image = QtGui.QImage(rgb.data, width, height, bytes_per_line, QtGui.QImage.Format_RGB888)
        pixmap = QtGui.QPixmap.fromImage(image)
        self.ui.videoLabel.setPixmap(
            pixmap.scaled(self.ui.videoLabel.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        )

    def _show_results(self, detections: list[Detection]) -> None:
        if not detections:
            self.ui.resultTable.setRowCount(1)
            self._set_result_row(0, "OK", 1.0, 0, "正常", "合格")
            self.ui.scoreLabel.setText("质检评分：100 / 合格 / A")
            self._show_catalog("OK")
            return

        labels = [det.class_name for det in detections]
        score, decision, grade = score_inspection(labels)
        counts = Counter(normalize_defect(det.class_name) for det in detections)
        rows = []
        for defect_type, quantity in counts.items():
            confidence = max(det.confidence for det in detections if normalize_defect(det.class_name) == defect_type)
            info = get_defect_info(defect_type)
            rows.append((defect_type, confidence, quantity, info["severity"], decision))

        self.ui.resultTable.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            self._set_result_row(row_index, *row)
        self.ui.scoreLabel.setText(f"质检评分：{score} / {decision} / {grade}")
        if rows:
            self._show_catalog(rows[0][0])

    def _set_result_row(self, row_index: int, defect_type: str, confidence: float, quantity: int, severity: str, decision: str) -> None:
        values = [display_defect(defect_type), f"{confidence:.2f}", str(quantity), severity, decision]
        for column_index, value in enumerate(values):
            item = QtWidgets.QTableWidgetItem(value)
            item.setData(QtCore.Qt.UserRole, normalize_defect(defect_type))
            self.ui.resultTable.setItem(row_index, column_index, item)

    def _show_alerts(self, detections: list[Detection]) -> None:
        critical = []
        for det in detections:
            defect_type = normalize_defect(det.class_name)
            info = get_defect_info(defect_type)
            if info["severity"] == "严重":
                critical.append(info["name_cn"])

        if critical:
            self.ui.alertLabel.setText(f"严重告警：发现 {', '.join(sorted(set(critical)))}，建议直接判定不合格并人工复核。")
        else:
            self.ui.alertLabel.setText("告警：暂无严重缺陷")

    def _show_selected_catalog(self) -> None:
        selected = self.ui.resultTable.selectedItems()
        if not selected:
            return
        defect_type = selected[0].data(QtCore.Qt.UserRole) or "OK"
        self._show_catalog(str(defect_type))

    def _show_catalog(self, defect_type: str) -> None:
        canonical = normalize_defect(defect_type)
        info = get_defect_info(canonical)
        self.ui.catalogText.setText(
            f"缺陷：{display_defect(canonical)}\n"
            f"严重等级：{info['severity']}\n"
            f"质检扣分：{info['penalty']}\n\n"
            f"缺陷说明：{info['description']}\n\n"
            f"维修建议：{info['repair']}"
        )

    def _refresh_all(self) -> None:
        self._refresh_history()
        self._refresh_stats()

    def _refresh_history(self) -> None:
        keyword = self.ui.searchEdit.text().strip()
        records = self.database.list_recent(limit=300, keyword=keyword)
        self.ui.historyTable.setRowCount(len(records))
        columns = ["id", "defect_cn", "defect_type", "confidence", "quantity", "severity", "decision", "score", "source", "created_at"]
        for row_index, record in enumerate(records):
            for column_index, key in enumerate(columns):
                value = record.get(key, "")
                if key == "confidence":
                    value = f"{float(value):.2f}"
                self.ui.historyTable.setItem(row_index, column_index, QtWidgets.QTableWidgetItem(str(value)))

    def _refresh_stats(self) -> None:
        stats = self.database.defect_counts()
        self.ui.statsTable.setRowCount(len(stats))
        for row_index, item in enumerate(stats):
            values = [item["defect_cn"], item["defect_type"], item["total"], f"{float(item['avg_confidence']):.2f}"]
            for column_index, value in enumerate(values):
                self.ui.statsTable.setItem(row_index, column_index, QtWidgets.QTableWidgetItem(str(value)))

        summary = self.database.quality_summary()
        self.ui.rateLabel.setText(
            f"历史合格率：{pass_rate(summary):.1f}%  合格:{summary.get('合格', 0)}  复检:{summary.get('需复检', 0)}  不合格:{summary.get('不合格', 0)}"
        )

    def closeEvent(self, event) -> None:
        self.stop_stream()
        event.accept()


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
