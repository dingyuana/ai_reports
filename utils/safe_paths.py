"""路径安全工具。

所有来自请求的目录名/文件名在拼接前都必须经过本模块校验，禁止绝对路径、
``..`` 穿越、盘符和 NUL 字节，确保最终路径始终位于允许的根目录内。
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Iterable

from fastapi import HTTPException


def _bad_path() -> HTTPException:
    return HTTPException(status_code=400, detail="非法路径")


def _normalise_part(part: str) -> str:
    value = str(part).replace("\\", "/")
    if not value or "\x00" in value:
        raise _bad_path()
    if re.match(r"^[A-Za-z]:", value):
        raise _bad_path()
    pure = PurePosixPath(value)
    if pure.is_absolute():
        raise _bad_path()
    if any(segment == ".." for segment in pure.parts):
        raise _bad_path()
    return value


def safe_join(base: str | Path, *parts: str | Path, must_exist: bool = False) -> Path:
    """把 ``parts`` 安全地拼到 ``base`` 下并返回解析后的路径。

    允许 ``parts`` 中包含子目录（例如 ``dir/sub/file.pdf``），但任何绝对路径
    或 ``..`` 都会被拒绝。``must_exist`` 为 True 时路径不存在会抛 404。
    """
    base_path = Path(base).resolve()
    relative_parts = [_normalise_part(str(part)) for part in parts if str(part) != ""]
    target = base_path.joinpath(*relative_parts).resolve()

    if target != base_path and base_path not in target.parents:
        raise _bad_path()

    if must_exist and not target.exists():
        raise HTTPException(status_code=404, detail="路径不存在")
    return target


def safe_child(
    base: str | Path,
    name: str,
    *,
    must_exist: bool = False,
    want_dir: bool = False,
    want_file: bool = False,
) -> Path:
    """校验单层目录名/文件名，并返回 ``base/name``。"""
    value = str(name)
    if value in {"", ".", ".."} or "/" in value or "\\" in value or "\x00" in value:
        raise _bad_path()

    target = safe_join(base, value, must_exist=must_exist)
    if target.parent != Path(base).resolve():
        raise _bad_path()
    if want_dir and not target.is_dir():
        raise HTTPException(status_code=400, detail="路径不是目录")
    if want_file and not target.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return target


def safe_archive_member(name: str) -> str:
    """校验压缩包成员名，返回使用 ``/`` 分隔的安全相对路径。"""
    value = str(name).replace("\\", "/")
    if not value or "\x00" in value:
        raise _bad_path()
    if re.match(r"^[A-Za-z]:", value):
        raise _bad_path()
    pure = PurePosixPath(value)
    if pure.is_absolute() or any(segment == ".." for segment in pure.parts):
        raise _bad_path()
    return str(pure)


def validate_archive_members(names: Iterable[str]) -> None:
    for name in names:
        safe_archive_member(name)


def safe_zip_basename(name: str) -> str:
    """把目录名转换为安全的 zip 文件基础名，保留可读性。"""
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(name)).strip("._")
    value = value.replace("..", "_")
    if not value:
        value = "graded_" + hashlib.sha1(str(name).encode("utf-8")).hexdigest()[:12]
    return value[:120]
