from app.services.code_executor import (
    basic_quality_notes,
    check_syntax,
    estimate_time_complexity,
    run_against_test_cases,
)


def test_check_syntax_valid():
    assert check_syntax("def f(x):\n    return x + 1") is None


def test_check_syntax_invalid():
    error = check_syntax("def f(x)\n    return x")
    assert error is not None
    assert "SyntaxError" in error


def test_run_against_test_cases_all_pass():
    code = "def two_sum(nums, target):\n" \
           "    seen = {}\n" \
           "    for i, n in enumerate(nums):\n" \
           "        if target - n in seen:\n" \
           "            return [seen[target - n], i]\n" \
           "        seen[n] = i\n"
    test_cases = [
        {"input": [[2, 7, 11, 15], 9], "expected": [0, 1]},
        {"input": [[3, 2, 4], 6], "expected": [1, 2]},
    ]
    result = run_against_test_cases(code, "two_sum", test_cases)
    assert result["passed"] == 2
    assert result["total"] == 2
    assert result["errors"] == []


def test_run_against_test_cases_partial_fail():
    code = "def two_sum(nums, target):\n    return [0, 0]\n"
    test_cases = [
        {"input": [[2, 7, 11, 15], 9], "expected": [0, 1]},
    ]
    result = run_against_test_cases(code, "two_sum", test_cases)
    assert result["passed"] == 0
    assert result["total"] == 1


def test_run_against_test_cases_syntax_error():
    code = "def two_sum(nums target)\n    pass"
    result = run_against_test_cases(code, "two_sum", [{"input": [[1], 1], "expected": None}])
    assert result["passed"] == 0
    assert any("SyntaxError" in e for e in result["errors"])


def test_quality_notes_flags_bare_except():
    notes = basic_quality_notes("def f():\n    try:\n        pass\n    except:\n        pass\n")
    assert any("except" in n for n in notes)


def test_estimate_time_complexity_nested_loops():
    code = "def f(a):\n    for i in a:\n        for j in a:\n            pass\n"
    assert estimate_time_complexity(code) == "O(n^2)"


def test_estimate_time_complexity_constant():
    code = "def f(a):\n    return a[0]\n"
    assert estimate_time_complexity(code) == "O(1) / O(log n)"
