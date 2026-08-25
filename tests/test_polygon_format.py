r"""polygon points 形状契约回归测试：把「扁平/嵌套两种形状都能命中、都能拖动」钉死。

为什么需要这个测试
----------------
`annotations` JSON 列里同时存在两种合法的 points 形状：

    扁平（FLAT）    [x1,y1,x2,y2,...]      —— 批量预标注路径写入（annotation_service.py）
    嵌套（NESTED）  [[x,y],[x,y],...]      —— 交互式 SAM3 工具写入（sam3-tool.js）

标注器的**渲染**路径两种都认，但历史上**命中测试与拖动**只按嵌套索引
（`points[i][0]`）。扁平数据的 `points[i]` 是数字，`points[i][0]` 是 `undefined`，
射线法整轮拿 NaN 比较 → 永远 false。症状是「看得见、点不中、拖不动」，
而且**不抛异常**，纯静默失效 —— 正是最难被人工发现的那一类。

修复采用 Option A：**在标注器读取时归一化形状**，让命中/拖动同时接受两种形状。
选它而不选「让批量路径改写嵌套」（Option B）的理由是：Option A 能顺带修好
**数据库里已经存在的全部历史扁平记录**，而 Option B 只对今后新建的记录生效。

测试策略：(a) 真跑 JS
--------------------
本测试**不是**把 JS 逻辑在 Python 里重写一遍对着比，而是：

    1. 从 `app/static/js/annotation.js` 里按 `@polygon-format:helper` 哨兵注释
       截出**真实出货的** helper 源码；
    2. 从同一文件里按 `isPointInPolygon(` 花括号配平截出**真实出货的**命中测试方法体；
    3. 从 `moveSelectedAnnotation` 里截出**真实出货的**分割拖动分支；
    4. 拼成一个临时 .js，交给 `node` 执行，断言 JSON 结果。

所以下面所有行为断言跑的都是**真实 shipped 代码**，不是它的 Python 复刻。
node 缺失时本测试直接判失败（不静默降级成源码文本检查），以免"绿灯"名不副实。

运行方式（本仓库没有装 pytest，沿用 tests/ 下其它脚本的独立运行约定）：

    venv\Scripts\python.exe tests\test_polygon_format.py

退出码 0 = 全部通过，1 = 有失败项，可直接用于 CI。

本测试**不依赖**数据库、GPU、网络、浏览器，只依赖 node 与两个 js 源文件。
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# 与 tests/ 下其它脚本保持一致：确保中文输出不乱码
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

_results = []


def check(name, ok, detail=""):
    _results.append((name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"\n          {detail}" if detail else ""))


def section(title):
    print("\n" + "=" * 76)
    print(title)
    print("=" * 76)


ANNOTATION_JS = ROOT / "app" / "static" / "js" / "annotation.js"
SEGMENTATION_JS = ROOT / "app" / "static" / "js" / "segmentation-tool.js"

ANNOTATION_SRC = ANNOTATION_JS.read_text(encoding="utf-8", errors="replace")
SEGMENTATION_SRC = SEGMENTATION_JS.read_text(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# 源码切片：把真实出货代码抠出来给 node 跑
# ---------------------------------------------------------------------------
HELPER_START = "/* @polygon-format:helper:start */"
HELPER_END = "/* @polygon-format:helper:end */"


def extract_helper(src):
    """按哨兵注释截出 helper 的 IIFE 源码（真实出货代码，不做任何改写）。"""
    i = src.find(HELPER_START)
    j = src.find(HELPER_END)
    if i < 0 or j < 0 or j <= i:
        return None
    return src[i + len(HELPER_START):j]


def extract_braced_block(src, header_pattern):
    """从 `header_pattern` 匹配处起，用花括号配平截出一整个方法体（含签名）。

    刻意做得笨而可靠：只在花括号上配平，不解析字符串/正则字面量 ——
    被截取的这几个方法体里都没有含花括号的字符串，够用且不会误判。
    """
    m = re.search(header_pattern, src)
    if not m:
        return None
    start = m.start()
    brace = src.find("{", m.end() - 1)
    if brace < 0:
        return None
    depth = 0
    for k in range(brace, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[start:k + 1]
    return None


HELPER_SRC = extract_helper(ANNOTATION_SRC)
HIT_SRC = extract_braced_block(ANNOTATION_SRC, r"\n\s*isPointInPolygon\s*\(x,\s*y,\s*points\)\s*\{")
MOVE_SRC = extract_braced_block(ANNOTATION_SRC, r"\n\s*moveSelectedAnnotation\s*\([^)]*\)\s*\{")

print(__doc__.strip().splitlines()[0])
print("\n测试策略：(a) 通过 node 执行从源文件抠出的真实 shipped 代码（非 Python 复刻）")

# node 可用性：不可用直接判失败，绝不静默降级
try:
    _nv = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=60)
    NODE_VERSION = (_nv.stdout or _nv.stderr).strip()
    NODE_OK = _nv.returncode == 0
except Exception as exc:  # noqa: BLE001
    NODE_VERSION = f"<不可用: {exc}>"
    NODE_OK = False

print(f"node 版本：{NODE_VERSION}")
print(f"被测源文件：{ANNOTATION_JS.relative_to(ROOT)} / {SEGMENTATION_JS.relative_to(ROOT)}")

section("0. 前置条件：node 可用，且三段真实源码都能被切出来")
check("node 可执行", NODE_OK, f"node --version -> {NODE_VERSION}")
check("helper 源码可从 annotation.js 切出",
      bool(HELPER_SRC),
      f"哨兵 {HELPER_START} .. {HELPER_END}；截取 {len(HELPER_SRC or '')} 字符")
check("isPointInPolygon 方法体可从 annotation.js 切出",
      bool(HIT_SRC), f"截取 {len(HIT_SRC or '')} 字符")
check("moveSelectedAnnotation 方法体可从 annotation.js 切出",
      bool(MOVE_SRC), f"截取 {len(MOVE_SRC or '')} 字符")

if not (NODE_OK and HELPER_SRC and HIT_SRC and MOVE_SRC):
    print("\n前置条件不满足，无法执行真实 JS，直接判失败（不降级为源码文本检查）。")
    print("=" * 76)
    passed = sum(1 for _, ok, _ in _results if ok)
    print(f"结果: {passed}/{len(_results)} 通过，{len(_results) - passed} 项失败")
    sys.exit(1)


# ---------------------------------------------------------------------------
# 构造 node 驱动脚本：把真实代码套进一个最小宿主里跑
# ---------------------------------------------------------------------------
CASES = {
    "flat3": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    "nested3": [[0.1, 0.2], [0.3, 0.4], [0.5, 0.6]],
    "flat_tri": [0.0, 0.0, 1.0, 0.0, 0.0, 1.0],
    "nested_tri": [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]],
    "abs_tri": [640.0, 360.0, 1200.0, 360.0, 640.0, 700.0],
    "bad_odd": [0.1, 0.2, 0.3],
    "bad_missing_y": [[0.1]],
    "bad_null": None,
    "bad_strings": ["a", "b"],
}

DRIVER = """
'use strict';
// 最小宿主：helper 是浏览器脚本，需要一个 window 全局
global.window = global;

// ---- 以下为从 annotation.js 原样截取的真实出货代码 ----
%(helper)s
// ---- helper 截取结束 ----

// 把真实的 isPointInPolygon / moveSelectedAnnotation 方法体挂到一个壳类上，
// 保证跑的是文件里那份实现，而不是测试里另写的一份。
class Harness {
%(hit)s
%(move)s
}

const CASES = %(cases)s;
const N = window.AnnotationPolygon.normalizePolygonPoints;
const h = new Harness();
const out = { errors: [] };

function guard(label, fn) {
    // 任何抛异常都记录下来 —— helper 的契约是「绝不抛」
    try { return { ok: true, value: fn() }; }
    catch (e) { out.errors.push(label + ': ' + (e && e.message ? e.message : String(e))); return { ok: false, value: null }; }
}

// 1) 形状归一化：扁平与嵌套必须得到同一个内部表示
out.norm_flat3   = guard('norm_flat3',   () => N(CASES.flat3)).value;
out.norm_nested3 = guard('norm_nested3', () => N(CASES.nested3)).value;

// 2) 命中测试：三角形，内点必中、外点必不中，两种形状结果必须一致
//    三角形 (0,0)-(1,0)-(0,1)：内点 (0.2,0.2)，外点 (0.9,0.9)
out.hit = {};
[['flat', 'flat_tri'], ['nested', 'nested_tri']].forEach(([tag, key]) => {
    out.hit[tag + '_inside']  = guard('hit_' + tag + '_in',  () => h.isPointInPolygon(0.2, 0.2, CASES[key])).value;
    out.hit[tag + '_outside'] = guard('hit_' + tag + '_out', () => h.isPointInPolygon(0.9, 0.9, CASES[key])).value;
});

// 3) 畸形输入：不得抛异常，不得产出 NaN
out.malformed = {};
['bad_odd', 'bad_missing_y', 'bad_null', 'bad_strings'].forEach(key => {
    const r = guard('norm_' + key, () => N(CASES[key]));
    out.malformed[key] = { threw: !r.ok, result: r.value };
});
// undefined 单独测（JSON 里表达不了）
{
    const r = guard('norm_undefined', () => N(undefined));
    out.malformed['bad_undefined'] = { threw: !r.ok, result: r.value };
}
// 畸形输入同样不许让命中测试抛异常
out.malformed_hit = {};
['bad_odd', 'bad_missing_y', 'bad_null', 'bad_strings'].forEach(key => {
    const r = guard('hit_' + key, () => h.isPointInPolygon(0.2, 0.2, CASES[key]));
    out.malformed_hit[key] = { threw: !r.ok, result: r.value };
});

// 4) 量级保持：绝对像素坐标不得被 helper 缩放
out.norm_abs = guard('norm_abs', () => N(CASES.abs_tri)).value;

// 5) 拖动持久化：对**扁平**标注施加位移后，存储里的坐标必须真的变了
function mkAnn(points) {
    // 模拟标注器内部的分割标注对象（画布绝对坐标）
    return { class_id: 0, points: JSON.parse(JSON.stringify(points)), x: 100, y: 100, width: 60, height: 40 };
}
out.drag = {};
[['flat', [100, 100, 160, 100, 160, 140]], ['nested', [[100, 100], [160, 100], [160, 140]]]].forEach(([tag, pts]) => {
    const ann = mkAnn(pts);
    const tool = new Harness();
    tool.selectedAnnotation = ann;
    tool.dragStartX = 0;
    tool.dragStartY = 0;
    // 这两个是标注器里的副作用方法，壳里给成空实现，只观察 points 是否被改写
    tool.updateAnnotationList = () => {};
    tool.throttledRedraw = () => {};
    const before = JSON.parse(JSON.stringify(ann.points));
    guard('drag_' + tag, () => tool.moveSelectedAnnotation(7, 11));
    out.drag[tag] = {
        before: before,
        after: ann.points,
        normalized_after: N(ann.points),
        x: ann.x,
        y: ann.y
    };
});

process.stdout.write(JSON.stringify(out));
""" % {
    "helper": HELPER_SRC,
    "hit": HIT_SRC,
    "move": MOVE_SRC,
    "cases": json.dumps(CASES),
}

with tempfile.TemporaryDirectory() as td:
    driver_path = Path(td) / "polygon_format_driver.js"
    driver_path.write_text(DRIVER, encoding="utf-8")
    proc = subprocess.run(
        ["node", str(driver_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )

section("1. node 驱动脚本执行成功（跑的是真实 shipped 代码）")
if proc.returncode != 0:
    check("node 执行退出码 0", False,
          f"退出码={proc.returncode}\n          stderr={proc.stderr.strip()[:1200]}")
    print("=" * 76)
    passed = sum(1 for _, ok, _ in _results if ok)
    print(f"结果: {passed}/{len(_results)} 通过，{len(_results) - passed} 项失败")
    sys.exit(1)

try:
    R = json.loads(proc.stdout)
except Exception as exc:  # noqa: BLE001
    check("node 输出可解析为 JSON", False, f"{exc}; stdout={proc.stdout[:600]}")
    print("=" * 76)
    sys.exit(1)

check("node 执行退出码 0 且输出可解析", True, f"stdout {len(proc.stdout)} 字节")


def has_nan(obj):
    """递归查 NaN / null 坐标。JSON 里 NaN 会被序列化成 null，所以两者一起查。"""
    if obj is None:
        return True
    if isinstance(obj, list):
        return any(has_nan(v) for v in obj)
    if isinstance(obj, float):
        return obj != obj
    return False


# ---------------------------------------------------------------------------
section("2. 形状归一化：扁平与嵌套必须得到完全相同的内部表示")
check("flat [0.1..0.6] 与 nested [[0.1,0.2],...] 归一化结果相同",
      R["norm_flat3"] == R["norm_nested3"] == [[0.1, 0.2], [0.3, 0.4], [0.5, 0.6]],
      f"flat -> {R['norm_flat3']}；nested -> {R['norm_nested3']}")

# ---------------------------------------------------------------------------
section("3. 命中测试：3 点多边形在两种形状下都要「内点命中、外点不中」")
hit = R["hit"]
check("扁平格式：内点 (0.2,0.2) 命中、外点 (0.9,0.9) 不中",
      hit["flat_inside"] is True and hit["flat_outside"] is False,
      f"inside={hit['flat_inside']}, outside={hit['flat_outside']}（这条就是「批量 polygon 点不中」的直接回归）")
check("嵌套格式：内点命中、外点不中（不得因兼容扁平而回退）",
      hit["nested_inside"] is True and hit["nested_outside"] is False,
      f"inside={hit['nested_inside']}, outside={hit['nested_outside']}")
check("两种形状命中结果完全一致",
      hit["flat_inside"] == hit["nested_inside"] and hit["flat_outside"] == hit["nested_outside"],
      f"flat=({hit['flat_inside']},{hit['flat_outside']}) nested=({hit['nested_inside']},{hit['nested_outside']})")

# ---------------------------------------------------------------------------
section("4. 畸形输入：不抛异常、不产出 NaN、统一返回空")
mal = R["malformed"]
threw = [k for k, v in mal.items() if v["threw"]]
non_empty = {k: v["result"] for k, v in mal.items() if v["result"] != []}
check("奇数扁平/缺 y 嵌套/null/undefined/非数字 —— 全部不抛异常",
      not threw,
      f"抛异常的用例：{threw or '无'}；node 侧记录的异常：{R['errors'] or '无'}")
check("上述畸形输入全部归一化为空数组（不产出半个多边形）",
      not non_empty,
      f"非空返回：{non_empty or '无'}")
check("畸形输入的返回值中不含 NaN / null 坐标",
      not any(has_nan(v["result"]) for v in mal.values() if v["result"] != []),
      "空数组天然无 NaN；此项防止将来改成「尽力凑合」时漏掉 NaN")

mal_hit = R["malformed_hit"]
hit_threw = [k for k, v in mal_hit.items() if v["threw"]]
hit_true = {k: v["result"] for k, v in mal_hit.items() if v["result"] is True}
check("畸形输入喂给 isPointInPolygon 也不抛异常、且判定为不命中",
      not hit_threw and not hit_true,
      f"抛异常={hit_threw or '无'}；误判命中={hit_true or '无'}")

# ---------------------------------------------------------------------------
section("5. 量级保持：绝对像素坐标不得被 helper 静默缩放")
# 本代码库里归一化(0~1)与画布绝对像素两种量级都真实存在，靠 `值 > 1` 启发式区分；
# helper 一旦顺手做缩放，那个启发式会被彻底破坏，且不抛异常。
check("绝对像素 [640,360,1200,360,640,700] 数值原样保留",
      R["norm_abs"] == [[640.0, 360.0], [1200.0, 360.0], [640.0, 700.0]],
      f"归一化结果 -> {R['norm_abs']}（若出现 0.5/0.28 之类即为被缩放）")

# ---------------------------------------------------------------------------
section("6. 拖动持久化：扁平标注施加位移后，存储里的坐标必须真的变了")
# 这是本次改动最容易静默失效的地方：helper 返回副本，若沿用旧的原地写法
# （`p[0] += dx`），改动只落在副本上，拖动看似发生实则没保存。
drag = R["drag"]
for tag, expect_first in (("flat", [107, 111]), ("nested", [107, 111])):
    d = drag[tag]
    after_norm = d["normalized_after"]
    changed = after_norm and after_norm[0] == expect_first
    all_shifted = after_norm and all(
        abs(p[0] - b[0] - 7) < 1e-9 and abs(p[1] - b[1] - 11) < 1e-9
        for p, b in zip(after_norm, __import__("json").loads(json.dumps(
            d["before"] if isinstance(d["before"][0], list)
            else [[d["before"][i], d["before"][i + 1]] for i in range(0, len(d["before"]), 2)]
        )))
    )
    check(f"{tag} 格式：delta(+7,+11) 后每个顶点都真的位移了（不是静默 no-op）",
          bool(changed) and bool(all_shifted) and d["x"] == 107 and d["y"] == 111,
          f"before={d['before']} -> after={d['after']}, bbox=({d['x']},{d['y']})")

check("拖动后不产出 NaN 坐标",
      not has_nan(drag["flat"]["normalized_after"]) and not has_nan(drag["nested"]["normalized_after"]),
      f"flat={drag['flat']['normalized_after']}")

# ---------------------------------------------------------------------------
section("7. 源码守卫：决策记录存在，且 helper 只定义一份（未被复制粘贴）")
decision_hits = ANNOTATION_SRC.count("POLYGON FORMAT DECISION")
check("annotation.js 含 POLYGON FORMAT DECISION 决策记录",
      decision_hits >= 1,
      f"命中 {decision_hits} 处")

def_count_ann = len(re.findall(r"function\s+normalizePolygonPoints\s*\(", ANNOTATION_SRC))
def_count_seg = len(re.findall(r"function\s+normalizePolygonPoints\s*\(", SEGMENTATION_SRC))
check("normalizePolygonPoints 的函数定义在两个文件里合计恰好 1 处",
      def_count_ann == 1 and def_count_seg == 0,
      f"annotation.js={def_count_ann} 处, segmentation-tool.js={def_count_seg} 处（>1 即为复制粘贴）")

# segmentation-tool.js 必须是「复用全局」而不是自带一份实现
check("segmentation-tool.js 通过全局命名空间 AnnotationPolygon 复用 helper",
      "AnnotationPolygon" in SEGMENTATION_SRC and "normalizePolygonPoints" in SEGMENTATION_SRC,
      "命中 AnnotationPolygon.normalizePolygonPoints 复用点")

# 关键调用点必须真的走了归一化，防止将来有人「顺手」改回裸索引
guards = [
    ("annotation.js isPointInPolygon 走归一化",
     "normalizePolygonPoints(points)" in (HIT_SRC or "")),
    ("annotation.js 拖动分支整体回写 ann.points",
     "ann.points = moved" in (MOVE_SRC or "")),
    ("segmentation-tool.js updateBoundingBox 走归一化",
     bool(re.search(r"updateBoundingBox\(annotation\)\s*\{(?:.|\n){0,400}?normalizePoints\(", SEGMENTATION_SRC))),
    ("segmentation-tool.js isPointClicked 走归一化",
     bool(re.search(r"isPointClicked\(segment[^)]*\)\s*\{(?:.|\n){0,400}?normalizePoints\(", SEGMENTATION_SRC))),
]
for name, ok in guards:
    check(name, ok, "" if ok else "关键调用点未见归一化，改动可能被回退")

# ---------------------------------------------------------------------------
print("\n" + "=" * 76)
passed = sum(1 for _, ok, _ in _results if ok)
failed = len(_results) - passed
print(f"结果: {passed}/{len(_results)} 通过" + (f"，{failed} 项失败" if failed else "，全部通过"))
print("=" * 76)

if failed:
    print("\n失败明细：")
    for name, ok, detail in _results:
        if not ok:
            print(f"  - {name}\n      {detail}")

sys.exit(1 if failed else 0)
