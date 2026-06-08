from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = Path(r"D:\datasets\pcb\DeepPCB")
DEFAULT_TARGET = Path(r"D:\datasets\pcb\DeepPCB_YOLO")
SPLITS = ("train", "valid", "test")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert DeepPCB pixel labels to YOLOv8 normalized labels.")
    parser.add_argument("--source", default=str(DEFAULT_SOURCE), help="DeepPCB source directory.")
    parser.add_argument("--target", default=str(DEFAULT_TARGET), help="Converted YOLO dataset directory.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite target directory if it exists.")
    return parser.parse_args()


def find_image(image_dir: Path, stem: str) -> Path | None:
    for suffix in IMAGE_EXTENSIONS:
        candidate = image_dir / f"{stem}{suffix}"
        if candidate.exists():
            return candidate
    return None


def convert_label_line(line: str, image_width: int, image_height: int) -> str | None:
    parts = line.strip().split()
    if len(parts) != 5:
        return None

    x1, y1, x2, y2, class_id = map(float, parts)
    x1, x2 = sorted((x1, x2))
    y1, y2 = sorted((y1, y2))
    x1 = max(0.0, min(x1, image_width - 1.0))
    x2 = max(0.0, min(x2, image_width - 1.0))
    y1 = max(0.0, min(y1, image_height - 1.0))
    y2 = max(0.0, min(y2, image_height - 1.0))

    box_width = x2 - x1
    box_height = y2 - y1
    if box_width <= 0 or box_height <= 0:
        return None

    x_center = (x1 + x2) / 2.0 / image_width
    y_center = (y1 + y2) / 2.0 / image_height
    norm_width = box_width / image_width
    norm_height = box_height / image_height

    # DeepPCB labels are 1-based: open, short, mousebite, spur, copper, pin-hole.
    yolo_class = int(class_id) - 1
    if yolo_class < 0:
        return None
    return f"{yolo_class} {x_center:.6f} {y_center:.6f} {norm_width:.6f} {norm_height:.6f}"


def convert_split(source_root: Path, target_root: Path, split: str) -> tuple[int, int]:
    source_images = source_root / split / "images"
    source_labels = source_root / split / "labels"
    target_images = target_root / split / "images"
    target_labels = target_root / split / "labels"
    target_images.mkdir(parents=True, exist_ok=True)
    target_labels.mkdir(parents=True, exist_ok=True)

    converted_images = 0
    converted_boxes = 0
    for label_path in sorted(source_labels.glob("*.txt")):
        image_path = find_image(source_images, label_path.stem)
        if image_path is None:
            continue

        image = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            continue
        image_height, image_width = image.shape[:2]

        converted_lines = []
        for line in label_path.read_text(encoding="utf-8").splitlines():
            converted = convert_label_line(line, image_width, image_height)
            if converted:
                converted_lines.append(converted)

        shutil.copy2(image_path, target_images / image_path.name)
        (target_labels / label_path.name).write_text("\n".join(converted_lines), encoding="utf-8")
        converted_images += 1
        converted_boxes += len(converted_lines)

    return converted_images, converted_boxes


def write_data_yaml(target_root: Path) -> None:
    content = f"""train: {target_root.as_posix()}/train/images
val: {target_root.as_posix()}/valid/images
test: {target_root.as_posix()}/test/images

names:
  0: Open_circuit
  1: Short
  2: Mouse_bite
  3: Spur
  4: Spurious_copper
  5: Missing_hole
"""
    (target_root / "data.yaml").write_text(content, encoding="utf-8")


def main() -> int:
    args = parse_args()
    source_root = Path(args.source)
    target_root = Path(args.target)
    if not source_root.exists():
        raise FileNotFoundError(f"Source dataset not found: {source_root}")
    if target_root.exists() and args.overwrite:
        shutil.rmtree(target_root)
    if target_root.exists() and any(target_root.iterdir()):
        raise FileExistsError(f"Target is not empty: {target_root}. Use --overwrite to recreate it.")

    total_images = 0
    total_boxes = 0
    for split in SPLITS:
        images, boxes = convert_split(source_root, target_root, split)
        total_images += images
        total_boxes += boxes
        print(f"{split}: {images} images, {boxes} boxes")

    write_data_yaml(target_root)
    print(f"Converted dataset: {target_root}")
    print(f"Total: {total_images} images, {total_boxes} boxes")
    print(f"Use data yaml: {target_root / 'data.yaml'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
