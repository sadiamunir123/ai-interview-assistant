"""
Restricted Python code execution for the coding interview module.

SECURITY NOTE (read this before deploying publicly): this runs candidate code
in a subprocess with a resource-limited, network-disabled, restricted-builtins
wrapper — reasonable for a portfolio/demo deployment behind auth, but it is
NOT a substitute for real container-per-execution isolation (gVisor/Firecracker/
Docker-per-run) if this were opened up to untrusted public traffic. That
upgrade path is documented in the README as a Phase 2 item.
"""
import ast
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

EXECUTION_TIMEOUT_SECONDS = 5
MEMORY_LIMIT_MB = 256

_RUNNER_TEMPLATE = """
import sys, json

# Resource limits: memory cap + disallow forking (Unix/Mac only — the `resource`
# module doesn't exist on Windows; the subprocess timeout still bounds runaway code there).
try:
    import resource
    resource.setrlimit(resource.RLIMIT_AS, ({mem_bytes}, {mem_bytes}))
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
except ImportError:
    pass

# Restricted builtins: block filesystem/network/process access from candidate code
SAFE_BUILTINS = {{
    name: getattr(__builtins__, name)
    for name in (
        "abs", "all", "any", "bool", "dict", "enumerate", "filter", "float",
        "int", "len", "list", "map", "max", "min", "print", "range", "reversed",
        "round", "set", "sorted", "str", "sum", "tuple", "zip", "ValueError",
        "TypeError", "IndexError", "KeyError", "StopIteration", "Exception",
        "isinstance", "type", "frozenset",
    )
}}

exec(compile({code!r}, "<candidate_code>", "exec"), {{"__builtins__": SAFE_BUILTINS}}, (ns := {{}}))

test_cases = {test_cases!r}
results = []
fn = ns.get({function_name!r})
for case in test_cases:
    try:
        actual = fn(*case["input"]) if isinstance(case["input"], list) else fn(case["input"])
        results.append({{"passed": actual == case["expected"], "actual": repr(actual)}})
    except Exception as e:
        results.append({{"passed": False, "error": str(e)}})

print(json.dumps(results))
"""


def check_syntax(code: str) -> str | None:
    try:
        ast.parse(code)
        return None
    except SyntaxError as e:
        return f"SyntaxError: {e.msg} (line {e.lineno})"


def run_against_test_cases(code: str, function_name: str, test_cases: list[dict]) -> dict:
    syntax_error = check_syntax(code)
    if syntax_error:
        return {"passed": 0, "total": len(test_cases), "errors": [syntax_error], "raw_results": []}

    runner_source = _RUNNER_TEMPLATE.format(
        mem_bytes=MEMORY_LIMIT_MB * 1024 * 1024,
        code=code,
        test_cases=test_cases,
        function_name=function_name,
    )

    with tempfile.TemporaryDirectory() as tmp:
        script_path = Path(tmp) / "runner.py"
        script_path.write_text(runner_source)
        try:
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=EXECUTION_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return {"passed": 0, "total": len(test_cases), "errors": ["Execution timed out"], "raw_results": []}

    if proc.returncode != 0:
        return {"passed": 0, "total": len(test_cases), "errors": [proc.stderr.strip()[-1000:]], "raw_results": []}

    import json

    try:
        results = json.loads(proc.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {"passed": 0, "total": len(test_cases), "errors": ["Could not parse test output"], "raw_results": []}

    passed = sum(1 for r in results if r.get("passed"))
    errors = [r["error"] for r in results if r.get("error")]
    return {"passed": passed, "total": len(test_cases), "errors": errors, "raw_results": results}


def basic_quality_notes(code: str) -> list[str]:
    """Lightweight static heuristics — not a replacement for a real linter, but catches
    common interview red flags without adding a heavyweight dependency."""
    notes = []
    lines = [l for l in code.splitlines() if l.strip()]
    if len(lines) > 60:
        notes.append("Solution is quite long — consider whether it can be simplified.")
    if "except:" in code:
        notes.append("Bare `except:` catches everything, including bugs — prefer catching specific exceptions.")
    if code.count("for ") >= 3:
        notes.append("Multiple nested loops detected — double-check time complexity.")
    if not any(kw in code for kw in ("def ", "return")):
        notes.append("No function/return found — make sure the solution is wrapped in a callable function.")
    if not notes:
        notes.append("No obvious code-quality issues detected.")
    return notes


def estimate_time_complexity(code: str) -> str:
    """Very rough static heuristic based on loop nesting depth — flagged to the user as an
    estimate, not a guarantee. True complexity analysis needs runtime profiling (Phase 2)."""
    tree = ast.parse(code)
    max_depth = 0

    def visit(node, depth):
        nonlocal max_depth
        if isinstance(node, (ast.For, ast.While)):
            depth += 1
            max_depth = max(max_depth, depth)
        for child in ast.iter_child_nodes(node):
            visit(child, depth)

    visit(tree, 0)
    return {0: "O(1) / O(log n)", 1: "O(n)", 2: "O(n^2)"}.get(max_depth, f"O(n^{max_depth}) or worse")