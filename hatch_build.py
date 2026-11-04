"""Hatchling build hook: compile and bundle the native lower-engine extension."""

from __future__ import annotations

import os
import subprocess
import sys
import sysconfig
import tomllib
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

ROOT = Path(__file__).resolve().parent
NATIVE_DIR = ROOT / "native_engine"
BUILD_SCRIPT = NATIVE_DIR / "build.py"
CARGO_MANIFEST = NATIVE_DIR / "Cargo.toml"
EXTENSION_STEM = "_astichi_native_engine"
WINDOWS = os.name == "nt"

_TRUTHY = frozenset({"1", "true", "yes", "on"})


def _env_enabled(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in _TRUTHY


def _native_build_env() -> dict[str, str]:
    env = os.environ.copy()
    cargo = env.get("CARGO")
    if cargo:
        cargo_bin = str(Path(cargo).resolve().parent)
    else:
        cargo_home = Path(env.get("CARGO_HOME", Path.home() / ".cargo"))
        cargo_bin = str(cargo_home / "bin")
    if cargo_bin and Path(cargo_bin).is_dir():
        env["PATH"] = cargo_bin + os.pathsep + env.get("PATH", "")
    return env


def _native_uses_stable_abi() -> bool:
    """Whether the crate builds against the stable ABI (a PyO3 ``abi3*`` feature)."""
    manifest = tomllib.loads(CARGO_MANIFEST.read_text(encoding="utf-8"))
    pyo3 = manifest.get("dependencies", {}).get("pyo3", {})
    features = pyo3.get("features", ()) if isinstance(pyo3, dict) else ()
    return any(feature.startswith("abi3") for feature in features)


def _abi3_artifacts() -> list[Path]:
    if WINDOWS:
        # Windows names a stable-ABI module plain ".pyd"; leave version-tagged copies out.
        plain = NATIVE_DIR / f"{EXTENSION_STEM}.pyd"
        return [plain] if plain.is_file() else []
    return sorted(
        path
        for path in NATIVE_DIR.glob(f"{EXTENSION_STEM}*")
        if path.is_file() and "abi3" in path.name
    )


def _native_artifacts() -> tuple[list[Path], bool]:
    """Return the artifacts to bundle and whether they form an abi3 wheel."""
    if _native_uses_stable_abi():
        abi3 = _abi3_artifacts()
        if abi3:
            return abi3, True
    return sorted(
        path
        for path in NATIVE_DIR.glob(f"{EXTENSION_STEM}*")
        if path.is_file()
        and (path.suffix in {".so", ".pyd"} or path.name.endswith(".dll"))
    ), False


class NativeExtensionBuildHook(BuildHookInterface):
    """Build ``_astichi_native_engine`` and place it at the wheel root."""

    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        if version != "standard":
            return
        if _env_enabled("ASTICHI_SKIP_NATIVE_BUILD"):
            return
        self._build_and_include_native_extension(build_data)

    def _build_and_include_native_extension(self, build_data: dict[str, Any]) -> None:
        try:
            subprocess.run(
                [sys.executable, str(BUILD_SCRIPT)],
                cwd=ROOT,
                check=True,
                env=_native_build_env(),
            )
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            if _env_enabled("ASTICHI_REQUIRE_NATIVE_BUILD"):
                raise RuntimeError(
                    "Astichi native extension build failed. Install a stable Rust "
                    "toolchain or set ASTICHI_SKIP_NATIVE_BUILD=1 for a Python-only "
                    "install."
                ) from exc
            print(
                "warning: Astichi native extension was not built; installing "
                "Python-only (lower engine will fall back to Python).",
                file=sys.stderr,
            )
            return

        artifacts, stable_abi = _native_artifacts()
        if not artifacts:
            if _env_enabled("ASTICHI_REQUIRE_NATIVE_BUILD"):
                raise RuntimeError(
                    "Astichi native extension build produced no installable artifacts"
                )
            return

        force_include = build_data.setdefault("force_include", {})
        for artifact in artifacts:
            force_include[str(artifact)] = artifact.name
        build_data["pure_python"] = False
        build_data["tag"] = self._native_wheel_tag(stable_abi)

    def _native_wheel_tag(self, stable_abi: bool) -> str:
        # An abi3 wheel built on CPython 3.N installs on 3.N and every later minor.
        python_tag = f"cp{sys.version_info.major}{sys.version_info.minor}"
        abi_tag = "abi3" if stable_abi else self._default_abi_tag()
        platform_tag = self._platform_tag()
        return f"{python_tag}-{abi_tag}-{platform_tag}"

    @staticmethod
    def _default_abi_tag() -> str:
        from packaging.tags import sys_tags

        tag = next(
            item
            for item in sys_tags()
            if "manylinux" not in item.platform and "musllinux" not in item.platform
        )
        return tag.abi

    def _platform_tag(self) -> str:
        return sysconfig.get_platform().replace("-", "_").replace(".", "_")
