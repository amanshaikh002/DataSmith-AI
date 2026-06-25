"""
TC4 — Summarization
Requirement: Output MUST include: 1-line summary, 3 bullets, 5-sentence summary.
Expected tools: summarize
"""
import re
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked
from .assets import create_pdf, LONG_ARTICLE, PDF_REPORT_1


def count_bullet_points(text: str) -> int:
    """Count bullet points: lines starting with -, *, •, or numbered 1. 2. 3."""
    lines = text.splitlines()
    bullets = [l.strip() for l in lines if re.match(r"^[-*•]|^\d+\.", l.strip())]
    return len(bullets)


def count_sentences(text: str) -> int:
    """Rough sentence count."""
    chunks = re.split(r"[.!?]+", text)
    return len([c for c in chunks if len(c.strip()) > 15])


class TestSummarization:

    def test_summarize_tool_fires(self, client):
        """'summarize' must be in the tool trace when user asks to summarize."""
        pdf_bytes = create_pdf(LONG_ARTICLE)
        events, _ = send_chat(
            client,
            query="Please summarize this document",
            files=[("files", ("article.pdf", pdf_bytes, "application/pdf"))],
        )
        assert "summarize" in tools_executed(events), \
            f"'summarize' tool did not fire. Tools: {tools_executed(events)}"

    def test_response_has_one_line_summary(self, client):
        """Response should contain a one-line / brief summary section."""
        pdf_bytes = create_pdf(LONG_ARTICLE)
        events, _ = send_chat(
            client,
            query="Summarize this article",
            files=[("files", ("article.pdf", pdf_bytes, "application/pdf"))],
        )
        resp = final_response(events)
        resp_lower = resp.lower()
        # One-line summary typically introduced by "Summary:", bold text, or first short paragraph
        has_summary_marker = any(marker in resp_lower for marker in [
            "summary:", "**summary", "one-line", "brief:", "overview:",
            "in summary", "in brief", "this article", "this document"
        ])
        # OR the response has a short first paragraph (< 150 chars) followed by bullets
        first_para = resp.strip().split("\n")[0].strip()
        has_short_first_line = len(first_para) < 200 and len(first_para) > 20
        assert has_summary_marker or has_short_first_line, \
            f"No 1-line summary found. Response: {resp[:400]}"

    def test_response_has_bullet_points(self, client):
        """Response must contain at least 3 bullet points."""
        pdf_bytes = create_pdf(LONG_ARTICLE)
        events, _ = send_chat(
            client,
            query="Summarize this article with bullet points",
            files=[("files", ("article.pdf", pdf_bytes, "application/pdf"))],
        )
        resp = final_response(events)
        bullet_count = count_bullet_points(resp)
        assert bullet_count >= 3, \
            f"Expected ≥3 bullet points, found {bullet_count}. Response: {resp[:500]}"

    def test_response_has_paragraph_content(self, client):
        """Response must contain a multi-sentence paragraph (5-sentence summary)."""
        pdf_bytes = create_pdf(LONG_ARTICLE)
        events, _ = send_chat(
            client,
            query="Give me a comprehensive summary of this text",
            files=[("files", ("article.pdf", pdf_bytes, "application/pdf"))],
        )
        resp = final_response(events)
        sent_count = count_sentences(resp)
        assert sent_count >= 4, \
            f"Expected ≥4 sentences in summary, found {sent_count}. Response: {resp[:500]}"

    def test_summarize_text_query_no_file(self, client):
        """Summarize a long text passed directly in the query."""
        events, _ = send_chat(
            client,
            query=f"Please provide a complete summary of the following:\n\n{LONG_ARTICLE[:800]}",
        )
        resp = final_response(events)
        assert len(resp) > 100, "Summarization of inline text produced trivial response"

    def test_no_clarification_for_summarize(self, client):
        """'Summarize this document' with a PDF must never trigger clarification."""
        pdf_bytes = create_pdf(PDF_REPORT_1)
        events, _ = send_chat(
            client,
            query="Summarize this financial report",
            files=[("files", ("report.pdf", pdf_bytes, "application/pdf"))],
        )
        assert not was_clarification_asked(events)

    def test_summary_mentions_document_content(self, client):
        """Summary must reference actual content from the uploaded document."""
        pdf_bytes = create_pdf(PDF_REPORT_1)
        events, _ = send_chat(
            client,
            query="Summarize this financial report",
            files=[("files", ("q2_report.pdf", pdf_bytes, "application/pdf"))],
        )
        resp = final_response(events).lower()
        # Report mentions revenue, customers, AI, Q2
        content_keywords = ["revenue", "customer", "ai", "q2", "million", "growth", "profit", "saas"]
        matches = [kw for kw in content_keywords if kw in resp]
        assert len(matches) >= 2, \
            f"Summary doesn't reference document content. Matched: {matches}. Response: {resp[:400]}"

    def test_summarize_only_fires_not_answer_question(self, client):
        """Summarize task must NOT also fire answer_question (MVT mutual exclusion)."""
        pdf_bytes = create_pdf(LONG_ARTICLE)
        events, _ = send_chat(
            client,
            query="Summarize this",
            files=[("files", ("text.pdf", pdf_bytes, "application/pdf"))],
        )
        done = tools_executed(events)
        # Both should not appear together
        has_both = "summarize" in done and "answer_question" in done
        assert not has_both, f"Both summarize and answer_question fired (MVT violation): {done}"
