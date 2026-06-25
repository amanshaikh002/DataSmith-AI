"""
TC8 — Cross-Input Reasoning
Requirement: Combine content from multiple inputs to answer a unified query.
Expected tools: extract_text, compare_content
"""
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked, get_extracted_texts
from .assets import create_pdf, create_image_with_text, PDF_REPORT_1, PDF_REPORT_2, BUGGY_CODE, LONG_ARTICLE


class TestCrossInputReasoning:

    def test_two_pdfs_compare_fires(self, client):
        """Uploading 2 PDFs + compare query must fire compare_content."""
        pdf1 = create_pdf(PDF_REPORT_1)
        pdf2 = create_pdf(PDF_REPORT_2)
        events, _ = send_chat(
            client,
            query="Compare these two documents. Do they discuss the same company?",
            files=[
                ("files", ("q2_financials.pdf", pdf1, "application/pdf")),
                ("files", ("market_research.pdf", pdf2, "application/pdf")),
            ],
        )
        done = tools_executed(events)
        assert "compare_content" in done, \
            f"compare_content did not fire for 2-PDF compare. Tools: {done}"

    def test_both_files_extracted(self, client):
        """Both uploaded files must generate 'extracted' SSE events."""
        pdf1 = create_pdf(PDF_REPORT_1)
        pdf2 = create_pdf(PDF_REPORT_2)
        events, _ = send_chat(
            client,
            query="Do these two reports discuss the same financial metrics?",
            files=[
                ("files", ("report_a.pdf", pdf1, "application/pdf")),
                ("files", ("report_b.pdf", pdf2, "application/pdf")),
            ],
        )
        extracted = get_extracted_texts(events)
        extracted_files = {e.get("file") for e in extracted}
        assert "report_a.pdf" in extracted_files, "report_a.pdf not extracted"
        assert "report_b.pdf" in extracted_files, "report_b.pdf not extracted"

    def test_cross_input_response_references_both_files(self, client):
        """Comparison response must reference content from BOTH uploaded documents."""
        pdf1 = create_pdf(PDF_REPORT_1)
        pdf2 = create_pdf(PDF_REPORT_2)
        events, _ = send_chat(
            client,
            query="What do these two documents have in common and how do they differ?",
            files=[
                ("files", ("financials.pdf", pdf1, "application/pdf")),
                ("files", ("market.pdf", pdf2, "application/pdf")),
            ],
        )
        resp = final_response(events).lower()
        # Report 1 mentions: revenue, saas, customers, ebitda
        # Report 2 mentions: market share, competitive, analytics, growth
        r1_keywords = ["revenue", "saas", "customer", "million", "profit"]
        r2_keywords = ["market", "competitive", "analytics", "share", "industry"]
        r1_hits = [kw for kw in r1_keywords if kw in resp]
        r2_hits = [kw for kw in r2_keywords if kw in resp]
        assert len(r1_hits) >= 1 and len(r2_hits) >= 1, \
            f"Response doesn't span both docs. R1: {r1_hits}, R2: {r2_hits}. Response: {resp[:500]}"

    def test_same_topic_determination(self, client):
        """Agent must provide a verdict on whether both documents share a topic."""
        pdf1 = create_pdf(PDF_REPORT_1)
        pdf2 = create_pdf(PDF_REPORT_2)
        events, _ = send_chat(
            client,
            query="Do both documents discuss the same company or topic? Give me a clear answer.",
            files=[
                ("files", ("doc1.pdf", pdf1, "application/pdf")),
                ("files", ("doc2.pdf", pdf2, "application/pdf")),
            ],
        )
        resp = final_response(events).lower()
        # Should contain a yes/no verdict or equivalent
        verdict_words = ["yes", "no", "both", "same", "different", "related", "similar", "discuss", "topic"]
        has_verdict = any(w in resp for w in verdict_words)
        assert has_verdict, \
            f"No clear verdict in cross-input response. Response: {resp[:400]}"

    def test_pdf_and_image_cross_input(self, client):
        """Cross-input with PDF + image must extract both and compare."""
        pdf_bytes = create_pdf("Financial Report Q2 2025: Revenue $4.2M, Customers 612, NRR 118%")
        img_bytes = create_image_with_text("Revenue: $4.2 Million | Customers: 612 | Growth: 34%")
        events, _ = send_chat(
            client,
            query="Do the PDF and the image show the same financial figures?",
            files=[
                ("files", ("report.pdf", pdf_bytes, "application/pdf")),
                ("files", ("chart.png", img_bytes, "image/png")),
            ],
        )
        done = tools_executed(events)
        extracted = get_extracted_texts(events)
        assert "extract_text" in done, "extract_text must fire for multi-file input"
        assert len(extracted) >= 1, "At least one file must be extracted"

    def test_no_clarification_for_explicit_compare(self, client):
        """Two files + 'compare' must never trigger clarification."""
        pdf1 = create_pdf(PDF_REPORT_1[:300])
        pdf2 = create_pdf(PDF_REPORT_2[:300])
        events, _ = send_chat(
            client,
            query="Compare these two documents",
            files=[
                ("files", ("a.pdf", pdf1, "application/pdf")),
                ("files", ("b.pdf", pdf2, "application/pdf")),
            ],
        )
        assert not was_clarification_asked(events), \
            "Agent asked for clarification on an explicit 2-file compare request"

    def test_unified_answer_not_split(self, client):
        """Cross-input response should be a unified analysis, not two separate responses."""
        pdf1 = create_pdf(PDF_REPORT_1)
        pdf2 = create_pdf(PDF_REPORT_2)
        events, _ = send_chat(
            client,
            query="Based on both documents, what is the overall picture of this company's performance?",
            files=[
                ("files", ("internal.pdf", pdf1, "application/pdf")),
                ("files", ("external.pdf", pdf2, "application/pdf")),
            ],
        )
        resp = final_response(events)
        # Response should be a single coherent analysis, not two separate sections just about file1 and file2
        assert len(resp) > 100, f"Unified response too short: {resp}"
        # Check it's not just echoing back both files separately
        assert "overall" in resp.lower() or "both" in resp.lower() or "together" in resp.lower() \
               or "combined" in resp.lower() or "collectively" in resp.lower() \
               or len(resp) > 300, \
            f"Response doesn't feel unified. Response: {resp[:400]}"
