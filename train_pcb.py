from __future__ import annotations

import argparse
from pathlib import Path

from core.runtime_env import configure_ultralytics_env


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROJECT = Path(r"D:\datasets\pcb\runs\train")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train YOLOv8 for PCB defect detection.")
    parser.add_argument("--data", default=r"D:\datasets\pcb\DeepPCB_YOLO\data.yaml", help="Path to YOLO data.yaml.")
    parser.add_argument("--model", default="yolov8n.pt", help="Base YOLOv8 model, such as yolov8n.pt or yolov8s.pt.")
    parser.add_argument("--epochs", type=int, default=80, help="Training epochs.")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size.")
    parser.add_argument("--batch", type=int, default=8, help="Batch size. Lower it if GPU memory is not enough.")
    parser.add_argument("--project", default=str(DEFAULT_PROJECT), help="Output directory on D drive.")
    parser.add_argument("--name", default="pcb_defect_yolov8n", help="Training run name.")
    parser.add_argument(
        "--increment-name",
        action="store_true",
        help="Create an auto-incremented run directory instead of reusing the same output directory.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data_path = Path(args.data)
    if not data_path.exists():
        raise FileNotFoundError(f"data.yaml not found: {data_path}")

    configure_ultralytics_env(BASE_DIR)

    from ultralytics import YOLO

    model = YOLO(args.model)
    model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        project=args.project,
        name=args.name,
        exist_ok=not args.increment_name,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
