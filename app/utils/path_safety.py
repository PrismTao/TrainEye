"""路径安全工具：防止路径穿越与任意文件访问。"""
import os
from pathlib import Path
from typing import Iterable, Optional

from app.core.config import settings


class UnsafePathError(ValueError):
    """请求的路径超出允许范围。"""


def safe_filename(filename: str) -> str:
    """返回不含目录分量的文件名，拒绝穿越尝试。"""
    name = os.path.basename(filename.replace("\\", "/"))
    if not name or name in {".", ".."}:
        raise UnsafePathError("非法的文件名")
    return name


def resolve_within(base: Path, *parts: str) -> Path:
    """在 base 目录内解析路径，越界时抛出 UnsafePathError。"""
    base_resolved = Path(base).resolve()
    candidate = base_resolved.joinpath(*parts).resolve()
    if candidate != base_resolved and base_resolved not in candidate.parents:
        raise UnsafePathError("路径超出允许的目录范围")
    return candidate


def resolve_allowed_path(path: str, allowed_roots: Optional[Iterable[Path]] = None) -> Path:
    """解析用户提供的绝对路径，要求其位于白名单目录之内。

    白名单默认为 settings.data_roots（静态数据目录 + EXTERNAL_DATA_ROOTS 配置）。
    """
    roots = [Path(root).resolve() for root in (allowed_roots or settings.data_roots)]
    candidate = Path(path).expanduser().resolve()
    for root in roots:
        if candidate == root or root in candidate.parents:
            return candidate
    raise UnsafePathError("路径不在允许的数据目录白名单内")
