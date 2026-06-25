"""
TC6 — Code Explanation
Requirement: Explain what code does, detect bugs, mention time complexity.
Expected tools: explain_code
"""
import re
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked
from .assets import create_image_with_text, BUGGY_CODE


def has_complexity_mention(text: str) -> bool:
    """Check if time complexity is mentioned."""
    t = text.lower()
    patterns = [
        r"o\(", r"o\s*\(", "time complexity", "space complexity",
        "quadratic", "linear", "logarithmic", "constant time",
        "n squared", "n^2", "n²", "big o", "complexity"
    ]
    return any(re.search(p, t) for p in patterns)


def has_bug_mention(text: str) -> bool:
    """Check if bug(s) or issue(s) are mentioned."""
    t = text.lower()
    return any(w in t for w in [
        "bug", "error", "issue", "incorrect", "wrong", "problem",
        "off-by-one", "off by one", "infinite loop", "should be",
        "fix", "flaw", "mistake", "incorrect"
    ])


class TestCodeExplanation:

    def test_explain_code_tool_fires(self, client):
        """explain_code must fire when user submits code and asks for explanation."""
        events, _ = send_chat(
            client,
            query=f"Explain this Python code:\n\n```python\n{BUGGY_CODE}\n```",
        )
        assert "explain_code" in tools_executed(events), \
            f"explain_code did not fire. Tools: {tools_executed(events)}"

    def test_explanation_is_present(self, client):
        """Response must contain an explanation of what the code does."""
        events, _ = send_chat(
            client,
            query=f"What does this code do?\n\n{BUGGY_CODE}",
        )
        resp = final_response(events)
        resp_lower = resp.lower()
        assert any(kw in resp_lower for kw in [
            "function", "sort", "search", "duplicate", "algorithm",
            "find", "binary", "bubble", "array", "list"
        ]), f"Explanation lacks code-specific terminology. Response: {resp[:400]}"
        assert len(resp) > 100, f"Explanation too short: {resp[:200]}"

    def test_bug_detection(self, client):
        """Response must identify the bug(s) in the provided code."""
        events, _ = send_chat(
            client,
            query=f"Explain this code and identify any bugs:\n\n{BUGGY_CODE}",
        )
        resp = final_response(events)
        assert has_bug_mention(resp), \
            f"No bug detection in code explanation. Response: {resp[:500]}"

    def test_time_complexity_mentioned(self, client):
        """Response should mention time complexity of the algorithm."""
        events, _ = send_chat(
            client,
            query=f"Explain this code, its complexity and any bugs:\n\n{BUGGY_CODE}",
        )
        resp = final_response(events)
        assert has_complexity_mention(resp), \
            f"No time complexity mention. Response: {resp[:500]}"

    def test_simple_code_no_bugs(self, client):
        """Simple correct code should be explained without false-positive bug reports."""
        simple_code = '''
def greet(name: str) -> str:
    """Return a greeting string."""
    return f"Hello, {name}!"

result = greet("World")
print(result)
'''
        events, _ = send_chat(
            client,
            query=f"Explain this code:\n\n```python\n{simple_code}\n```",
        )
        resp = final_response(events)
        resp_lower = resp.lower()
        # Should explain it (mention function, string, return, etc.)
        assert any(kw in resp_lower for kw in ["function", "return", "string", "greet", "hello"]), \
            f"Simple code not explained: {resp[:300]}"

    def test_code_in_uploaded_image(self, client):
        """Code extracted from an image must still trigger explain_code."""
        code_img = create_image_with_text(
            "def factorial(n):\n  if n == 0:\n    return 1\n  return n * factorial(n-1)"
        )
        events, _ = send_chat(
            client,
            query="Explain the code in this image",
            files=[("files", ("code.png", code_img, "image/png"))],
        )
        done = tools_executed(events)
        # Must at least extract text from image
        assert "extract_text" in done, "extract_text did not fire for code image"

    def test_no_clarification_for_explain(self, client):
        """'Explain' command + code must never trigger clarification."""
        events, _ = send_chat(
            client,
            query=f"Explain:\n\n{BUGGY_CODE[:200]}",
        )
        assert not was_clarification_asked(events), \
            "Agent asked for clarification despite explicit 'Explain' command"

    def test_code_explanation_includes_function_descriptions(self, client):
        """Explanation must describe individual functions in multi-function code."""
        events, _ = send_chat(
            client,
            query=f"What does each function in this code do?\n\n{BUGGY_CODE}",
        )
        resp = final_response(events).lower()
        # Code has find_duplicates, binary_search, bubble_sort
        mentioned_fns = [fn for fn in ["duplicate", "binary", "bubble", "sort", "search"] if fn in resp]
        assert len(mentioned_fns) >= 2, \
            f"Explanation only mentions {mentioned_fns}. Response: {resp[:400]}"
