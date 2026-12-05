"""Bridge adapter for loading and validating the kit's per-user API key store.

Decouples ``papersmith.core.keys`` from direct filesystem and ``importlib``
loading of ``skills/_core/api_keys.py`` behind an explicit :class:`KeyStore`
protocol and boundary loader.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Protocol

from ..errors import SourceError

#: Relative path of the single-source key store inside a resolved kit root.
KIT_API_KEYS_RELPATH = Path("skills") / "_core" / "api_keys.py"
#: Process module name under which the kit key store is registered when cached.
MODULE_NAME = "papersmith_kit_api_keys"
#: Minimum API_VERSION required from the kit store.
MIN_API_VERSION = 1

REQUIRED_ATTRIBUTES: tuple[str, ...] = (
    "API_VERSION",
    "STORE_DIR_ENV",
    "PROVIDERS",
    "KeyRefused",
    "validate",
    "store",
    "clear",
    "status",
    "verify",
    "export_command",
    "store_dir",
)


class KeyStore(Protocol):
    """Contract expected by ``papersmith.core.keys`` from any API key store."""

    API_VERSION: int
    STORE_DIR_ENV: str
    PROVIDERS: dict[str, dict[str, Any]]
    KeyRefused: type[Exception]

    def validate(self, raw: str) -> str: ...

    def store(self, provider: str, value: str) -> Path: ...

    def clear(self, provider: str) -> bool: ...

    def status(self, provider: str) -> dict[str, Any]: ...

    def verify(self, provider: str, value: str | None = None) -> dict[str, Any]: ...

    def export_command(self, provider: str, shell: str) -> str: ...

    def store_dir(self) -> Path: ...


def _resolve_source(kit_root: Path | None) -> Path:
    if kit_root is None:
        from ..kit import resolve_and_validate

        root = resolve_and_validate()
    else:
        root = Path(kit_root)
    return root / KIT_API_KEYS_RELPATH


def _validate_contract(module: Any, source: Path, min_api_version: int) -> None:
    if getattr(module, "API_VERSION", 0) < min_api_version:
        raise SourceError(f"{source} is older than this smith expects: run `smith upgrade`")
    missing = [attr for attr in REQUIRED_ATTRIBUTES if not hasattr(module, attr)]
    if missing:
        joined = ", ".join(missing)
        raise SourceError(f"{source} does not implement the KeyStore contract (missing: {joined})")


def load_kit_key_store(
    *,
    kit_root: Path | None = None,
    module_name: str = MODULE_NAME,
    min_api_version: int = MIN_API_VERSION,
    cache: bool = True,
) -> KeyStore:
    """Load and validate the kit's ``skills/_core/api_keys.py`` store adapter."""
    if cache and kit_root is None:
        cached = sys.modules.get(module_name)
        if cached is not None:
            return cached  # type: ignore[return-value]

    source = _resolve_source(kit_root)
    if not source.is_file():
        raise SourceError(f"{source} is missing: run `smith upgrade`, or reinstall papersmith-ai")

    spec = importlib.util.spec_from_file_location(module_name, source)
    if spec is None or spec.loader is None:
        raise SourceError(f"cannot load {source}")

    module = importlib.util.module_from_spec(spec)
    registered = cache and kit_root is None
    if registered:
        sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 - a broken kit file is a source error
        if registered:
            sys.modules.pop(module_name, None)
        raise SourceError(f"cannot load {source}: {type(exc).__name__}: {exc}") from None

    try:
        _validate_contract(module, source, min_api_version)
    except SourceError:
        if registered:
            sys.modules.pop(module_name, None)
        raise
    return module  # type: ignore[return-value]


__all__ = [
    "KIT_API_KEYS_RELPATH",
    "KeyStore",
    "MIN_API_VERSION",
    "MODULE_NAME",
    "REQUIRED_ATTRIBUTES",
    "load_kit_key_store",
]
