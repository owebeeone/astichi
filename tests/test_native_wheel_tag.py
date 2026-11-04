"""Wheel tagging for the native extension follows the crate's stable-ABI setting."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytest.importorskip("hatchling")


def _load_hook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, windows: bool):
    spec = importlib.util.spec_from_file_location("astichi_hatch_build", ROOT / "hatch_build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    native = tmp_path / "native_engine"
    native.mkdir()
    (native / "Cargo.toml").write_text(
        (ROOT / "native_engine" / "Cargo.toml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.setattr(module, "NATIVE_DIR", native)
    monkeypatch.setattr(module, "CARGO_MANIFEST", native / "Cargo.toml")
    monkeypatch.setattr(module, "WINDOWS", windows)
    return module, native


def test_crate_declares_stable_abi(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module, _ = _load_hook(monkeypatch, tmp_path, windows=False)
    assert module._native_uses_stable_abi()


def test_windows_bundles_only_the_plain_pyd(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module, native = _load_hook(monkeypatch, tmp_path, windows=True)
    for name in ("_astichi_native_engine.cp313-win_amd64.pyd", "_astichi_native_engine.pyd"):
        (native / name).write_bytes(b"")
    artifacts, stable_abi = module._native_artifacts()
    assert [path.name for path in artifacts] == ["_astichi_native_engine.pyd"]
    assert stable_abi


def test_posix_bundles_the_abi3_copy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module, native = _load_hook(monkeypatch, tmp_path, windows=False)
    for name in (
        "_astichi_native_engine.cpython-313-x86_64-linux-gnu.so",
        "_astichi_native_engine.abi3.so",
    ):
        (native / name).write_bytes(b"")
    artifacts, stable_abi = module._native_artifacts()
    assert [path.name for path in artifacts] == ["_astichi_native_engine.abi3.so"]
    assert stable_abi


def test_without_stable_abi_falls_back_to_version_tags(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module, native = _load_hook(monkeypatch, tmp_path, windows=True)
    manifest = native / "Cargo.toml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(', "abi3-py38"', ""), encoding="utf-8"
    )
    (native / "_astichi_native_engine.cp313-win_amd64.pyd").write_bytes(b"")
    artifacts, stable_abi = module._native_artifacts()
    assert [path.name for path in artifacts] == ["_astichi_native_engine.cp313-win_amd64.pyd"]
    assert not stable_abi
