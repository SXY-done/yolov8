# 运行输出目录

程序会在这里保存：

- PCB 检测截图：`pcb_screenshots/`
- YOLOv8 训练输出：`train/`
- CSV 质检报告：`pcb_quality_report_*.csv`

如果手动指定训练输出目录，建议使用纯英文路径：

```powershell
project=D:\datasets\pcb\runs\train
```

这样训练输出会保留在 D 盘，并避开部分训练库对中文路径解析不稳定的问题。

Ultralytics 自身配置缓存会写到项目内：

```text
runs\ultralytics_config
```

这样可以避开默认的 C 盘用户目录。
