import ast
from pathlib import Path


ROUTES_DIR = Path(__file__).resolve().parents[2] / "main" / "web" / "routes"
FORBIDDEN_CONSTRUCTOR_SUFFIXES = ("Service", "Repository")
FORBIDDEN_CONSTRUCTOR_NAMES = {"SQLiteDatabase"}


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def test_routes_do_not_construct_core_services_or_repositories() -> None:
    """Routes should remain HTTP adapters and use get_services() for business work."""

    violations: list[str] = []
    for path in sorted(ROUTES_DIR.glob("*.py")):
        if path.name in {"utils.py", "register.py"}:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = _call_name(node)
            if name in FORBIDDEN_CONSTRUCTOR_NAMES or name.endswith(FORBIDDEN_CONSTRUCTOR_SUFFIXES):
                violations.append(f"{path.relative_to(ROUTES_DIR.parent.parent.parent)}:{node.lineno}:{name}")

    assert violations == []
