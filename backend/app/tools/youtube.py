import re
from typing import Optional
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, VideoUnavailable


YOUTUBE_ID_RE = re.compile(
    r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_\-]{11})"
)


def extract_video_id(url: str) -> Optional[str]:
    match = YOUTUBE_ID_RE.search(url)
    return match.group(1) if match else None


def fetch_youtube_transcript(url: str) -> dict:
    """Fetch transcript for a YouTube video URL."""
    video_id = extract_video_id(url)
    if not video_id:
        return {"error": f"Could not extract video ID from URL: {url}"}
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        full_text = " ".join(entry["text"] for entry in transcript_list)
        duration = transcript_list[-1]["start"] + transcript_list[-1]["duration"] if transcript_list else 0
        return {
            "video_id": video_id,
            "transcript": full_text,
            "duration_seconds": round(duration),
        }
    except NoTranscriptFound:
        return {"error": f"No transcript available for video {video_id}. Auto-captions may be disabled."}
    except VideoUnavailable:
        return {"error": f"Video {video_id} is unavailable or private."}
    except Exception as exc:
        return {"error": f"Transcript fetch failed: {exc}"}
