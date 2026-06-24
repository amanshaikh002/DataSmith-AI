"""
Tool dispatcher: maps tool names from the agent plan to actual functions.
"""
import asyncio
from typing import Any

from .youtube import fetch_youtube_transcript
from .fetcher import fetch_url
from .tasks import summarize, analyze_sentiment, explain_code, answer_question, compare_content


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
        if not text:
            return {"error": "No text to summarize."}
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
        files = list(extracted.items())
        if len(files) >= 2:
            return compare_content(files[0][1], files[1][1], files[0][0], files[1][0])
        elif len(files) == 1:
            return compare_content(files[0][1], query, files[0][0], "User query")
        return {"error": "Need at least two content sources to compare."}

    else:
        return {"error": f"Unknown tool: {tool_name}"}
