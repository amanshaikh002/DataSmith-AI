"""
Tool dispatcher: maps tool names from the agent plan to actual functions.
"""
import asyncio
from typing import Any

from .youtube import fetch_youtube_transcript
from .fetcher import fetch_url
from .tasks import summarize, analyze_sentiment, explain_code, answer_question, compare_content, compare_multiple


def run_tool(tool_name: str, state: dict) -> Any:
    """Execute a named tool using the current agent state as context."""
    extracted = state.get("extracted_texts", {})
    combined_text = "\n\n".join(extracted.values())
    query = state.get("user_query", "")
    rag_context = state.get("rag_context", "")
    urls = state.get("detected_urls", [])

    if tool_name == "extract_text":
        # Already done in extract_inputs_node; return a summary
        return {"files": list(extracted.keys()), "total_chars": sum(len(v) for v in extracted.values())}

    elif tool_name == "fetch_youtube_transcript":
        yt_urls = [u for u in urls if "youtube" in u or "youtu.be" in u]
        if not yt_urls:
            return {"error": "No YouTube URL detected in input."}
        results = {}
        for url in yt_urls:
            results[url] = fetch_youtube_transcript(url)
        # Store transcript in state for synthesize node
        for url, res in results.items():
            if "transcript" in res:
                state["extracted_texts"][f"youtube:{url}"] = res["transcript"]
        return results

    elif tool_name == "fetch_url":
        non_yt = [u for u in urls if "youtube" not in u and "youtu.be" not in u]
        if not non_yt:
            return {"error": "No non-YouTube URL detected."}
        loop = asyncio.new_event_loop()
        results = {url: loop.run_until_complete(fetch_url(url)) for url in non_yt}
        loop.close()
        return results

    elif tool_name == "summarize":
        text = combined_text or rag_context

        # Detect error/failure strings — do not summarize them
        _error_prefixes = (
            "[Extraction failed:",
            "[Audio extraction error:",
            "[Audio contains silence",
            "[Audio transcription produced",
        )
        text_is_error = not text or any(text.strip().startswith(p) for p in _error_prefixes)

        if text_is_error:
            # Check if this was a failed/silent audio transcription
            audio_meta = state.get("_audio_metadata", {})
            if audio_meta:
                first_meta = next(iter(audio_meta.values()), {})
                vad = first_meta.get("vad", "unknown")
                duration = first_meta.get("duration_s", 0)
                lang = first_meta.get("language", "unknown")
                if vad == "silence":
                    return {
                        "one_line": "No speech detected in the audio file.",
                        "bullets": [
                            "The audio file appears to contain silence or no audible speech",
                            f"Audio duration: {duration}s — VAD found no voice activity",
                            "Please upload an audio file with clear spoken content",
                        ],
                        "five_sentences": (
                            f"The uploaded audio file ({duration}s) was processed by Whisper's speech recognition. "
                            "Voice Activity Detection (VAD) found no meaningful audio energy above the silence threshold. "
                            "This typically means the file is silent, contains only background noise, or the volume is too low. "
                            "Whisper's transcription was skipped to avoid hallucinated output on silent audio. "
                            "Please verify the audio file contains audible speech and re-upload."
                        ),
                    }
                elif "error" in vad:
                    return {
                        "one_line": "Audio processing encountered an error.",
                        "bullets": [
                            f"VAD status: {vad}",
                            "The audio file could not be fully decoded",
                            "Try converting to WAV (16kHz, mono) before uploading",
                        ],
                        "five_sentences": (
                            "The audio file could not be successfully processed by the transcription pipeline. "
                            f"The error type was: {vad}. "
                            "This may be due to an unsupported codec, corrupted file, or missing ffmpeg. "
                            "The system attempted to recover gracefully and returned this fallback summary. "
                            "Converting to a standard WAV format (16kHz, mono, 16-bit) typically resolves this."
                        ),
                    }
            return {
                "one_line": "No content available to summarize.",
                "bullets": ["No text was extracted", "Please verify the file has readable content", "Try uploading a different file"],
                "five_sentences": "No text content was available for summarization. The uploaded file may be empty, unreadable, or in an unsupported format. The extraction pipeline processed the file but returned no usable text. Please check the file contents and try again with a different file. If the issue persists, try converting the file to a standard format.",
            }
        return summarize(text)

    elif tool_name == "analyze_sentiment":
        text = combined_text or rag_context
        if not text:
            return {"error": "No text for sentiment analysis."}
        return analyze_sentiment(text)

    elif tool_name == "explain_code":
        return explain_code(combined_text or query)

    elif tool_name == "answer_question":
        context = rag_context or combined_text
        return answer_question(query, context)

    elif tool_name == "compare_content":
        file_types = state.get("file_types", {})
        files = list(extracted.items())
        if len(files) > 2:
            sources = [
                {"label": fn, "modality": file_types.get(fn, "text"), "text": txt}
                for fn, txt in files
            ]
            return compare_multiple(sources)
        elif len(files) == 2:
            return compare_content(files[0][1], files[1][1], files[0][0], files[1][0])
        elif len(files) == 1:
            return compare_content(files[0][1], query, files[0][0], "User query")
        return {"error": "Need at least two content sources to compare."}

    else:
        return {"error": f"Unknown tool: {tool_name}"}
