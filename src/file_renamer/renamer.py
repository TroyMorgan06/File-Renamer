from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from pathlib import Path

_SKIP_NAMES = {
    "desktop.ini",
    "thumbs.db",
    ".ds_store",
}


@dataclass(frozen=True)
class RenamePlan:
    source: Path
    target: Path


@dataclass(frozen=True)
class RenameOptions:
    base_name: str
    start_number: int = 1
    padding: int = 4
    separator: str = "_"
    sort_by: str = "name"  # "name" | "modified"
    descending: bool = False


def _is_renamable_file(path: Path) -> bool:
    if not path.is_file():
        return False
    name = path.name
    lowered = name.lower()
    if lowered in _SKIP_NAMES:
        return False
    if lowered.startswith("__file_renamer_") and lowered.endswith("__.tmp"):
        return False
    if name.startswith("~$"):
        return False
    return True


def _sorted_files(folder: Path, sort_by: str, descending: bool = False) -> list[Path]:
    files = [p for p in folder.iterdir() if _is_renamable_file(p)]
    if sort_by == "modified":
        ordered = sorted(files, key=lambda p: (p.stat().st_mtime, p.name.lower()))
    else:
        ordered = sorted(files, key=lambda p: p.name.lower())
    if descending:
        ordered.reverse()
    return ordered


def _build_target_name(
    base_name: str,
    number: int,
    padding: int,
    separator: str,
    suffix: str,
) -> str:
    base = base_name.strip()
    if not base:
        raise ValueError("Base name cannot be empty.")
    num_str = str(number).zfill(max(padding, 1))
    if separator:
        stem = f"{base}{separator}{num_str}"
    else:
        stem = f"{base}{num_str}"
    return f"{stem}{suffix}"


def plan_renames(folder: Path, options: RenameOptions) -> list[RenamePlan]:
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    files = _sorted_files(folder, options.sort_by, options.descending)
    plans: list[RenamePlan] = []
    number = options.start_number

    for path in files:
        target_name = _build_target_name(
            options.base_name,
            number,
            options.padding,
            options.separator,
            path.suffix,
        )
        plans.append(RenamePlan(source=path, target=path.with_name(target_name)))
        number += 1

    _validate_plans(plans)
    return plans


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    except OSError:
        return a == b


def _validate_plans(plans: list[RenamePlan]) -> None:
    if not plans:
        return

    sources = {os.path.normcase(os.path.abspath(p.source)) for p in plans}
    targets = [os.path.normcase(os.path.abspath(p.target)) for p in plans]

    if len(set(targets)) != len(targets):
        raise ValueError("Rename plan produces duplicate target names.")

    for plan in plans:
        target = plan.target
        target_key = os.path.normcase(os.path.abspath(target))
        if target.exists() and target_key not in sources:
            raise FileExistsError(
                f"A file already exists at the target path: {target.name}"
            )


def _friendly_os_error(exc: OSError, path: Path) -> OSError:
    winerror = getattr(exc, "winerror", None)
    errno = getattr(exc, "errno", None)
    hints: list[str] = []

    if winerror in {5, 32} or errno in {13, 16}:
        hints.append("the file may be open in another app")
        hints.append(
            "if this folder is on OneDrive, right-click files and choose "
            "'Always keep on this device', or pause OneDrive sync and try again"
        )
    elif winerror in {433, 439} or "cloud" in str(exc).lower():
        hints.append(
            "OneDrive may still be downloading this file — wait for sync, then retry"
        )

    detail = str(exc).strip() or exc.__class__.__name__
    message = f"Could not rename '{path.name}': {detail}"
    if hints:
        message += " (" + "; ".join(hints) + ")"
    return OSError(message)


def apply_renames(plans: list[RenamePlan]) -> int:
    """Rename files using a two-phase strategy to avoid name collisions."""
    if not plans:
        return 0

    folder = plans[0].source.parent
    temp_pairs: list[tuple[Path, Path, Path]] = []
    token = uuid.uuid4().hex[:12]

    try:
        for index, plan in enumerate(plans):
            if _same_file(plan.source, plan.target):
                continue
            temp = folder / f"__file_renamer_{token}_{index}__.tmp"
            try:
                os.replace(plan.source, temp)
            except OSError as exc:
                raise _friendly_os_error(exc, plan.source) from exc
            temp_pairs.append((plan.source, temp, plan.target))

        for _source, temp, final in temp_pairs:
            try:
                os.replace(temp, final)
            except OSError as exc:
                raise _friendly_os_error(exc, final) from exc
        return len(temp_pairs)
    except OSError:
        for source, temp, final in reversed(temp_pairs):
            if temp.exists() and not source.exists():
                try:
                    os.replace(temp, source)
                except OSError:
                    pass
        raise


def preview_lines(plans: list[RenamePlan], limit: int | None = None) -> list[str]:
    lines = [f"{p.source.name}  →  {p.target.name}" for p in plans]
    if limit is not None and len(lines) > limit:
        omitted = len(lines) - limit
        return lines[:limit] + [f"... and {omitted} more"]
    return lines
