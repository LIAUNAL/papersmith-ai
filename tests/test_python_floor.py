"""Every skill CLI refuses an interpreter older than the package floor by name (#184 item 5).

The package requires Python 3.11 (`pyproject.toml`), but skills are often run with the system `python3`.
Before this guard a 3.9 interpreter crashed with a bare TypeError or SyntaxError naming a module the caller
never asked about. Each `*_cli.py` entry point now checks the version before importing anything else and
answers `{"ok": false, "error": "PYTHON_VERSION_UNSUPPORTED", ...}` with exit code 2.

The floor itself must work too. 0.93.0 shipped an f-string only Python 3.12 can parse, in a module `paper_cli.py`
imports, so on 3.11 every subcommand died with a SyntaxError. The last tests read the shipped sources for that
syntax, so a newer interpreter reports it as well.
"""
from __future__ import annotations

import ast
import io
import json
import re
import shutil
import subprocess
import tokenize
import unittest
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parents[1]
FLOOR_LINE = "if _floor_sys.version_info < (3, 11):"


def cli_entries() -> list[Path]:
    return sorted(p for p in (FORGE_ROOT / "skills").rglob("*_cli.py")
                  if "/assets/" not in p.as_posix() and "__pycache__" not in p.parts)


def package_floor() -> tuple[int, int]:
    text = (FORGE_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    major, minor = re.search(r'requires-python\s*=\s*">=(\d+)\.(\d+)"', text).groups()
    return int(major), int(minor)


def old_interpreter() -> str | None:
    """A system interpreter below the floor, when this machine has one (macOS ships 3.9)."""
    for candidate in ("/usr/bin/python3", shutil.which("python3.9"), shutil.which("python3.10")):
        if not candidate or not Path(candidate).exists():
            continue
        probe = subprocess.run([candidate, "-c", "import sys; print(sys.version_info[:2] < (3, 11))"],
                               capture_output=True, text=True)
        if probe.stdout.strip() == "True":
            return candidate
    return None


def shipped_sources() -> list[Path]:
    """The Python this repository ships. `assets/kit/` holds templates with placeholders, not valid Python."""
    listed = [p for folder in ("skills", "src", "scripts") for p in (FORGE_ROOT / folder).rglob("*.py")]
    return sorted(p for p in listed if not {"__pycache__", "node_modules", "_kit", "_caztor"} & set(p.parts)
                  and "/assets/kit/" not in p.as_posix())


def newer_fstring_syntax(source: str) -> list[int]:
    """Lines whose f-string needs Python 3.12 (PEP 701).

    Before 3.12 the expression between the braces could hold no backslash, no comment, no line break (outside
    triple quotes) and not the quote that delimits the f-string. Python 3.11 rejects those itself, and has no
    f-string tokens to read, so there this returns nothing and `compile` is the check.
    """
    if not hasattr(tokenize, "FSTRING_START"):
        return []
    found: list[int] = []
    delimiters: list[str] = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.FSTRING_END:
            delimiters.pop()
            continue
        # The literal text of an outermost f-string follows the old rules; everything else is an expression.
        literal = token.type == tokenize.FSTRING_MIDDLE and len(delimiters) == 1
        if delimiters and not literal and (
                "\\" in token.string or token.type == tokenize.COMMENT
                or any(d in token.string for d in delimiters[:-1])
                or (token.type != tokenize.FSTRING_MIDDLE and delimiters[-1] in token.string)
                or (token.type == tokenize.NL and any(len(d) == 1 for d in delimiters))):
            found.append(token.start[0])
        if token.type == tokenize.FSTRING_START:
            delimiters.append(token.string.lstrip("fFrR"))
    return found


class PythonFloorTests(unittest.TestCase):
    def test_the_guard_names_the_package_floor(self) -> None:
        self.assertEqual(package_floor(), (3, 11))
        self.assertIn(f"< {package_floor()}:", FLOOR_LINE)

    def test_every_cli_checks_the_floor_before_any_other_import(self) -> None:
        entries = cli_entries()
        self.assertGreater(len(entries), 10)
        for path in entries:
            with self.subTest(cli=str(path.relative_to(FORGE_ROOT))):
                source = path.read_text(encoding="utf-8")
                self.assertIn(FLOOR_LINE, source)
                tree = ast.parse(source)
                imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
                           and not (isinstance(node, ast.ImportFrom) and node.module == "__future__")]
                guard = next(node for node in tree.body if isinstance(node, ast.If)
                             and FLOOR_LINE.strip(":") in ast.get_source_segment(source, node))
                self.assertEqual(ast.unparse(imports[0]), "import sys as _floor_sys")
                self.assertLess(imports[0].lineno, guard.lineno)
                self.assertTrue(all(node.lineno > guard.lineno for node in imports[1:]),
                                "an import runs before the floor is checked")

    def test_an_old_interpreter_is_refused_by_name(self) -> None:
        interpreter = old_interpreter()
        if interpreter is None:
            self.skipTest("no interpreter below 3.11 on this machine")
        for path in cli_entries():
            with self.subTest(cli=str(path.relative_to(FORGE_ROOT))):
                done = subprocess.run([interpreter, str(path), "--help"], capture_output=True, text=True,
                                      timeout=60, cwd=FORGE_ROOT)
                self.assertEqual(done.returncode, 2, done.stderr[-400:])
                # Each CLI answers on its own refusal channel: stdout, or stderr for datasets_cli.
                answer = json.loads(done.stdout or done.stderr)
                self.assertEqual(answer["error"], "PYTHON_VERSION_UNSUPPORTED")
                self.assertFalse(answer["ok"])
                self.assertIn("3.11", answer["message"])
                self.assertNotIn("Traceback", done.stdout + done.stderr)

    def test_every_shipped_module_parses_on_the_floor(self) -> None:
        sources = shipped_sources()
        self.assertGreater(len(sources), 100)
        for path in sources:
            with self.subTest(module=str(path.relative_to(FORGE_ROOT))):
                source = path.read_text(encoding="utf-8")
                compile(source, str(path), "exec", dont_inherit=True)
                self.assertEqual(newer_fstring_syntax(source), [], "an f-string here needs Python 3.12")

    @unittest.skipUnless(hasattr(tokenize, "FSTRING_START"), "3.11 rejects these forms itself")
    def test_the_fstring_check_tells_the_new_forms_from_the_old_ones(self) -> None:
        for newer in (r"""f"{' '.join(re.findall(r'[^\W_]+', t))}" """, 'f"{d["k"]}"', 'f"{a\n}"',
                      'f"""{a  # why\n}"""', """f"{f'{d["k"]}'}" """):
            with self.subTest(newer=newer):
                self.assertEqual(newer_fstring_syntax(newer), [1])
        for older in (r'f"{a}\n{b:>{width}}"', """f"{d['k']}" """, 'f"""{d["k"]}"""', """f"{f'{a} b'}" """,
                      'f"""{\na}"""', r'"\n" + f"{a!r}"'):
            with self.subTest(older=older):
                self.assertEqual(newer_fstring_syntax(older), [])


if __name__ == "__main__":
    unittest.main()
