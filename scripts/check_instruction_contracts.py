#!/usr/bin/env python3
"""Executable repository contracts that must not depend on agents reading prose.

Uses only the Python standard library so it can run before bench dependencies exist.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WALLET = ROOT / "wallet"

STATEMENT_SUFFIXES = {".xlsx", ".xls", ".xlsm", ".csv", ".pdf"}
STATEMENT_MAGIC = (b"%PDF-", b"\xd0\xcf\x11\xe0", b"PK\x03\x04")

# Each exception is a reviewed query whose caller already scopes the operation to one
# account, or which deliberately runs across all owners as the scheduler.
UNSCOPED_GET_ALL_ALLOWLIST = {
	"wallet.api.balance.rebuild_all_balances",
	"wallet.utils.dedup.occurrence_index",
	"wallet.wallet.doctype.wallet_statement_import.wallet_statement_import._apply_dedup",
}


class ContractError(AssertionError):
	pass


def _module_name(path: Path) -> str:
	parts = list(path.relative_to(ROOT).with_suffix("").parts)
	if parts[-1] == "__init__":
		parts.pop()
	return ".".join(parts)


def _dotted_name(node: ast.AST) -> str:
	if isinstance(node, ast.Name):
		return node.id
	if isinstance(node, ast.Attribute):
		prefix = _dotted_name(node.value)
		return f"{prefix}.{node.attr}" if prefix else node.attr
	return ""


def _is_whitelisted(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
	for decorator in node.decorator_list:
		name = _dotted_name(decorator.func if isinstance(decorator, ast.Call) else decorator)
		if name.endswith("whitelist"):
			return True
	return False


def check_python_source(path: Path, source: str) -> list[str]:
	errors: list[str] = []
	relative = path.relative_to(ROOT)
	if "tests" in relative.parts or path.name.startswith("test_"):
		return errors

	tree = ast.parse(source, filename=str(relative))
	module = _module_name(path)

	for node in ast.walk(tree):
		if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
			continue
		qualified = f"{module}.{node.name}"
		if _is_whitelisted(node):
			arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
			arguments.extend(arg for arg in (node.args.vararg, node.args.kwarg) if arg)
			for argument in arguments:
				if argument.arg in {"self", "cls"}:
					continue
				if argument.annotation is None:
					errors.append(
						f"{relative}:{node.lineno}: whitelisted {node.name} parameter {argument.arg} needs a type"
					)
			if node.returns is None:
				errors.append(f"{relative}:{node.lineno}: whitelisted {node.name} needs a return type")

		for child in ast.walk(node):
			if not isinstance(child, ast.Call):
				continue
			name = _dotted_name(child.func)
			if name == "frappe.qb" or name.startswith("frappe.qb."):
				errors.append(
					f"{relative}:{child.lineno}: raw frappe.qb bypasses owner permission conditions"
				)
			if name == "frappe.db.get_single_value" and child.args:
				if isinstance(child.args[0], ast.Constant) and child.args[0].value == "Wallet Settings":
					errors.append(
						f"{relative}:{child.lineno}: read Wallet Settings through wallet.settings.get_setting"
					)
			if name != "frappe.get_all" or not child.args:
				continue
			if not isinstance(child.args[0], ast.Constant) or not str(child.args[0].value).startswith(
				"Wallet "
			):
				continue
			filters = next((kw.value for kw in child.keywords if kw.arg == "filters"), None)
			has_owner = isinstance(filters, ast.Dict) and any(
				isinstance(key, ast.Constant) and key.value == "owner" for key in filters.keys
			)
			if not has_owner and qualified not in UNSCOPED_GET_ALL_ALLOWLIST:
				errors.append(
					f"{relative}:{child.lineno}: Wallet get_all needs an explicit owner filter "
					f"or a reviewed allowlist entry ({qualified})"
				)
	return errors


def check_tracked_files() -> list[str]:
	files = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"]).decode().split("\0")
	errors = []
	for name in (item for item in files if item):
		path = ROOT / name
		if path.suffix.lower() in STATEMENT_SUFFIXES:
			errors.append(f"{name}: tracked bank-statement file extension is forbidden")
		if path.is_file():
			with path.open("rb") as handle:
				prefix = handle.read(8)
			if any(prefix.startswith(magic) for magic in STATEMENT_MAGIC):
				errors.append(f"{name}: tracked file has a statement/archive magic signature")
	return errors


def check_legacy_routes() -> list[str]:
	errors = []
	for directory in (ROOT / "frontend" / "src", ROOT / "e2e"):
		for path in directory.rglob("*"):
			if path.is_file() and path.suffix in {".js", ".jsx", ".ts", ".tsx"}:
				for number, line in enumerate(path.read_text().splitlines(), 1):
					if "/app/wallet" in line:
						errors.append(
							f"{path.relative_to(ROOT)}:{number}: use /desk/wallet, not legacy /app/wallet"
						)
	return errors


def check_versions() -> list[str]:
	module = ast.parse((WALLET / "__init__.py").read_text())
	version = None
	for node in module.body:
		if isinstance(node, ast.Assign) and any(
			isinstance(target, ast.Name) and target.id == "__version__" for target in node.targets
		):
			version = ast.literal_eval(node.value)
			break
	if not isinstance(version, str):
		raise ContractError("wallet/__init__.py must define a string __version__")
	errors = []
	for relative in ("package.json", "frontend/package.json"):
		data = json.loads((ROOT / relative).read_text())
		if data.get("version") != version:
			errors.append(f"{relative}: version {data.get('version')!r} differs from wallet {version!r}")
		if data.get("license", "MIT") != "MIT":
			errors.append(f"{relative}: license must be MIT")
	return errors


def check_markdown_links() -> list[str]:
	errors = []
	for directory, dirs, files in os.walk(ROOT):
		dirs[:] = [name for name in dirs if name not in {".git", "node_modules", "__pycache__"}]
		for filename in files:
			if not filename.endswith(".md"):
				continue
			path = Path(directory) / filename
			for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text()):
				target = target.split("#", 1)[0].strip()
				if not target or "://" in target or target.startswith(("mailto:", "tel:")):
					continue
				if not (path.parent / target).exists():
					errors.append(f"{path.relative_to(ROOT)}: broken relative link {target}")
	return errors


def main() -> int:
	errors = check_tracked_files() + check_legacy_routes() + check_versions() + check_markdown_links()
	for path in WALLET.rglob("*.py"):
		errors.extend(check_python_source(path, path.read_text()))
	if errors:
		print("Instruction contracts failed:", file=sys.stderr)
		for error in errors:
			print(f"  - {error}", file=sys.stderr)
		return 1
	print("Instruction contracts passed.")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
