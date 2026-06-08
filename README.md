# PCB 缺陷检测与质量评估系统

这是一个基于 `QT Designer`、`pyuic`、`YOLOv8`、`PyQt5` 和 `Python 3.8` 的工业质检课程项目。项目主题为“PCB 电路板缺陷检测”，核心演示方式是单张图片检测和批量图片质检，视频和摄像头作为扩展功能保留。

## 项目定位

系统模拟 PCB 生产线的视觉质检软件：导入 PCB 图片后，YOLOv8 检测缺陷位置，Qt 界面展示检测框、缺陷类型、严重等级、质检评分、合格结论、维修建议、历史记录和 CSV 质检报告。

## 支持的缺陷类别

- `Missing_hole`：缺孔
- `Mouse_bite`：鼠咬
- `Open_circuit`：开路
- `Short`：短路
- `Spur`：毛刺
- `Spurious_copper`：多余铜

## 功能设计

- 单图质检：选择一张 PCB 图片，显示缺陷框、置信度和检测结论。
- 批量质检：选择一个图片目录，自动检测所有 PCB 图片并保存结果。
- YOLOv8 模型加载：默认读取 `models/best.pt`，也可在界面中手动选择 `.pt` 文件。
- 质检评分：根据缺陷类型和数量自动扣分，输出 `合格`、`需复检` 或 `不合格`。
- 严重告警：检测到缺孔、开路、短路等严重缺陷时在界面提示。
- 维修建议：根据缺陷类型展示原因说明和处理建议。
- 历史记录：SQLite 保存检测来源、缺陷、置信度、数量、评分和时间。
- 缺陷统计：统计高频缺陷、平均置信度和历史合格率。
- 报表导出：导出 CSV 质检报告，便于答辩展示。
- 视频/摄像头：作为扩展功能，可模拟工业相机实时质检。

## 环境

本项目使用你现有的 D 盘 Conda 环境：

```text
D:\Anaconda\envs\myenv
```

已确认该环境包含：

```text
Python 3.8.20
PyQt5 5.15.10
OpenCV 4.11.0
ultralytics 8.3.116
numpy 1.24.3
```

如果后续确实需要安装依赖，建议使用 D 盘缓存，避免占用 C 盘：

```powershell
D:\Anaconda\envs\myenv\python.exe -m pip install -r requirements.txt --cache-dir D:\pip-cache
```

## 运行软件

```powershell
cd D:\生产实习环境\项目
D:\Anaconda\envs\myenv\python.exe main.py
```

如果 `models/best.pt` 不存在，系统会进入演示模式，生成模拟 PCB 缺陷框，方便先查看界面和流程。

## 查看或修改 Qt Designer 界面

界面源文件：

```text
ui/main_window.ui
```

打开 Qt Designer：

```powershell
D:\Anaconda\envs\myenv\Library\bin\designer.exe D:\生产实习环境\项目\ui\main_window.ui
```

重新生成 pyuic 文件：

```powershell
D:\Anaconda\envs\myenv\python.exe -m PyQt5.uic.pyuic ui/main_window.ui -o ui/main_window_ui.py
```

不要在 `ui/main_window_ui.py` 中写业务逻辑，业务逻辑写在 `main.py` 和 `core/` 中。

## 数据集建议

推荐把数据集放到 D 盘，例如：

```text
D:\datasets\pcb
```

优先选择已经带 YOLO 标注的数据集，目录应类似：

```text
D:\datasets\pcb
├── data.yaml
├── images
│   ├── train
│   ├── val
│   └── test
└── labels
    ├── train
    ├── val
    └── test
```

推荐数据集：

- Kaggle：`PCB Defect Detection Dataset`
- Roboflow Universe：`pcb-defects-detection-yolov8`
- Kaggle：`Printed Circuit Board PCB Defects`

## 训练 YOLOv8

`main.py` 不是训练入口，它只负责加载模型并做检测展示。训练用 YOLOv8 命令单独执行。

DeepPCB 原始标签是像素坐标，需要先转换为 YOLOv8 归一化格式：

```powershell
cd D:\生产实习环境\项目
D:\Anaconda\envs\myenv\python.exe convert_deeppcb_to_yolo.py --source D:\datasets\pcb\DeepPCB --target D:\datasets\pcb\DeepPCB_YOLO
```

转换后再使用项目内置训练脚本，避免 `yolo.exe` 命令入口异常：

```powershell
cd D:\生产实习环境\项目
D:\Anaconda\envs\myenv\python.exe train_pcb.py --data D:\datasets\pcb\DeepPCB_YOLO\data.yaml --epochs 80 --imgsz 640 --batch 8
```

如果显存不足，把 `batch=8` 改成 `batch=4` 或 `batch=2`。

训练完成后，把最佳权重复制到：

```text
D:\生产实习环境\项目\models\best.pt
```

训练脚本默认把训练输出保存到固定目录，并复用同一个目录，避免重复训练后路径变成 `pcb_defect_yolov8n2`、`pcb_defect_yolov8n3`：

```text
D:\datasets\pcb\runs\train\pcb_defect_yolov8n
```

如果你想保留每次训练的独立目录，可以加：

```powershell
--increment-name
```

通常最佳权重路径是：

```text
D:\datasets\pcb\runs\train\pcb_defect_yolov8n\weights\best.pt
```

然后重新运行：

```powershell
D:\Anaconda\envs\myenv\python.exe D:\生产实习环境\项目\main.py
```

## 项目结构

```text
.
├── main.py
├── train_pcb.py
├── requirements.txt
├── README.md
├── core/
│   ├── database.py
│   ├── detector.py
│   ├── pcb_catalog.py
│   └── report.py
├── data/
│   └── pcb_quality.db
├── models/
│   └── best.pt
├── runs/
│   ├── pcb_screenshots/
│   └── train/
└── ui/
    ├── main_window.ui
    └── main_window_ui.py
```
