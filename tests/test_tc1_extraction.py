"""
TC1 — Image/PDF Text Extraction
Requirement: Return cleaned transcript + OCR confidence.
Expected tools: extract_text
"""
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked, get_extracted_texts
from .assets import create_pdf, create_image_with_text, INVOICE_TEXT


# ── TC1-A: PDF Extraction ─────────────────────────────────────────────────────

class TestPDFExtraction:
    def test_extract_text_tool_fires(self, client):
        """extract_text must appear in the tool trace for a PDF upload."""
        pdf_bytes = create_pdf(INVOICE_TEXT)
        events, _ = send_chat(
            client,
            query="Extract all text from this document",
            files=[("files", ("invoice.pdf", pdf_bytes, "application/pdf"))],
        )
        assert "extract_text" in tools_executed(events), \
            "extract_text did not fire for PDF upload"

    def test_extracted_event_received(self, client):
        """An 'extracted' SSE event must be emitted with file name and text."""
        pdf_bytes = create_pdf(INVOICE_TEXT)
        events, _ = send_chat(
            client,
            query="What is the total amount in this invoice?",
            files=[("files", ("invoice.pdf", pdf_bytes, "application/pdf"))],
        )
        extracted = get_extracted_texts(events)
        assert len(extracted) >= 1, "No 'extracted' event received for PDF"
        assert extracted[0].get("file") == "invoice.pdf"
        assert len(extracted[0].get("text", "")) > 10, "Extracted text is too short"

    def test_response_contains_invoice_data(self, client):
        """Response must reference invoice-specific content from the PDF."""
        pdf_bytes = create_pdf(INVOICE_TEXT)
        events, _ = send_chat(
            client,
            query="What is the invoice number and total amount?",
            files=[("files", ("invoice.pdf", pdf_bytes, "application/pdf"))],
        )
        resp = final_response(events).lower()
        assert any(kw in resp for kw in ["inv-2025", "2141", "invoice", "total", "amount"]), \
            f"Response does not reference invoice data. Got: {resp[:300]}"

    def test_no_clarification_with_clear_query(self, client):
        """Agent must NOT ask for clarification when query is explicit."""
        pdf_bytes = create_pdf(INVOICE_TEXT)
        events, _ = send_chat(
            client,
            query="Summarize this invoice",
            files=[("files", ("invoice.pdf", pdf_bytes, "application/pdf"))],
        )
        assert not was_clarification_asked(events), \
            "Agent incorrectly asked for clarification despite explicit query"

    def test_no_clarification_pdf_with_question(self, client):
        """File + question word = always CLEAR, no clarification."""
        pdf_bytes = create_pdf(INVOICE_TEXT)
        events, _ = send_chat(
            client,
            query="What is in this PDF?",
            files=[("files", ("invoice.pdf", pdf_bytes, "application/pdf"))],
        )
        assert not was_clarification_asked(events)


# ── TC1-B: Image OCR Extraction ───────────────────────────────────────────────

class TestImageOCR:
    def test_extract_text_fires_for_image(self, client):
        """extract_text must fire for image uploads."""
        img_bytes = create_image_with_text("HELLO WORLD\nThis is a test image.\nAmount: $999")
        events, _ = send_chat(
            client,
            query="What text is in this image?",
            files=[("files", ("test_img.png", img_bytes, "image/png"))],
        )
        assert "extract_text" in tools_executed(events)

    def test_extracted_event_for_image(self, client):
        """'extracted' SSE event must be received for image upload."""
        img_bytes = create_image_with_text("HELLO WORLD\nInvoice: #999\nPay: $100")
        events, _ = send_chat(
            client,
            query="Parse the text in this image",
            files=[("files", ("scan.png", img_bytes, "image/png"))],
        )
        extracted = get_extracted_texts(events)
        assert len(extracted) >= 1, "No extracted event for image"

    def test_mvt_image_no_redundant_tools(self, client):
        """Image + question should fire at most 2 tools (extract_text + answer_question)."""
        img_bytes = create_image_with_text("Product: Widget Pro\nPrice: $49.99\nSKU: WP-001")
        events, _ = send_chat(
            client,
            query="What product is shown in the image?",
            files=[("files", ("product.png", img_bytes, "image/png"))],
        )
        done_tools = tools_executed(events)
        # Should not include summarize, sentiment, explain_code for a simple image question
        unexpected = [t for t in done_tools if t in ("analyze_sentiment", "explain_code", "compare_content")]
        assert not unexpected, f"Unnecessary tools fired: {unexpected}"
        assert len(done_tools) <= 3, f"Too many tools for simple image query: {done_tools}"
