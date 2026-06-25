"""
TC2 — YouTube Transcript Fetching
Requirement: Detect YouTube URL anywhere in any input → fetch transcript (or fallback).
Expected tools: fetch_youtube_transcript
"""
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked, get_extracted_texts
from .assets import create_pdf, YOUTUBE_URL, INVOICE_TEXT


class TestYouTubeTranscript:

    def test_yt_url_in_query_triggers_fetch(self, client):
        """YouTube URL in plain text query must trigger fetch_youtube_transcript."""
        events, latency = send_chat(
            client,
            query=f"Please summarize this YouTube video: {YOUTUBE_URL}",
        )
        done_tools = tools_executed(events)
        assert "fetch_youtube_transcript" in done_tools, \
            f"fetch_youtube_transcript not fired. Tools: {done_tools}"

    def test_yt_url_detected_without_explicit_instruction(self, client):
        """URL alone (no 'summarize' keyword) should still trigger transcript fetch."""
        events, _ = send_chat(
            client,
            query=f"What is this about? {YOUTUBE_URL}",
        )
        done_tools = tools_executed(events)
        assert "fetch_youtube_transcript" in done_tools, \
            f"URL not detected without explicit instruction. Tools: {done_tools}"

    def test_yt_url_embedded_in_pdf_triggers_fetch(self, client):
        """YouTube URL inside a PDF document must be detected and fetched."""
        pdf_text = f"""
        Research Notes - Video Reference
        For more information, watch the tutorial at:
        {YOUTUBE_URL}
        This video explains the concept in detail.
        Please summarize the video content.
        """
        pdf_bytes = create_pdf(pdf_text)
        events, _ = send_chat(
            client,
            query="Summarize the YouTube video mentioned in this document",
            files=[("files", ("notes.pdf", pdf_bytes, "application/pdf"))],
        )
        done_tools = tools_executed(events)
        assert "fetch_youtube_transcript" in done_tools, \
            f"URL in PDF not detected. Tools executed: {done_tools}"

    def test_response_not_empty_after_fetch(self, client):
        """After fetching a YouTube transcript, response must be non-trivial."""
        events, _ = send_chat(
            client,
            query=f"Summarize this video: {YOUTUBE_URL}",
        )
        resp = final_response(events)
        assert len(resp) > 50, \
            f"Response too short after YouTube fetch. Got: '{resp[:200]}'"

    def test_fallback_message_for_inaccessible_video(self, client):
        """If transcript unavailable, agent must return a helpful fallback — not crash."""
        bad_url = "https://www.youtube.com/watch?v=INVALID00000"
        events, _ = send_chat(
            client,
            query=f"Summarize: {bad_url}",
        )
        # Should not crash — should return either a response or an error event
        has_final = any(e.get("type") in ("final", "error") for e in events)
        assert has_final, "Agent crashed with no final/error event for invalid YouTube URL"
        resp = final_response(events)
        if resp:
            assert len(resp) > 0  # any response is acceptable

    def test_no_clarification_for_yt_query(self, client):
        """YouTube URL + summarize instruction must never trigger clarification."""
        events, _ = send_chat(
            client,
            query=f"Summarize this video for me: {YOUTUBE_URL}",
        )
        assert not was_clarification_asked(events), \
            "Agent asked for clarification despite clear YouTube summarize instruction"

    def test_yt_and_pdf_chain(self, client):
        """Cross-input: PDF + embedded YT URL → extract_text AND fetch_youtube_transcript both fire."""
        pdf_text = f"Check this resource: {YOUTUBE_URL}\nThis is a study guide about AI and technology."
        pdf_bytes = create_pdf(pdf_text)
        events, _ = send_chat(
            client,
            query="Hit the YouTube URL in this PDF and summarize the video",
            files=[("files", ("study_guide.pdf", pdf_bytes, "application/pdf"))],
        )
        done_tools = tools_executed(events)
        assert "extract_text" in done_tools, "extract_text must fire for PDF"
        assert "fetch_youtube_transcript" in done_tools, \
            "fetch_youtube_transcript must fire when URL found in PDF"
