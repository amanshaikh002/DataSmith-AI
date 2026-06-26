import re
from typing import Optional
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, VideoUnavailable


YOUTUBE_ID_RE = re.compile(
    r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_\-]{11})"
)


def extract_video_id(url: str) -> Optional[str]:
    match = YOUTUBE_ID_RE.search(url)
    return match.group(1) if match else None


def _fetch_video_metadata(video_id: str) -> dict:
    """
    Fallback when transcript API is blocked (common on cloud IPs).
    Uses YouTube's oEmbed endpoint (datacenter-friendly) + page scrape for description.
    """
    import httpx

    title = ""
    author = ""
    description = ""

    # 1. oEmbed — public, no auth, works from datacenter IPs
    try:
        oe_url = (
            f"https://www.youtube.com/oembed"
            f"?url=https://www.youtube.com/watch?v={video_id}&format=json"
        )
        resp = httpx.get(oe_url, timeout=10, follow_redirects=True)
        if resp.status_code == 200:
            data = resp.json()
            title = data.get("title", "")
            author = data.get("author_name", "")
    except Exception:
        pass

    # 2. Page scrape for shortDescription in YouTube's initial data JSON
    try:
        page_resp = httpx.get(
            f"https://www.youtube.com/watch?v={video_id}",
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"},
            follow_redirects=True,
        )
        if page_resp.status_code == 200:
            html = page_resp.text
            m = re.search(r'"shortDescription":"((?:[^"\\]|\\.)*)"', html)
            if m:
                description = (
                    m.group(1)
                    .replace("\\n", "\n")
                    .replace('\\"', '"')
                    .replace("\\\\", "\\")
                    [:1500]
                )
    except Exception:
        pass

    if not title and not description:
        return {}

    parts = []
    if title:
        parts.append(f"Video Title: {title}")
    if author:
        parts.append(f"Creator: {author}")
    if description:
        parts.append(f"Description:\n{description}")

    return {
        "video_id": video_id,
        "transcript": "\n\n".join(parts),
        "duration_seconds": 0,
        "source": "page_metadata",
    }


def fetch_youtube_transcript(url: str) -> dict:
    """Fetch transcript for a YouTube video URL, with metadata fallback."""
    video_id = extract_video_id(url)
    if not video_id:
        return {"error": f"Could not extract video ID from URL: {url}"}

    # Primary: transcript API
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        full_text = " ".join(entry["text"] for entry in transcript_list)
        duration = (
            transcript_list[-1]["start"] + transcript_list[-1]["duration"]
            if transcript_list
            else 0
        )
        return {
            "video_id": video_id,
            "transcript": full_text,
            "duration_seconds": round(duration),
            "source": "transcript",
        }
    except NoTranscriptFound:
        pass  # fall through to metadata fallback
    except VideoUnavailable:
        return {"error": f"Video {video_id} is unavailable or private."}
    except Exception:
        pass  # network/IP block — fall through to metadata fallback

    # Fallback: oEmbed + page scrape
    metadata = _fetch_video_metadata(video_id)
    if metadata:
        return metadata

    return {
        "error": (
            f"Could not fetch transcript or metadata for video {video_id}. "
            "YouTube may block automated access from this server's IP."
        )
    }
