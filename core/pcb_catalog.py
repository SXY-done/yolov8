from __future__ import annotations

from typing import Dict, Iterable


DEFECT_CATALOG: Dict[str, dict] = {
    "Missing_hole": {
        "name_cn": "缺孔",
        "severity": "严重",
        "penalty": 40,
        "description": "PCB 应有钻孔缺失，可能影响装配定位、插件安装或电气连接。",
        "repair": "检查钻孔工艺和定位文件，必要时重新钻孔或报废该板。",
    },
    "Mouse_bite": {
        "name_cn": "鼠咬",
        "severity": "中等",
        "penalty": 20,
        "description": "铜箔边缘出现缺口，形状类似鼠咬，可能降低线路可靠性。",
        "repair": "检查蚀刻和裁切工艺，轻微缺陷可补铜，严重缺陷建议返修。",
    },
    "Open_circuit": {
        "name_cn": "开路",
        "severity": "严重",
        "penalty": 50,
        "description": "线路断开，电流无法正常通过，是影响 PCB 功能的关键缺陷。",
        "repair": "定位断线区域，进行补线、飞线或重新制板。",
    },
    "Short": {
        "name_cn": "短路",
        "severity": "严重",
        "penalty": 50,
        "description": "相邻线路或焊盘异常连通，可能导致烧板或功能失效。",
        "repair": "清理多余铜、锡桥或污染物，复测相邻网络阻抗。",
    },
    "Spur": {
        "name_cn": "毛刺",
        "severity": "中等",
        "penalty": 20,
        "description": "线路边缘产生尖刺或多余分支，可能造成潜在短路风险。",
        "repair": "优化蚀刻参数，必要时人工修边并复检。",
    },
    "Spurious_copper": {
        "name_cn": "多余铜",
        "severity": "中等",
        "penalty": 25,
        "description": "PCB 表面出现不应存在的铜残留，可能造成误连或绝缘风险。",
        "repair": "清除多余铜残留，检查曝光、显影和蚀刻流程。",
    },
    "OK": {
        "name_cn": "未发现缺陷",
        "severity": "正常",
        "penalty": 0,
        "description": "当前图片未检测到 PCB 缺陷目标。",
        "repair": "可进入下一道质检流程，建议按批次抽检复核。",
    },
}

ALIASES = {
    "missing_hole": "Missing_hole",
    "missing hole": "Missing_hole",
    "missinghole": "Missing_hole",
    "mouse_bite": "Mouse_bite",
    "mouse bite": "Mouse_bite",
    "mousebite": "Mouse_bite",
    "open": "Open_circuit",
    "open_circuit": "Open_circuit",
    "open circuit": "Open_circuit",
    "opencircuit": "Open_circuit",
    "short": "Short",
    "spur": "Spur",
    "copper": "Spurious_copper",
    "spurious_copper": "Spurious_copper",
    "spurious copper": "Spurious_copper",
    "spuriouscopper": "Spurious_copper",
    "pin_hole": "Missing_hole",
    "pin hole": "Missing_hole",
    "pin-hole": "Missing_hole",
    "pinhole": "Missing_hole",
    "ok": "OK",
}


def normalize_defect(label: str) -> str:
    text = (label or "").strip()
    if text in DEFECT_CATALOG:
        return text
    key = text.lower().replace("-", "_")
    return ALIASES.get(key, text)


def get_defect_info(label: str) -> dict:
    canonical = normalize_defect(label)
    return DEFECT_CATALOG.get(
        canonical,
        {
            "name_cn": canonical,
            "severity": "未知",
            "penalty": 15,
            "description": "该缺陷类别暂未录入知识库，可在 core/pcb_catalog.py 中补充。",
            "repair": "建议人工复核该检测结果。",
        },
    )


def display_defect(label: str) -> str:
    canonical = normalize_defect(label)
    info = get_defect_info(canonical)
    if canonical == info["name_cn"]:
        return canonical
    return f"{info['name_cn']} ({canonical})"


def score_inspection(labels: Iterable[str]) -> tuple[int, str, str]:
    canonical_labels = [normalize_defect(label) for label in labels]
    if not canonical_labels:
        return 100, "合格", "A"

    score = 100
    has_critical = False
    for label in canonical_labels:
        info = get_defect_info(label)
        score -= int(info.get("penalty", 15))
        if info.get("severity") == "严重":
            has_critical = True

    score = max(0, min(100, score))
    if has_critical or score < 70:
        return score, "不合格", "NG"
    if score >= 90:
        return score, "合格", "A"
    return score, "需复检", "B"
