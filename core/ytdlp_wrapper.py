import os
import sys


class YtdlpCommandBuilder:
    def __init__(self, config):
        self.config = config
        self.python = sys.executable

    def _output_template(self, download_dir: str, is_playlist: bool) -> str:
        name_pattern = "%(artist,uploader,creator)s - %(title)s.%(ext)s"
        if is_playlist:
            return os.path.join(download_dir, "%(playlist_title)s", name_pattern)
        return os.path.join(download_dir, name_pattern)

    def build_command(self, query: str, is_playlist: bool = False) -> list:
        download_dir = os.path.normpath(
            self.config.get("default_download_dir", os.path.expanduser("~/Downloads/YouTubeSaver"))
        )
        os.makedirs(download_dir, exist_ok=True)

        args = [
            self.python,
            "-m",
            "yt_dlp",
            "-o",
            self._output_template(download_dir, is_playlist),
            "--newline",
            "--no-colors",
            "--retries",
            "10",
            "--fragment-retries",
            "10",
            "--socket-timeout",
            "30",
            "--ignore-errors",
        ]

        if is_playlist:
            args.append("--yes-playlist")
        else:
            args.append("--no-playlist")

        fmt = self.config.get("format", "mp3")
        args.extend(["-x", "--audio-format", fmt])

        quality = str(self.config.get("quality", "0"))
        if quality.isdigit() and int(quality) >= 64:
            args.extend(["--audio-quality", f"{quality}K"])
        else:
            args.extend(["--audio-quality", quality])

        if self.config.get("embed_metadata", True):
            args.append("--embed-metadata")
        else:
            args.append("--no-embed-metadata")

        if self.config.get("embed_thumbnail", True):
            args.append("--embed-thumbnail")
        else:
            args.append("--no-embed-thumbnail")

        if self.config.get("skip_chapters", False):
            args.append("--no-embed-chapters")

        proxy = self.config.get("proxy", "").strip()
        if proxy:
            args.extend(["--proxy", proxy])

        args.append(query)
        return args
