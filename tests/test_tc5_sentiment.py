"""
TC5 — Sentiment Analysis
Requirement: Label + confidence + one-line justification.
Expected tools: analyze_sentiment
"""
import re
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked
from .assets import NEGATIVE_REVIEW, POSITIVE_REVIEW


def extract_confidence(text: str) -> float | None:
    """Try to extract a confidence value (percentage or decimal) from response text."""
    # Match patterns like "95%", "0.95", "confidence: 0.9", "90% confidence"
    patterns = [
        r"(\d{1,3})\s*%",                    # "95%"
        r"confidence[:\s]+(\d+\.?\d*)",       # "confidence: 0.9"
        r"(\d+\.?\d+)\s*confidence",          # "0.95 confidence"
        r"\b(0\.\d+)\b",                      # bare "0.92"
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = float(m.group(1))
            if val > 1:
                val /= 100  # convert percentage to decimal
            return val
    return None


def has_sentiment_label(text: str, expected: str) -> bool:
    """Check if the expected sentiment label appears in the response."""
    t = text.lower()
    if expected == "negative":
        return any(w in t for w in ["negative", "unfavorable", "adverse", "poor sentiment", "dissatisfied"])
    if expected == "positive":
        return any(w in t for w in ["positive", "favorable", "satisfied", "good sentiment", "happy"])
    if expected == "neutral":
        return "neutral" in t
    return False


class TestSentimentAnalysis:

    def test_sentiment_tool_fires_explicit(self, client):
        """analyze_sentiment must fire when user explicitly requests sentiment analysis."""
        events, _ = send_chat(
            client,
            query=f"Perform sentiment analysis on this review:\n\n{NEGATIVE_REVIEW}",
        )
        assert "analyze_sentiment" in tools_executed(events), \
            f"analyze_sentiment did not fire. Tools: {tools_executed(events)}"

    def test_negative_sentiment_detected(self, client):
        """Negative review must be classified as negative."""
        events, _ = send_chat(
            client,
            query=f"What is the sentiment of this review?\n\n{NEGATIVE_REVIEW}",
        )
        resp = final_response(events)
        assert has_sentiment_label(resp, "negative"), \
            f"Negative review not detected as negative. Response: {resp[:400]}"

    def test_positive_sentiment_detected(self, client):
        """Positive review must be classified as positive."""
        events, _ = send_chat(
            client,
            query=f"Analyze the sentiment:\n\n{POSITIVE_REVIEW}",
        )
        resp = final_response(events)
        assert has_sentiment_label(resp, "positive"), \
            f"Positive review not detected as positive. Response: {resp[:400]}"

    def test_confidence_score_present(self, client):
        """Sentiment response must include a confidence value."""
        events, _ = send_chat(
            client,
            query=f"Sentiment analysis with confidence score:\n\n{NEGATIVE_REVIEW}",
        )
        resp = final_response(events)
        confidence = extract_confidence(resp)
        assert confidence is not None, \
            f"No confidence score found in sentiment response. Response: {resp[:400]}"
        assert 0.0 <= confidence <= 1.0, \
            f"Confidence value out of range [0,1]: {confidence}"

    def test_justification_present(self, client):
        """Response must include a textual justification for the sentiment."""
        events, _ = send_chat(
            client,
            query=f"Analyze sentiment and explain why:\n\n{NEGATIVE_REVIEW}",
        )
        resp = final_response(events)
        resp_lower = resp.lower()
        # Justification should mention reasons / because / due to / evidence from text
        justification_signals = [
            "because", "due to", "as a result", "the review", "the text",
            "mention", "express", "indicate", "suggest", "clearly", "evident",
            "author", "writer", "customer", "user"
        ]
        has_justification = any(sig in resp_lower for sig in justification_signals)
        assert has_justification, \
            f"No justification found in sentiment response. Response: {resp[:400]}"

    def test_no_clarification_on_explicit_sentiment_request(self, client):
        """Explicit sentiment analysis request must never trigger clarification."""
        events, _ = send_chat(
            client,
            query=f"What sentiment does this text express?\n\n{POSITIVE_REVIEW[:200]}",
        )
        assert not was_clarification_asked(events)

    def test_short_text_sentiment(self, client):
        """Short 1-sentence text must still produce valid sentiment output."""
        events, _ = send_chat(
            client,
            query='Analyze sentiment: "I absolutely love this product! Best purchase ever!"',
        )
        resp = final_response(events)
        assert has_sentiment_label(resp, "positive"), \
            f"Short positive text not classified correctly. Response: {resp[:300]}"

    def test_mvt_single_tool_for_text_sentiment(self, client):
        """Sentiment analysis on plain text (no file) should use minimal tools."""
        events, _ = send_chat(
            client,
            query=f"Sentiment analysis only:\n\n{POSITIVE_REVIEW[:300]}",
        )
        done = tools_executed(events)
        # Should not fire extract_text (no file), summarize, explain_code
        disallowed = [t for t in done if t in ("extract_text", "summarize", "explain_code", "compare_content")]
        assert not disallowed, \
            f"Unnecessary tools fired for plain-text sentiment: {disallowed}"
