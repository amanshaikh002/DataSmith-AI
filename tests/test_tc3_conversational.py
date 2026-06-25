"""
TC3 — Conversational Answering
Requirement: Friendly, helpful response for general questions (no files).
Expected tools: answer_question (or direct response)
"""
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked


QUESTIONS = [
    ("What is machine learning?", ["machine learning", "algorithm", "data", "model", "learn"]),
    ("Explain the difference between AI and machine learning", ["artificial intelligence", "machine learning", "subset", "ai"]),
    ("What is the capital of France?", ["paris"]),
    ("How does HTTPS work?", ["certificate", "encrypt", "tls", "ssl", "https", "secure"]),
    ("What are the benefits of Docker containers?", ["container", "isolat", "deploy", "portable", "docker"]),
]


class TestConversationalAnswering:

    def test_basic_factual_question(self, client):
        """Simple factual question must be answered correctly."""
        events, _ = send_chat(client, query="What is the capital of France?")
        resp = final_response(events).lower()
        assert "paris" in resp, f"Expected 'Paris' in response. Got: {resp[:300]}"

    def test_technical_explanation(self, client):
        """Technical question must produce a substantive explanation."""
        events, _ = send_chat(client, query="What is machine learning and how does it work?")
        resp = final_response(events)
        assert len(resp) > 100, f"Response too short for technical question: {resp[:200]}"
        resp_lower = resp.lower()
        assert any(kw in resp_lower for kw in ["learn", "data", "model", "algorithm", "train"]), \
            f"Response lacks ML terminology: {resp[:300]}"

    def test_no_files_no_clarification(self, client):
        """Clear conversational question with no files must never trigger clarification."""
        events, _ = send_chat(client, query="How do neural networks work?")
        assert not was_clarification_asked(events), \
            "Agent asked for clarification on a plain conversational question"

    def test_response_is_non_empty(self, client):
        """Every valid question must produce a non-empty response."""
        events, _ = send_chat(client, query="What is Python programming language?")
        resp = final_response(events)
        assert len(resp.strip()) > 20, f"Response is nearly empty: '{resp}'"

    def test_no_unnecessary_tools(self, client):
        """Conversational Q&A must not fire extraction or YT tools."""
        events, _ = send_chat(client, query="Explain recursion in programming")
        done_tools = tools_executed(events)
        disallowed = [t for t in done_tools if t in ("extract_text", "fetch_youtube_transcript", "fetch_url")]
        assert not disallowed, \
            f"Unnecessary tools fired for conversational query: {disallowed}"

    @pytest.mark.parametrize("question,expected_keywords", QUESTIONS)
    def test_parametrized_questions(self, client, question, expected_keywords):
        """Each question must produce a response containing at least one expected keyword."""
        events, _ = send_chat(client, query=question)
        resp = final_response(events).lower()
        has_keyword = any(kw.lower() in resp for kw in expected_keywords)
        assert has_keyword, \
            f"Response to '{question}' missing expected keywords {expected_keywords}. Got: {resp[:300]}"

    def test_friendly_greeting_handled(self, client):
        """Greeting-style input must get a response — not trigger an error."""
        events, _ = send_chat(client, query="Hello! Can you help me analyze documents?")
        resp = final_response(events)
        assert len(resp) > 10, "Greeting input produced no meaningful response"
        # Should not ask for clarification on a greeting + question
        assert not was_clarification_asked(events)

    def test_multi_sentence_response_for_complex_question(self, client):
        """Complex questions should produce multi-sentence responses."""
        events, _ = send_chat(
            client,
            query="What are the pros and cons of microservices architecture?"
        )
        resp = final_response(events)
        # At least 3 sentences
        sentences = [s.strip() for s in resp.replace("?", ".").replace("!", ".").split(".") if len(s.strip()) > 10]
        assert len(sentences) >= 3, \
            f"Expected ≥3 sentences for complex question. Got {len(sentences)}: {resp[:400]}"
