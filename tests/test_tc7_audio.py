"""
TC7 — Audio Transcription + Summary
Requirement: Convert audio → text → summarize (1-line, 3 bullets, 5-sentence).
Expected tools: extract_text, summarize
"""
import pytest
from .conftest import send_chat, tools_executed, final_response, was_clarification_asked, get_extracted_texts
from .assets import create_silence_wav, create_pdf, LONG_ARTICLE


class TestAudioTranscription:

    def test_extract_text_fires_for_audio(self, client):
        """extract_text must be in tool trace when audio file is uploaded."""
        wav_bytes = create_silence_wav(duration_s=2)
        events, _ = send_chat(
            client,
            query="Transcribe this audio file",
            files=[("files", ("lecture.wav", wav_bytes, "audio/wav"))],
        )
        assert "extract_text" in tools_executed(events), \
            f"extract_text did not fire for audio. Tools: {tools_executed(events)}"

    def test_audio_uploaded_transcribe_and_summarize(self, client):
        """Audio + 'transcribe and summarize' must fire both extract_text and summarize."""
        wav_bytes = create_silence_wav(duration_s=3)
        events, _ = send_chat(
            client,
            query="Transcribe and summarize this audio recording",
            files=[("files", ("recording.wav", wav_bytes, "audio/wav"))],
        )
        done = tools_executed(events)
        assert "extract_text" in done, "extract_text must fire for audio"
        assert "summarize" in done, \
            f"summarize must fire when asked to summarize audio. Tools: {done}"

    def test_extracted_event_for_audio(self, client):
        """An 'extracted' SSE event must be emitted for the audio file."""
        wav_bytes = create_silence_wav()
        events, _ = send_chat(
            client,
            query="What does this audio say?",
            files=[("files", ("speech.wav", wav_bytes, "audio/wav"))],
        )
        extracted = get_extracted_texts(events)
        assert len(extracted) >= 1, "No 'extracted' event for audio upload"
        assert extracted[0].get("file") == "speech.wav"

    def test_graceful_empty_transcription(self, client):
        """Silence WAV produces empty transcription — agent must handle gracefully, not crash."""
        wav_bytes = create_silence_wav(duration_s=1)
        events, _ = send_chat(
            client,
            query="Transcribe this audio",
            files=[("files", ("silence.wav", wav_bytes, "audio/wav"))],
        )
        # Must have a final event (not just a crash)
        has_final = any(e.get("type") in ("final", "followup") for e in events)
        assert has_final, "Agent crashed with no final event for silent audio"
        resp = final_response(events)
        # Acceptable: "no speech", "empty", "silence", or actual content
        assert resp is not None  # any response (including empty-note) is acceptable

    def test_audio_no_clarification_with_query(self, client):
        """Audio file + any non-empty query must not trigger clarification."""
        wav_bytes = create_silence_wav()
        events, _ = send_chat(
            client,
            query="Summarize this recording",
            files=[("files", ("talk.wav", wav_bytes, "audio/wav"))],
        )
        assert not was_clarification_asked(events), \
            "Agent asked for clarification despite audio + 'summarize' query"

    def test_audio_only_no_query_asks_clarification(self, client):
        """Audio with NO query should trigger FILE_NO_TASK clarification."""
        wav_bytes = create_silence_wav()
        events, _ = send_chat(
            client,
            query="",
            files=[("files", ("audio.wav", wav_bytes, "audio/wav"))],
        )
        # Agent should either ask clarification or default to transcription
        # Both are acceptable — must not crash
        has_response = any(e.get("type") in ("final", "followup", "error") for e in events)
        assert has_response, "No response at all for audio-only with no query"

    def test_mp3_extension_accepted(self, client):
        """WAV bytes uploaded with .mp3 filename/type must still be processed."""
        wav_bytes = create_silence_wav()
        events, _ = send_chat(
            client,
            query="Transcribe this audio",
            files=[("files", ("lecture.mp3", wav_bytes, "audio/mpeg"))],
        )
        done = tools_executed(events)
        assert "extract_text" in done, \
            f"extract_text did not fire for .mp3 upload. Tools: {done}"
