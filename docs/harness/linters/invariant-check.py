#!/usr/bin/env python3
"""HelixHarness invariant check (Python 3.10+, stdlib only).

Rules come only from mechanically confirmed repo gates, so this never
hard-codes current business behavior:

- tests/test_architecture.py  (repo's enforced layering/entry-point gate)
- docs/harness/architecture/index.md

Business rules in docs/knowledge/domain-model.md are current behavior and are
intentionally NOT checked here.

Exit code: 0 when every check passes or no rule applies; 1 on violation.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# Mirrors tests/test_architecture.py::test_domain_has_no_framework_or_infra_imports.
DOMAIN_ALLOWED_ROOTS = {"__future__", "typing", "dataclasses", "enum", "json", "re"}
# Mirrors tests/test_architecture.py::test_server_is_a_thin_shim (server.py only;
# server_auto.py / server_v3.py legitimately set env then delegate to server).
SHIM_NAME = "server.py"


def _import_roots(path: Path) -> set[str] | None:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                roots.add(node.module.split(".", 1)[0])
    return roots


def check_domain_purity() -> list[str]:
    failures: list[str] = []
    domain = ROOT / "domain"
    if not domain.is_dir():
        return failures
    for path in sorted(domain.rglob("*.py")):
        roots = _import_roots(path)
        rel = path.relative_to(ROOT)
        if roots is None:
            failures.append(f"{rel}: 无法解析（语法/编码错误）")
            continue
        extra = sorted(roots - DOMAIN_ALLOWED_ROOTS)
        if extra:
            failures.append(f"{rel}: domain 层只允许标准库，发现 {extra}")
    return failures


def check_thin_shims() -> list[str]:
    failures: list[str] = []
    path = ROOT / SHIM_NAME
    if not path.is_file():
        return failures
    source = path.read_text(encoding="utf-8")
    if len(source.splitlines()) > 60:
        failures.append(f"{SHIM_NAME}: 入口 shim 超过 60 行")
    if "@app." in source:
        failures.append(f"{SHIM_NAME}: 入口 shim 不应直接注册路由")
    roots = _import_roots(path) or set()
    extra = sorted(roots - {"bootstrap"})
    if extra:
        failures.append(f"{SHIM_NAME}: 入口 shim 只应 import bootstrap，发现 {extra}")
    return failures


def main() -> int:
    print("=== HelixHarness invariant check ===")
    failures = check_domain_purity() + check_thin_shims()
    if failures:
        for failure in failures:
            print(f"FAIL {failure}")
        print("=== invariant check failed ===")
        return 1
    print("=== invariant check passed ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
