import urllib.request
from dataclasses import dataclass, field


@dataclass
class TrackInfo:
    index: int
    title: str
    artist: str = ""
    video_id: str = ""
    status: str = "pending"


@dataclass
class DownloadTaskInfo:
    query: str
    is_playlist: bool
    title: str
    thumbnail_url: str = ""
    tracks: list = field(default_factory=list)
    thumbnail_data: bytes = b""

    @property
    def total_tracks(self) -> int:
        return len(self.tracks) if self.tracks else 1


def clean_artist(name: str) -> str:
    if not name:
        return "Unknown"
    if name.endswith(" - Topic"):
        return name[:-8].strip()
    return name.strip()


def fetch_thumbnail(url: str) -> bytes:
    if not url:
        return b""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.read()
    except Exception:
        return b""


def fetch_task_info(query: str, original_input: str) -> DownloadTaskInfo:
    import yt_dlp

    opts = {
        "extract_flat": "in_playlist",
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
    }

    proxy = ""
    try:
        from core.config_manager import ConfigManager

        proxy = (ConfigManager.load().get("proxy") or "").strip()
        if proxy:
            opts["proxy"] = proxy
    except Exception:
        pass

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(query, download=False)

    if not info:
        return DownloadTaskInfo(
            query=query,
            is_playlist=False,
            title=original_input,
            tracks=[TrackInfo(index=1, title=original_input)],
        )

    is_playlist = info.get("_type") == "playlist" or bool(info.get("entries"))
    thumbnail_url = info.get("thumbnail") or ""
    if not thumbnail_url:
        thumbs = info.get("thumbnails") or []
        if thumbs:
            thumbnail_url = thumbs[-1].get("url", "")

    if is_playlist:
        title = info.get("title") or "Плейлист"
        tracks = []
        for entry in info.get("entries") or []:
            if not entry:
                continue
            tracks.append(
                TrackInfo(
                    index=len(tracks) + 1,
                    title=entry.get("title") or f"Трек {len(tracks) + 1}",
                    artist=clean_artist(entry.get("uploader") or entry.get("channel") or ""),
                    video_id=entry.get("id") or "",
                )
            )
        if not tracks:
            tracks = [TrackInfo(index=1, title=title)]
        task = DownloadTaskInfo(
            query=query,
            is_playlist=True,
            title=title,
            thumbnail_url=thumbnail_url,
            tracks=tracks,
        )
    else:
        artist = clean_artist(
            info.get("artist") or info.get("uploader") or info.get("channel") or ""
        )
        track_title = info.get("title") or original_input
        task = DownloadTaskInfo(
            query=query,
            is_playlist=False,
            title=track_title,
            thumbnail_url=thumbnail_url,
            tracks=[
                TrackInfo(
                    index=1,
                    title=track_title,
                    artist=artist,
                    video_id=info.get("id") or "",
                )
            ],
        )

    task.thumbnail_data = fetch_thumbnail(task.thumbnail_url)
    return task
