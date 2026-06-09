import re

YOUTUBE_URL_RE = re.compile(
    r"(https?://)?(www\.)?(youtube\.com|youtu\.be)/",
    re.IGNORECASE,
)


def is_url(text: str) -> bool:
    return text.strip().lower().startswith(("http://", "https://"))


def is_youtube_url(text: str) -> bool:
    return bool(YOUTUBE_URL_RE.search(text.strip()))


def is_playlist_url(text: str) -> bool:
    return "list=" in text.strip().lower()


def build_query(text: str) -> str:
    """URL передаём как есть, текстовый запрос ищем через yt-dlp."""
    query = text.strip()
    if is_url(query):
        return query
    return f"ytsearch1:{query}"
