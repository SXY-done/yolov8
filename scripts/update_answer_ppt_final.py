from __future__ import annotations

import shutil
import zipfile
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(r"D:\生产实习环境\项目")
PPT = ROOT / "docs" / "PCB缺陷检测与质量评估系统-答辩PPT.pptx"
TRAIN = Path(r"D:\datasets\pcb\runs\train\pcb_defect_yolov8n")
ASSETS = ROOT / "docs" / "ppt_assets_final"


def png_to_jpg(source: Path, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    image = cv2.imdecode(np.fromfile(str(source), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Cannot read image: {source}")
    ok, encoded = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not ok:
        raise RuntimeError(f"Cannot encode image: {source}")
    encoded.tofile(str(target))
    return target


def prepare_assets() -> dict[str, Path]:
    ASSETS.mkdir(parents=True, exist_ok=True)
    return {
        "ppt/media/image-6-1.jpg": TRAIN / "labels.jpg",
        "ppt/media/image-6-2.jpg": TRAIN / "labels_correlogram.jpg",
        "ppt/media/image-9-1.jpg": png_to_jpg(TRAIN / "results.png", ASSETS / "results.jpg"),
        "ppt/media/image-9-2.jpg": png_to_jpg(TRAIN / "confusion_matrix_normalized.png", ASSETS / "confusion_matrix_normalized.jpg"),
        "ppt/media/image-9-3.jpg": TRAIN / "val_batch0_pred.jpg",
    }


def replace_many(text: str, replacements: dict[str, str]) -> str:
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def update_slide_xml(name: str, data: bytes) -> bytes:
    text = data.decode("utf-8")
    if name == "ppt/slides/slide1.xml":
        text = replace_many(
            text,
            {
                "课程答辩展示稿": "课程答辩展示稿 / 最终训练版",
            },
        )
    elif name == "ppt/slides/slide8.xml":
        text = replace_many(
            text,
            {
                "训练阶段结果": "最终训练结果",
                "当前 PPT 会读取 results.csv 中最新一轮指标": "80 轮训练完成，best.pt 已生成并接入软件",
                "当前轮次": "训练轮次",
                ">15<": ">80<",
                ">93.2%<": ">97.0%<",
                ">91.1%<": ">95.5%<",
                ">96.6%<": ">98.5%<",
                ">61.2%<": ">75.8%<",
                "train/box_loss": "box_loss",
                ">1.191<": ">0.783<",
                "如果训练尚未完成，本页展示的是当前已产生的阶段性指标；最终答辩前建议重新生成 PPT 或手动替换为最终结果。": "训练已完成 80 轮，验证集 mAP50 达到 0.985，mAP50-95 达到 0.758，模型效果满足课程答辩演示要求。",
                "当前已检测到 best.pt，可在训练完成后复制到 models/best.pt。": "best.pt 已生成：D:\\datasets\\pcb\\runs\\train\\pcb_defect_yolov8n\\weights\\best.pt。",
                "下一步": "模型接入",
                "使用测试集图片进行单图检测与批量检测，补充最终检测截图。": "已复制到项目 models/best.pt 后，Qt 软件可显示“YOLOv8 已加载”并完成单图质检。",
            },
        )
    elif name == "ppt/slides/slide9.xml":
        text = replace_many(
            text,
            {
                "训练样本预览": "训练与验证可视化",
                "YOLOv8 自动生成的训练批次图": "训练曲线、混淆矩阵与验证集预测",
                "train_batch0.jpg": "results.png：训练损失与 mAP 曲线",
                "train_batch1.jpg": "confusion_matrix_normalized.png：归一化混淆矩阵",
                "train_batch2.jpg": "val_batch0_pred.jpg：验证集预测结果",
            },
        )
    elif name == "ppt/slides/slide14.xml":
        text = replace_many(
            text,
            {
                "展示 best.pt、results.csv、训练批次图": "展示 best.pt、最终 mAP 指标、训练曲线与混淆矩阵",
            },
        )
    elif name == "ppt/slides/slide15.xml":
        text = replace_many(
            text,
            {
                "完成 YOLOv8 数据训练流程和 PCB 缺陷检测模型接入方案。": "完成 80 轮 YOLOv8 训练，最终 mAP50=0.985、mAP50-95=0.758，并已生成 best.pt。",
                "完成 PyQt5 桌面端，覆盖检测、评分、告警、记录和报表。": "完成 PyQt5 桌面端，覆盖单图质检、批量质检、评分、告警、记录和报表。",
            },
        )
    return text.encode("utf-8")


def update_ppt() -> None:
    replacements = prepare_assets()
    if not PPT.exists():
        raise FileNotFoundError(PPT)

    backup = PPT.with_name(f"{PPT.stem}.backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}{PPT.suffix}")
    shutil.copy2(PPT, backup)
    temp = PPT.with_suffix(".tmp.pptx")

    with zipfile.ZipFile(PPT, "r") as zin, zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            name = item.filename
            if name in replacements:
                zout.writestr(item, replacements[name].read_bytes())
                continue
            data = zin.read(name)
            if name.startswith("ppt/slides/slide") and name.endswith(".xml"):
                data = update_slide_xml(name, data)
            zout.writestr(item, data)

    temp.replace(PPT)
    print(f"Updated PPT: {PPT}")
    print(f"Backup PPT: {backup}")


if __name__ == "__main__":
    update_ppt()
