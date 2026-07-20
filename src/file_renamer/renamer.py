from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path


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


def _sorted_files(folder: Path, sort_by: str, descending: bool = False) -> list[Path]:
    files = [p for p in folder.iterdir() if p.is_file()]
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


def _validate_plans(plans: list[RenamePlan]) -> None:
    if not plans:
        return

    sources = {p.source.resolve() for p in plans}
    targets = [p.target.resolve() for p in plans]

    if len(set(targets)) != len(targets):
        raise ValueError("Rename plan produces duplicate target names.")

    for target in targets:
        if target.exists() and target not in sources:
            raise FileExistsError(
                f"A file already exists at the target path: {target.name}"
            )


def apply_renames(plans: list[RenamePlan]) -> int:
    """Rename files using a two-phase strategy to avoid name collisions."""
    if not plans:
        return 0

    folder = plans[0].source.parent
    temp_pairs: list[tuple[Path, Path]] = []
    token = uuid.uuid4().hex[:12]

    try:
        for index, plan in enumerate(plans):
            if plan.source == plan.target:
                continue
            temp = folder / f".file-renamer-{token}-{index}.tmp"
            plan.source.rename(temp)
            temp_pairs.append((temp, plan.target))

        for temp, final in temp_pairs:
            temp.rename(final)
        return len(temp_pairs)
    except OSError:
        for temp, final in reversed(temp_pairs):
            if temp.exists() and not final.exists():
                try:
                    temp.rename(final)
                except OSError:
                    pass
        raise


def preview_lines(plans: list[RenamePlan], limit: int | None = None) -> list[str]:
    lines = [f"{p.source.name}  →  {p.target.name}" for p in plans]
    if limit is not None and len(lines) > limit:
        omitted = len(lines) - limit
        return lines[:limit] + [f"... and {omitted} more"]
    return lines
