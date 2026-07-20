from pathlib import Path

import pytest

from file_renamer.renamer import RenameOptions, RenamePlan, apply_renames, plan_renames, _validate_plans


def test_plan_renames_sequential(tmp_path: Path) -> None:
    for name in ("c.txt", "a.txt", "b.txt"):
        (tmp_path / name).write_text("x", encoding="utf-8")

    plans = plan_renames(
        tmp_path,
        RenameOptions(base_name="Item", start_number=1, padding=3, separator="_"),
    )
    assert [p.target.name for p in plans] == [
        "Item_001.txt",
        "Item_002.txt",
        "Item_003.txt",
    ]


def test_apply_renames_two_phase(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")

    plans = plan_renames(
        tmp_path,
        RenameOptions(base_name="X", start_number=1, padding=2, separator="-"),
    )
    apply_renames(plans)

    assert (tmp_path / "X-01.txt").read_text(encoding="utf-8") == "a"
    assert (tmp_path / "X-02.txt").read_text(encoding="utf-8") == "b"


def test_rejects_empty_base_name(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    with pytest.raises(ValueError, match="Base name"):
        plan_renames(tmp_path, RenameOptions(base_name="   "))


def test_sort_descending_by_name(tmp_path: Path) -> None:
    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / name).write_text(name, encoding="utf-8")

    plans = plan_renames(
        tmp_path,
        RenameOptions(
            base_name="Item",
            start_number=1,
            padding=1,
            separator="_",
            descending=True,
        ),
    )
    assert [p.source.name for p in plans] == ["c.txt", "b.txt", "a.txt"]
    assert [p.target.name for p in plans] == ["Item_1.txt", "Item_2.txt", "Item_3.txt"]


def test_rejects_clobbering_existing_file(tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    source.write_text("a", encoding="utf-8")
    blocker = tmp_path / "blocked.txt"
    blocker.write_text("b", encoding="utf-8")
    plans = [RenamePlan(source=source, target=blocker)]
    with pytest.raises(FileExistsError):
        _validate_plans(plans)
