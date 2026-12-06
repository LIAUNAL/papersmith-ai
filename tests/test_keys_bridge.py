"""Unit tests for the KeyStore bridge boundary separating core/keys from the kit."""

from __future__ import annotations

import argparse
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from papersmith.bridges import keys_store
from papersmith.core import keys as keys_command
from papersmith.errors import SourceError

ROOT = Path(__file__).resolve().parents[1]


class FakeKeyRefused(Exception):
    pass


class FakeKeyStore:
    API_VERSION = 1
    STORE_DIR_ENV = "PAPERSMITH_KEYS_DIR"
    PROVIDERS = {
        "asta": {"label": "Asta", "request_url": "https://example.test/asta"},
        "openalex": {"label": "OpenAlex", "request_url": "https://example.test/oa"},
    }
    KeyRefused = FakeKeyRefused

    def validate(self, raw: str) -> str:
        return raw.strip()

    def store(self, provider: str, value: str) -> Path:
        return Path("fake-keys") / provider

    def clear(self, provider: str) -> bool:
        return provider == "asta"

    def status(self, provider: str) -> dict[str, object]:
        return {
            "provider": provider,
            "configured": False,
            "source": None,
            "env": f"{provider.upper()}_API_KEY",
            "env_problem": None,
            "path": f"fake-keys/{provider}",
            "problem": None,
            "stored": False,
            "shadowed": False,
            "request_url": self.PROVIDERS[provider]["request_url"],
        }

    def verify(self, provider: str, value: str | None = None) -> dict[str, object]:
        return {"provider": provider, "state": "ok", "detail": "200 OK"}

    def export_command(self, provider: str, shell: str) -> str:
        return f"export {provider.upper()}_API_KEY=..."

    def store_dir(self) -> Path:
        return Path("fake-keys")


class KeysBridgeTests(unittest.TestCase):
    def test_loads_real_kit_store_and_satisfies_contract(self) -> None:
        store = keys_store.load_kit_key_store(kit_root=ROOT, cache=False)
        for attr in keys_store.REQUIRED_ATTRIBUTES:
            assert hasattr(store, attr)

    def test_missing_kit_store_raises_source_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SourceError) as ctx:
                keys_store.load_kit_key_store(kit_root=Path(tmp), cache=False)
        assert "missing" in str(ctx.exception)

    def test_outdated_api_version_raises_source_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills" / "_core" / "api_keys.py"
            target.parent.mkdir(parents=True)
            target.write_text("API_VERSION = 0\n", encoding="utf-8")
            with self.assertRaises(SourceError) as ctx:
                keys_store.load_kit_key_store(kit_root=Path(tmp), cache=False)
        assert "older than this smith expects" in str(ctx.exception)

    def test_incomplete_contract_raises_source_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills" / "_core" / "api_keys.py"
            target.parent.mkdir(parents=True)
            target.write_text("API_VERSION = 1\n", encoding="utf-8")
            with self.assertRaises(SourceError) as ctx:
                keys_store.load_kit_key_store(kit_root=Path(tmp), cache=False)
        assert "KeyStore contract" in str(ctx.exception)

    def test_broken_import_does_not_leave_partial_sys_modules_entry(self) -> None:
        mod_name = "papersmith_test_broken_keys_store"
        sys.modules.pop(mod_name, None)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills" / "_core" / "api_keys.py"
            target.parent.mkdir(parents=True)
            target.write_text("raise RuntimeError('broken')\n", encoding="utf-8")
            with self.assertRaises(SourceError):
                keys_store.load_kit_key_store(kit_root=Path(tmp), module_name=mod_name, cache=True)
            assert mod_name not in sys.modules

    def test_core_commands_support_injected_keystore_without_loading_kit(self) -> None:
        fake = FakeKeyStore()
        with mock.patch.object(keys_command, "load_api_keys", side_effect=AssertionError("kit loaded")):
            rows = keys_command.key_rows(store=fake)
            assert len(rows) == 2
            assert all(row["state"] == "absent" for row in rows)

            buf = io.StringIO()
            args = argparse.Namespace(provider="asta", verify=False, as_json=True)
            with redirect_stdout(buf):
                code = keys_command.run_status(args, store=fake)
            assert code == 0
            payload = json.loads(buf.getvalue())
            assert payload["provider"] == "asta"


if __name__ == "__main__":
    unittest.main()
