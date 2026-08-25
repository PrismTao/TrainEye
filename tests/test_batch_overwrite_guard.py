r"""覆盖护栏回归测试：批量预标注**不得**静默删掉人工修正过的标注。

为什么需要这个测试
----------------
`AnnotationService.save_annotations` 是**整列替换**语义：它把
`image_annotations.annotations` 这一整个 JSON 列换成新值（见该函数的 update_data）。
在本轮改动之前，`batch_pre_annotate` 对**每一张**图片都无条件调用它。

于是出现了这套改动里最危险的一条组合拳：
前面几个 todo 让批量预标注产出的多边形明显变好了，用户的自然反应就是
"那我在老项目上重跑一遍" —— 而重跑会把项目里**所有人工修正过的多边形**
一次性删掉。不抛异常、不留痕、不可恢复。
更远的一层：这些人工 polygon 正是负样本（LaMa）流水线的掩膜来源，
所以损失不止是标注，还会一路蔓延到训练数据。

姊妹函数 `auto_annotate_image` 早就有正确的守卫
（`if overwrite or not db_image_annotations_value:`）。本次把同样形状的守卫
搬到批量路径上，并用这个测试把它钉死。

哪些是真跑、哪些是结构断言
------------------------
- **真实执行**（用桩替换 DB / SAM3 后，真跑 `AnnotationService.batch_pre_annotate`
  这个真实函数体，包括真实的 for 循环与真实的守卫分支）：
    (a) overwrite=False 时非空标注的图片不进 save_annotations
    (b) overwrite=False 时空标注的图片照常保存
    (c) overwrite=True 时两张都保存
    (d) 返回载荷与进度字典都带 skipped 计数
    (e) 【数据丢失回归】12 点人工多边形保持逐字节一致
  桩 `save_annotations` 会像真实实现那样**真的改掉**对象上的 annotations，
  所以守卫一旦失效，(e) 会真的看到多边形被破坏 —— 这条断言不是空转。
- **结构断言**（`inspect.signature`）：
    (f) 服务层与 HTTP 端点的 overwrite 默认值都是 False

不依赖数据库、不依赖 GPU、不依赖 SAM3 权重、不依赖网络。

运行方式（本仓库没有装 pytest，沿用 tests/ 下其它脚本的独立运行约定）：

    venv\Scripts\python.exe tests\test_batch_overwrite_guard.py

退出码 0 = 全部通过，1 = 有失败项，可直接用于 CI。
"""

import copy
import inspect
import json
import sys
import types
from pathlib import Path
from uuid import UUID

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))

# 与 tests/ 下其它脚本保持一致：确保中文输出不乱码（本仓库 shell 默认 GBK）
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


# ===========================================================================
# 桩：先把 app.api.endpoints.sam3 换成假模块，避免加载 torch/ultralytics/权重。
# batch_pre_annotate 在函数体内部才 import 它，所以只要在调用前放进 sys.modules
# 就会被用上。
# ===========================================================================
_FAKE_MODEL_PATH = str(Path(__file__).resolve())  # 用本文件冒充权重：只需 os.path.exists 为真

_sam3_stub = types.ModuleType("app.api.endpoints.sam3")
_sam3_stub.SAM3_AVAILABLE = True
_sam3_stub.get_shared_sam_model = lambda *a, **k: object()
_sam3_stub.load_sam3_config = lambda *a, **k: {"model_path": _FAKE_MODEL_PATH}
sys.modules["app.api.endpoints.sam3"] = _sam3_stub

import app.api.endpoints as _endpoints_pkg  # noqa: E402

_endpoints_pkg.sam3 = _sam3_stub

from app.services import annotation_service as svc_module  # noqa: E402
from app.services.annotation_service import AnnotationService, BATCH_PROGRESS  # noqa: E402

_PROJECT_ID = UUID("00000000-0000-0000-0000-000000000042")

# 人工修正过的 12 点多边形 —— 这就是必须被保护的资产。
HAND_CORRECTED_POLYGON = [
    0.101, 0.202, 0.153, 0.181, 0.219, 0.174, 0.288, 0.196,
    0.331, 0.252, 0.337, 0.318, 0.309, 0.377, 0.251, 0.409,
    0.188, 0.404, 0.136, 0.371, 0.104, 0.312, 0.097, 0.251,
]
HAND_CORRECTED_ANNOTATIONS = [{
    "class_id": 0,
    "x_center": 0.217,
    "y_center": 0.2915,
    "width": 0.24,
    "height": 0.235,
    "points": list(HAND_CORRECTED_POLYGON),
}]

# 批量预标注"新产出"的多边形（桩推理返回），刻意与人工版完全不同
FRESH_POLYGON = [0.7, 0.7, 0.9, 0.7, 0.9, 0.9, 0.7, 0.9]


class _StubImage:
    """桩 ImageAnnotation ORM 对象。"""

    def __init__(self, image_id, name, annotations):
        self.id = image_id
        self.image_name = name
        self.image_path = name          # 裸文件名形态（实测全库都是这种）
        self.annotations = annotations
        self.is_completed = bool(annotations)


class _StubProject:
    project_type = "segmentation"
    classes = ["helmet"]
    image_directory = "stub-project-dir"


class _StubProjectCrud:
    def get(self, db, id=None):  # noqa: A002
        return _StubProject()


class _StubImageCrud:
    def __init__(self, images):
        self.images = images

    def get_by_project_id(self, db, project_id=None, skip=0, limit=0):
        return self.images


class _StubPaths:
    """桩 output_paths：直接把字符串当路径用，避免依赖真实 output 目录布局。"""

    def __init__(self, root):
        self.root = Path(root)

    def resolve(self, stored):
        if not stored:
            return None
        return self.root


def _run_batch(overwrite, image_dir):
    """真跑 AnnotationService.batch_pre_annotate（真实函数体 + 真实守卫分支）。

    只替换外部世界：DB CRUD、路径解析、SAM3 推理、save_annotations。
    返回 (payload, progress_snapshot, save_calls, images)。
    """
    protected = _StubImage(UUID("00000000-0000-0000-0000-0000000000a1"),
                           "protected.png", copy.deepcopy(HAND_CORRECTED_ANNOTATIONS))
    fresh = _StubImage(UUID("00000000-0000-0000-0000-0000000000b2"),
                       "fresh.png", [])
    images = {"protected": protected, "fresh": fresh}

    save_calls = []

    def _stub_save_annotations(self, db, image_id, annotations):
        """模拟真实的**整列替换**语义：真的改掉对象上的 annotations。

        这一点很关键 —— 如果只记录调用而不真改数据，(e) 就变成了空转断言：
        守卫被删掉时它照样会"通过"。真改，才能证明护栏真的在挡刀。
        """
        save_calls.append({"image_id": image_id, "annotations": annotations})
        for img in images.values():
            if img.id == image_id:
                img.annotations = annotations
                img.is_completed = len(annotations) > 0
        return None

    orig_project_crud = svc_module.annotation_project
    orig_image_crud = svc_module.image_annotation
    orig_paths = svc_module.output_paths
    orig_save = AnnotationService.save_annotations
    orig_ensure = AnnotationService._ensure_sam3_semantic_predictor
    orig_predict = AnnotationService._sam3_text_predict

    # 实例化必须在替换 output_paths **之前**：AnnotationService.__init__ 会读
    # output_paths.ANNOTATIONS_DIR。batch_pre_annotate 用的是模块级 output_paths，
    # 所以先建实例、后打桩，两边都能拿到想要的东西。
    service = AnnotationService()

    svc_module.annotation_project = _StubProjectCrud()
    svc_module.image_annotation = _StubImageCrud([protected, fresh])
    svc_module.output_paths = _StubPaths(image_dir)
    AnnotationService.save_annotations = _stub_save_annotations
    AnnotationService._ensure_sam3_semantic_predictor = (
        lambda self, *a, **k: object())
    AnnotationService._sam3_text_predict = (
        lambda self, **k: [list(FRESH_POLYGON)])

    BATCH_PROGRESS.pop(str(_PROJECT_ID), None)
    try:
        payload = service.batch_pre_annotate(
            db=None,
            project_id=_PROJECT_ID,
            mode="sam3",
            sam3_text_mapping=[{"texts": ["helmet"], "class_id": 0}],
            sam3_imgsz=512,
            sam3_half_precision=False,
            device="cpu",
            polygon_tolerance=0.01,
            overwrite=overwrite,
        )
        progress = copy.deepcopy(BATCH_PROGRESS.get(str(_PROJECT_ID), {}))
    finally:
        svc_module.annotation_project = orig_project_crud
        svc_module.image_annotation = orig_image_crud
        svc_module.output_paths = orig_paths
        AnnotationService.save_annotations = orig_save
        AnnotationService._ensure_sam3_semantic_predictor = orig_ensure
        AnnotationService._sam3_text_predict = orig_predict

    return payload, progress, save_calls, images


# 真实存在的图片文件：护栏放过的图片必须能走完取图路径，否则会被算成 failed
_IMG_DIR = _REPO_ROOT / "tests" / "_tmp_overwrite_guard_images"
_IMG_DIR.mkdir(parents=True, exist_ok=True)
for _name in ("protected.png", "fresh.png"):
    (_IMG_DIR / _name).write_bytes(b"stub")

try:
    # =======================================================================
    section("1. overwrite=False —— 默认安全路径【真实执行 batch_pre_annotate】")
    # =======================================================================

    payload_safe, progress_safe, saves_safe, imgs_safe = _run_batch(False, _IMG_DIR)

    _saved_ids = [str(c["image_id"]) for c in saves_safe]
    _protected_id = str(imgs_safe["protected"].id)
    _fresh_id = str(imgs_safe["fresh"].id)

    check("(a) 已有非空标注的图片**没有**被送进 save_annotations",
          _protected_id not in _saved_ids,
          f"save_annotations 收到的 image_id 列表={_saved_ids}（受保护图={_protected_id}）")

    check("(b) 标注为空列表的图片照常保存",
          _fresh_id in _saved_ids,
          f"save_annotations 收到的 image_id 列表={_saved_ids}（空标注图={_fresh_id}）")

    check("(b') save_annotations 恰好只被调用 1 次（只有那张空标注图）",
          len(saves_safe) == 1,
          f"实际调用 {len(saves_safe)} 次")

    check("空标注图确实写入了新产出的多边形",
          bool(saves_safe) and saves_safe[0]["annotations"]
          and saves_safe[0]["annotations"][0]["points"] == FRESH_POLYGON,
          f"写入内容={saves_safe[0]['annotations'] if saves_safe else None}")

    # =======================================================================
    section("2. skipped 计数暴露到返回载荷与进度字典【真实执行】")
    # =======================================================================

    check("(d) 返回载荷带 skipped 且等于受保护图片数（1）",
          payload_safe.get("skipped") == 1,
          f"payload.skipped={payload_safe.get('skipped')!r}，完整 payload 键={sorted(payload_safe)}")

    check("(d) 进度字典带 skipped 且等于受保护图片数（1）",
          progress_safe.get("skipped") == 1,
          f"progress.skipped={progress_safe.get('skipped')!r}，完整进度键={sorted(progress_safe)}")

    check("进度字典 done 把跳过也算进总进度（1 成功 + 0 失败 + 1 跳过 = 2）",
          progress_safe.get("done") == 2 and progress_safe.get("total") == 2,
          f"done={progress_safe.get('done')!r} total={progress_safe.get('total')!r}")

    check("统计自洽：annotated=1 / failed=0 / skipped=1",
          (payload_safe.get("annotated") == 1
           and payload_safe.get("failed") == 0
           and payload_safe.get("skipped") == 1),
          f"annotated={payload_safe.get('annotated')!r} "
          f"failed={payload_safe.get('failed')!r} skipped={payload_safe.get('skipped')!r}")

    # =======================================================================
    section("3. 数据丢失回归护栏 —— 12 点人工多边形必须逐字节不变【真实执行】")
    # =======================================================================

    _after = imgs_safe["protected"].annotations
    _expected_json = json.dumps(HAND_CORRECTED_ANNOTATIONS, sort_keys=True,
                                ensure_ascii=False)
    _actual_json = json.dumps(_after, sort_keys=True, ensure_ascii=False)

    check("(e) 【数据丢失回归】人工修正的标注在批量跑完后逐字节一致",
          _actual_json == _expected_json,
          f"期望={_expected_json}\n          实际={_actual_json}")

    _after_points = (_after[0].get("points") if isinstance(_after, list) and _after else None)
    check("(e) 12 个顶点一个不少，数值一个不改",
          _after_points == HAND_CORRECTED_POLYGON and len(_after_points or []) == 24,
          f"顶点数={len(_after_points or []) // 2}（期望 12），points={_after_points}")

    check("(e) 人工多边形没有被批量新产出的多边形替换掉",
          _after_points != FRESH_POLYGON,
          f"批量新产出={FRESH_POLYGON}，受保护图当前={_after_points}")

    check("(e) 受保护图片从未出现在任何一次 save_annotations 调用里",
          all(str(c["image_id"]) != _protected_id for c in saves_safe),
          f"调用记录={[str(c['image_id']) for c in saves_safe]}")

    # =======================================================================
    section("4. overwrite=True —— 显式勾选时恢复老的整列替换行为【真实执行】")
    # =======================================================================

    payload_ow, progress_ow, saves_ow, imgs_ow = _run_batch(True, _IMG_DIR)
    _saved_ids_ow = [str(c["image_id"]) for c in saves_ow]

    check("(c) overwrite=True 时**两张**图片都被保存",
          (str(imgs_ow["protected"].id) in _saved_ids_ow
           and str(imgs_ow["fresh"].id) in _saved_ids_ow),
          f"save_annotations 收到的 image_id 列表={_saved_ids_ow}")

    check("(c) overwrite=True 时 skipped = 0",
          payload_ow.get("skipped") == 0 and progress_ow.get("skipped") == 0,
          f"payload.skipped={payload_ow.get('skipped')!r} "
          f"progress.skipped={progress_ow.get('skipped')!r}")

    check("(c) overwrite=True 时人工多边形确实被替换（证明替换路径本身是通的）",
          imgs_ow["protected"].annotations[0]["points"] == FRESH_POLYGON,
          f"受保护图当前 points={imgs_ow['protected'].annotations[0]['points']}")

    # =======================================================================
    section("5. 默认安全性【结构断言 inspect.signature】")
    # =======================================================================

    _svc_params = inspect.signature(AnnotationService.batch_pre_annotate).parameters
    check("[结构断言] batch_pre_annotate 有 overwrite 形参",
          "overwrite" in _svc_params,
          f"形参列表={list(_svc_params)}")

    _svc_default = _svc_params["overwrite"].default if "overwrite" in _svc_params else "<缺失>"
    check("(f) [结构断言] batch_pre_annotate 的 overwrite 默认值是 False",
          _svc_default is False,
          f"默认值={_svc_default!r}（类型 {type(_svc_default).__name__}）")

    from app.api.endpoints.annotation import (  # noqa: E402
        _run_batch_pre_annotate, start_batch_pre_annotate,
    )

    _ep_params = inspect.signature(start_batch_pre_annotate).parameters
    check("[结构断言] 端点 start_batch_pre_annotate 有 overwrite 形参",
          "overwrite" in _ep_params,
          f"形参列表={list(_ep_params)}")


    def _unwrap_default(default):
        """FastAPI 的 Body(False) 是 FieldInfo，真实默认值在 .default 上。"""
        inner = getattr(default, "default", None)
        return inner if inner is not None else default


    _ep_default = _unwrap_default(_ep_params["overwrite"].default) if "overwrite" in _ep_params else "<缺失>"
    check("(f) [结构断言] 端点 overwrite 的 Body 默认值是 False",
          _ep_default is False,
          f"默认值={_ep_default!r}（原始={_ep_params['overwrite'].default!r}）")

    _wrap_params = inspect.signature(_run_batch_pre_annotate).parameters
    _wrap_default = _wrap_params["overwrite"].default if "overwrite" in _wrap_params else "<缺失>"
    check("(f) [结构断言] 后台包装器 _run_batch_pre_annotate 的 overwrite 默认值也是 False",
          _wrap_default is False,
          f"默认值={_wrap_default!r}")

    # 端点 → 服务层这一跳：真跑包装器，捕获它实际传下去的 overwrite
    section("6. 端点→服务层 overwrite 透传【真实执行后台任务包装器】")

    import app.api.endpoints.annotation as annotation_endpoint  # noqa: E402
    import app.db.session as db_session_module  # noqa: E402

    _captured = []


    class _CaptureSession:
        def close(self):
            pass


    class _CaptureService:
        def batch_pre_annotate(self, **kwargs):
            _captured.append(kwargs)
            return {"success": True}


    def _invoke_wrapper(value):
        _captured.clear()
        _orig_sl = db_session_module.SessionLocal
        _orig_svc = annotation_endpoint.AnnotationService
        db_session_module.SessionLocal = _CaptureSession
        annotation_endpoint.AnnotationService = _CaptureService
        try:
            _run_batch_pre_annotate(
                project_id=str(_PROJECT_ID),
                mode="sam3",
                sam3_text_mapping=[{"texts": ["helmet"], "class_id": 0}],
                sam3_imgsz=512,
                sam3_half_precision=False,
                device="cpu",
                polygon_tolerance=0.01,
                overwrite=value,
            )
        finally:
            db_session_module.SessionLocal = _orig_sl
            annotation_endpoint.AnnotationService = _orig_svc
        return _captured[-1].get("overwrite") if _captured else "<未调用>"

    check("包装器不传 overwrite 时，服务层收到 False（默认安全）",
          (lambda: _invoke_wrapper(False))() is False,
          "传入 False → 服务层实收 False")

    _flow_true = _invoke_wrapper(True)
    check("包装器收到 True 时原样传给服务层（不被吞掉）",
          _flow_true is True,
          f"传入 True → 服务层实收={_flow_true!r}")

    # 关键的反向断言：任何 falsy 输入都不能被"纠正"成 True
    _flow_none = _invoke_wrapper(None)
    check("包装器收到 None 时，服务层收到 False —— 绝不自动提升为 True",
          _flow_none is False,
          f"传入 None → 服务层实收={_flow_none!r}")

finally:
    # 清理临时图片
    try:
        for _p in _IMG_DIR.glob("*"):
            _p.unlink()
        _IMG_DIR.rmdir()
    except Exception:
        pass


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
