"""
01_model_inventory.py
====================================
功能：遍历 m0-m19 模型目录，验证 .pt 文件完整性，
      提取元信息（输入尺寸/类别数/模型类型），
      输出 Excel 报告（含文件完整性 + 元信息 + 类别映射 三个 Sheet）

用法：
    python 01_model_inventory.py \
           --root /path/to/models \
           --output model_inventory.xlsx

依赖：
    pip install torch openpyxl pandas
"""

import os
import sys
import glob
import argparse
from pathlib import Path

import torch
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ============================================================
# 1. 工具函数
# ============================================================

def find_pt_files(root):
    """递归查找所有 .pt / .pth 文件"""
    files = []
    root = Path(root)
    for ext in ("*.pt", "*.pth"):
        files.extend(root.rglob(ext))
    return sorted(files)


def inspect_model(filepath):
    """
    加载 .pt 文件并提取元信息。
    返回 dict，包含：
        load_status, model_type, input_size, num_classes,
        class_names, framework, notes
    """
    info = {
        "load_status": "❌ 失败",
        "model_type": "未知",
        "input_size": "未知",
        "num_classes": "未知",
        "class_names": "未知",
        "framework": "PyTorch",
        "notes": "",
    }

    try:
        # 优先用 map_location='cpu' 避免 GPU 问题
        obj = torch.load(filepath, map_location="cpu", weights_only=False)
    except Exception as e:
        info["notes"] = f"加载报错: {str(e)[:80]}"
        # 尝试 weights_only=True（PyTorch 2.0+ 安全加载）
        try:
            obj = torch.load(filepath, map_location="cpu", weights_only=True)
            info["notes"] = "仅权重(weights_only=True)"
        except Exception as e2:
            info["notes"] += f" | weights_only也失败: {str(e2)[:60]}"
            return info

    # ---------- 判断模型类型 ----------
    if isinstance(obj, dict):
        # 可能是 state_dict / checkpoint / {model, class_names, ...}
        keys = list(obj.keys())

        if "model" in obj or "state_dict" in obj:
            info["model_type"] = "仅权重字典"
            info["load_status"] = "⚠️ 仅权重"
            # 尝试从 state_dict 推断类别数
            sd = obj.get("model") or obj.get("state_dict")
            if isinstance(sd, dict):
                info["num_classes"] = _infer_num_classes(sd)
                info["input_size"] = _infer_input_size(sd)
        elif "class_names" in obj:
            info["model_type"] = "完整模型(含类别)"
            info["load_status"] = "✅ 正常"
            info["class_names"] = obj["class_names"]
            info["num_classes"] = len(obj["class_names"])
        else:
            # 纯 state_dict
            info["model_type"] = "仅权重字典(state_dict)"
            info["load_status"] = "⚠️ 仅权重"
            info["num_classes"] = _infer_num_classes(obj)
            info["input_size"] = _infer_input_size(obj)
    else:
        # 可能是 torch.nn.Module 或 ScriptModule
        info["model_type"] = "完整模型(Module)"
        info["load_status"] = "✅ 正常"
        try:
            # 尝试获取类别数
            if hasattr(obj, "nc"):
                info["num_classes"] = obj.nc
            elif hasattr(obj, "num_classes"):
                info["num_classes"] = obj.num_classes
            # 尝试获取输入尺寸
            if hasattr(obj, "imgsz"):
                info["input_size"] = f"{obj.imgsz}×{obj.imgsz}"
            elif hasattr(obj, "input_size"):
                s = obj.input_size
                info["input_size"] = f"{s[0]}×{s[1]}" if hasattr(s, "__len__") else str(s)
            # 尝试获取类别名
            if hasattr(obj, "names"):
                info["class_names"] = obj.names
        except Exception as e:
            info["notes"] = f"属性提取警告: {str(e)[:60]}"

    # 如果仍未知，尝试 JIT 检测
    if info["model_type"] == "未知":
        try:
            jit_model = torch.jit.load(filepath, map_location="cpu")
            info["model_type"] = "JIT 编译模型"
            info["load_status"] = "✅ 正常(JIT)"
        except Exception:
            pass

    return info


def _infer_num_classes(state_dict):
    """从 state_dict 最后一层的 shape 推断类别数"""
    # 常见输出头关键字
    keywords = ["head", "detect", "classifier", "fc", "linear", "output", "pred"]
    candidates = []
    for k, v in state_dict.items():
        kl = k.lower()
        if any(kw in kl for kw in keywords):
            if hasattr(v, "shape") and len(v.shape) >= 1:
                candidates.append((k, v.shape[0]))
    if candidates:
        # 取最大的一类
        candidates.sort(key=lambda x: -x[1])
        return candidates[0][1]
    # 退而求其次：看所有 tensor 的最大最后一维
    max_dim = 0
    for v in state_dict.values():
        if hasattr(v, "shape") and len(v.shape) >= 2:
            max_dim = max(max_dim, v.shape[-1])
    return max_dim if max_dim > 0 else "未知"


def _infer_input_size(state_dict):
    """尝试从第一层卷积推断输入通道和尺寸（尺寸通常需外部指定）"""
    for k, v in state_dict.items():
        kl = k.lower()
        if "conv" in kl and "weight" in kl:
            # (out_ch, in_ch, kH, kW)
            if hasattr(v, "shape") and len(v.shape) == 4:
                in_ch = v.shape[1]
                return f"in_ch={in_ch}(需外部确认H×W)"
    return "未知(需外部确认)"


# ============================================================
# 2. 主流程
# ============================================================

def build_inventory(root):
    """
    扫描目录，返回三个 DataFrame：
        df_integrity  - 文件完整性报告
        df_metadata   - 模型元信息提取表
        df_classmap   - 类别映射对照表（占位，需人工填）
    """
    files = find_pt_files(root)

    integrity_rows = []
    metadata_rows = []
    classmap_rows = []

    # 期望的模型ID列表
    expected_ids = [f"m{i}" for i in range(20)]  # m0~m19

    # 建立 model_id -> file 映射
    found_ids = {}
    for f in files:
        # 从路径中提取 model_id，如 m3/best.pt -> m3
        parts = f.parts
        model_id = None
        for p in parts:
            if p.startswith("m") and p[1:].isdigit():
                model_id = p
                break
        if model_id is None:
            # 退而求其次：用父目录名
            model_id = f.parent.name
        found_ids.setdefault(model_id, []).append(f)

    for mid in expected_ids:
        if mid not in found_ids:
            # 缺失
            integrity_rows.append({
                "模型ID": mid,
                "文件名": "",
                "文件大小(MB)": "",
                "文件状态": "🔴 缺失",
                "torch.load结果": "文件不存在",
                "模型类型判定": "",
                "备注": "需向上家索取",
            })
            metadata_rows.append({
                "模型ID": mid,
                "场景说明": "",
                "框架": "",
                "格式": "缺失",
                "文件大小(MB)": "",
                "输入尺寸": "",
                "输出类别数": "",
                "类别列表": "",
                "置信度阈值": "",
                "预处理要求": "",
                "可转ONNX": "❌",
            })
            continue

        # 取该目录下第一个文件（如有多个取最大）
        candidates = found_ids[mid]
        filepath = max(candidates, key=lambda f: f.stat().st_size)

        size_mb = round(filepath.stat().st_size / (1024 * 1024), 2)
        info = inspect_model(filepath)

        # ---------- 完整性行 ----------
        if "正常" in info["load_status"]:
            status = "🟢 正常"
        elif "仅权重" in info["load_status"]:
            status = "🟡 仅权重"
        else:
            status = "🔴 失败"

        integrity_rows.append({
            "模型ID": mid,
            "文件名": str(filepath.relative_to(root)) if filepath.is_relative_to(root) else str(filepath),
            "文件大小(MB)": size_mb,
            "文件状态": status,
            "torch.load结果": info["load_status"],
            "模型类型判定": info["model_type"],
            "备注": info["notes"],
        })

        # ---------- 元信息行 ----------
        onnx_ok = "⚠️ 需代码" if "仅权重" in info["load_status"] else ("✅" if "正常" in info["load_status"] else "❌")

        metadata_rows.append({
            "模型ID": mid,
            "场景说明": "",  # 需人工填
            "框架": info["framework"],
            "格式": "PyTorch(.pt)",
            "文件大小(MB)": size_mb,
            "输入尺寸": info["input_size"],
            "输出类别数": info["num_classes"],
            "类别列表": str(info["class_names"])[:80],
            "置信度阈值": "",  # 需人工填
            "预处理要求": "",  # 需人工填
            "可转ONNX": onnx_ok,
        })

        # ---------- 类别映射占位 ----------
        class_names = info.get("class_names")
        if isinstance(class_names, (list, dict)):
            names = class_names if isinstance(class_names, list) else list(class_names.values())
            for idx, name in enumerate(names):
                classmap_rows.append({
                    "模型ID": mid,
                    "原始类别ID": idx,
                    "原始类别名": name,
                    "统一类别名": "",  # 人工填
                    "映射方向": "",    # 人工填
                    "是否需合并": "",  # 人工填
                    "备注": "",
                })
        else:
            classmap_rows.append({
                "模型ID": mid,
                "原始类别ID": "",
                "原始类别名": "",
                "统一类别名": "",
                "映射方向": "",
                "是否需合并": "",
                "备注": "需先确认类别数",
            })

    df_integrity = pd.DataFrame(integrity_rows)
    df_metadata = pd.DataFrame(metadata_rows)
    df_classmap = pd.DataFrame(classmap_rows)

    return df_integrity, df_metadata, df_classmap


# ============================================================
# 3. 写出 Excel（带样式）
# ============================================================

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(name="WenQuanYi Micro Hei", bold=True, color="FFFFFF", size=11)
BODY_FONT = Font(name="WenQuanYi Micro Hei", size=10)
THIN_BORDER = Border(
    left=Side(style="thin", color="BFBFBF"),
    right=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
    bottom=Side(style="thin", color="BFBFBF"),
)
ZEBRA_FILL = PatternFill("solid", fgColor="F2F2F2")


def _style_sheet(ws, start_row=2):
    """统一表头+斑马纹+边框+冻结"""
    # 表头
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER

    # 数据区
    for r_idx, row in enumerate(ws.iter_rows(min_row=start_row), start=start_row):
        for cell in row:
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if r_idx % 2 == 0:
                cell.fill = ZEBRA_FILL

    # 冻结首行
    ws.freeze_panes = "A2"


def write_excel(df_integrity, df_metadata, df_classmap, output_path):
    wb = Workbook()

    # ---- Sheet 1: 文件完整性报告 ----
    ws1 = wb.active
    ws1.title = "文件完整性报告"
    ws1.append([
        "序号", "模型ID", "文件名", "文件大小(MB)",
        "文件状态", "torch.load结果", "模型类型判定", "备注"
    ])
    for i, row in enumerate(df_integrity.itertuples(index=False), start=1):
        ws1.append([i] + list(row))

    # 状态着色
    status_col = 5
    for row in ws1.iter_rows(min_row=2, max_row=ws1.max_row, min_col=status_col, max_col=status_col):
        for cell in row:
            v = str(cell.value)
            if "🟢" in v or "正常" in v:
                cell.fill = PatternFill("solid", fgColor="C6EFCE")
            elif "🟡" in v or "仅权重" in v:
                cell.fill = PatternFill("solid", fgColor="FFEB9C")
            elif "🔴" in v or "失败" in v or "缺失" in v:
                cell.fill = PatternFill("solid", fgColor="FFC7CE")

    # 列宽
    widths = [6, 10, 32, 14, 14, 18, 22, 28]
    for i, w in enumerate(widths, start=1):
        ws1.column_dimensions[get_column_letter(i)].width = w

    # 汇总行
    total = len(df_integrity)
    ok = sum(1 for s in df_integrity["文件状态"] if "正常" in str(s))
    partial = sum(1 for s in df_integrity["文件状态"] if "仅权重" in str(s))
    fail = sum(1 for s in df_integrity["文件状态"] if "失败" in str(s) or "缺失" in str(s))
    ws1.append([])
    ws1.append(["汇总", f"总数={total}", f"正常={ok}", f"仅权重={partial}", f"失败/缺失={fail}"])
    ws1.append(["可转ONNX比例", f"{(ok / total * 100):.0f}%" if total else "N/A"])

    _style_sheet(ws1)

    # ---- Sheet 2: 模型元信息提取表 ----
    ws2 = wb.create_sheet("模型元信息提取表")
    ws2.append(list(df_metadata.columns))
    for row in df_metadata.itertuples(index=False):
        ws2.append(list(row))

    # 可转ONNX 列着色
    onnx_col = list(df_metadata.columns).index("可转ONNX") + 1
    for r in range(2, ws2.max_row + 1):
        cell = ws2.cell(row=r, column=onnx_col)
        v = str(cell.value)
        if "✅" in v:
            cell.fill = PatternFill("solid", fgColor="C6EFCE")
        elif "⚠️" in v:
            cell.fill = PatternFill("solid", fgColor="FFEB9C")
        elif "❌" in v:
            cell.fill = PatternFill("solid", fgColor="FFC7CE")

    widths2 = [10, 16, 10, 16, 14, 14, 22, 28, 14, 16, 12]
    for i, w in enumerate(widths2, start=1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    _style_sheet(ws2)

    # ---- Sheet 3: 类别映射对照表 ----
    ws3 = wb.create_sheet("类别映射对照表")
    ws3.append(list(df_classmap.columns))
    for row in df_classmap.itertuples(index=False):
        ws3.append(list(row))

    widths3 = [10, 12, 16, 18, 14, 12, 20]
    for i, w in enumerate(widths3, start=1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    _style_sheet(ws3)

    # ---- 保存 ----
    wb.save(output_path)
    print(f"[✅] 报告已保存: {output_path}")


# ============================================================
# 4. 入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="模型资产盘点工具")
    parser.add_argument("--root", required=True, help="模型根目录，包含 m0/ m1/ ... m19/ 子目录")
    parser.add_argument("--output", default="model_inventory.xlsx", help="输出 Excel 路径")
    args = parser.parse_args()

    if not os.path.isdir(args.root):
        print(f"[❌] 目录不存在: {args.root}")
        sys.exit(1)

    print(f"[🔍] 扫描目录: {args.root}")
    df1, df2, df3 = build_inventory(args.root)
    print(f"[📊] 共发现 {len(df1)} 个模型ID")

    write_excel(df1, df2, df3, args.output)

    # 控制台摘要
    print("\n========== 摘要 ==========")
    for row in df1.itertuples(index=False):
        print(f"  {row[1]:>4}  {row[4]:<10}  {row[5]:<20}  {row[3]}MB")
    print("===========================")


if __name__ == "__main__":
    main()
