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


def _string_constants(tree: ast.AST) -> dict[str, str]:
	"""Simple `NAME = "literal"` assignments, so checks see through aliases."""
	constants: dict[str, str] = {}
	for node in ast.walk(tree):
		targets: list[ast.expr] = []
		value: ast.expr | None = None
		if isinstance(node, ast.Assign):
			targets, value = node.targets, node.value
		elif isinstance(node, ast.AnnAssign):
			targets, value = [node.target], node.value
		if isinstance(value, ast.Constant) and isinstance(value.value, str):
			for target in targets:
				if isinstance(target, ast.Name):
					constants[target.id] = value.value
	return constants


def _resolved_str(node: ast.AST | None, constants: dict[str, str]) -> str | None:
	if isinstance(node, ast.Constant) and isinstance(node.value, str):
		return node.value
	if isinstance(node, ast.Name):
		return constants.get(node.id)
	return None


def _filters_data_has_owner(data: object) -> bool:
	if isinstance(data, dict):
		return "owner" in data or any(_filters_data_has_owner(value) for value in data.values())
	if isinstance(data, list):
		return (bool(data) and data[0] == "owner") or any(_filters_data_has_owner(item) for item in data)
	return False


def _filters_have_owner(node: ast.AST | None, constants: dict[str, str]) -> bool:
	if node is None:
		return False
	if isinstance(node, ast.Constant) and isinstance(node.value, str):
		try:
			return _filters_data_has_owner(json.loads(node.value))
		except (ValueError, TypeError):
			return False
	for sub in ast.walk(node):
		if isinstance(sub, ast.Dict) and any(
			_resolved_str(key, constants) == "owner" for key in sub.keys if key is not None
		):
			return True
		if (
			isinstance(sub, ast.List | ast.Tuple)
			and sub.elts
			and _resolved_str(sub.elts[0], constants) == "owner"
		):
			return True
	return False


def _arg(call: ast.Call, index: int, keyword: str) -> ast.expr | None:
	for kw in call.keywords:
		if kw.arg == keyword:
			return kw.value
	return call.args[index] if len(call.args) > index else None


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
	constants = _string_constants(tree)

	def check_call(call: ast.Call, qualified: str) -> None:
		name = _dotted_name(call.func)
		if name == "frappe.qb" or name.startswith("frappe.qb."):
			errors.append(f"{relative}:{call.lineno}: raw frappe.qb bypasses owner permission conditions")
		if name == "frappe.db.get_single_value" and qualified != "wallet.settings.get_setting":
			doctype = _resolved_str(_arg(call, 0, "doctype"), constants)
			if doctype == "Wallet Settings":
				errors.append(
					f"{relative}:{call.lineno}: read Wallet Settings through wallet.settings.get_setting"
				)
		if name not in {"frappe.get_all", "frappe.db.get_all", "get_all"}:
			return
		doctype = _resolved_str(_arg(call, 0, "doctype"), constants)
		if not doctype or not doctype.startswith("Wallet "):
			return
		if (
			not _filters_have_owner(_arg(call, 1, "filters"), constants)
			and qualified not in UNSCOPED_GET_ALL_ALLOWLIST
		):
			errors.append(
				f"{relative}:{call.lineno}: Wallet get_all needs an explicit owner filter "
				f"or a reviewed allowlist entry ({qualified})"
			)

	def visit(node: ast.AST, stack: list[str]) -> None:
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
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
			for stmt in node.body:
				visit(stmt, [*stack, node.name])
			return
		if isinstance(node, ast.Call):
			qualified = f"{module}.{'.'.join(stack)}" if stack else module
			check_call(node, qualified)
		for child in ast.iter_child_nodes(node):
			visit(child, stack)

	visit(tree, [])
	return errors


def check_tracked_files() -> list[str]:
	# Local contract check only. Fixed Git arguments, no shell or caller-supplied input.
	# nosemgrep: frappe-subprocess-exec
	files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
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


LEGACY_APP_ROUTE = re.compile(r"/app(?:/|\b)")


def _is_legacy_app_route(line: str) -> bool:
	return bool(LEGACY_APP_ROUTE.search(line))


def check_legacy_routes() -> list[str]:
	errors = []
	for directory in (ROOT / "frontend" / "src", ROOT / "e2e", WALLET):
		for path in directory.rglob("*"):
			if path.is_file() and path.suffix in {".js", ".jsx", ".ts", ".tsx", ".py"}:
				if "node_modules" in path.parts or "public" in path.parts or "__pycache__" in path.parts:
					continue
				for number, line in enumerate(path.read_text().splitlines(), 1):
					if _is_legacy_app_route(line):
						errors.append(
							f"{path.relative_to(ROOT)}:{number}: use /desk/..., not legacy /app/..."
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
		errors.extend(_manifest_errors(relative, json.loads((ROOT / relative).read_text()), version))
	return errors


def _manifest_errors(relative: str, data: dict, version: str) -> list[str]:
	errors = []
	if data.get("version") != version:
		errors.append(f"{relative}: version {data.get('version')!r} differs from wallet {version!r}")
	if data.get("license") != "MIT":
		errors.append(f"{relative}: license must be present and MIT")
	return errors


def _markdown_link_target(raw: str) -> str:
	"""Target from `(target)`, `(target "title")`, or `(<target> "title")`."""
	raw = raw.strip()
	parts = raw.split()
	if raw.startswith("<"):
		end = raw.find(">")
		return raw[1:end] if end > 0 else raw[1:]
	return parts[0] if parts else ""


def check_markdown_links() -> list[str]:
	errors = []
	for directory, dirs, files in os.walk(ROOT):
		dirs[:] = [name for name in dirs if name not in {".git", "node_modules", "__pycache__"}]
		for filename in files:
			if not filename.endswith(".md"):
				continue
			path = Path(directory) / filename
			for raw_target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text()):
				target = _markdown_link_target(raw_target).split("#", 1)[0].strip()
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
