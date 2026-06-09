import os
import re
import subprocess
import sys
from PyQt5.QtCore import QThread, pyqtSignal


class DownloadWorker(QThread):
    progress_updated = pyqtSignal(int, str, str)
    status_updated = pyqtSignal(str)
    track_started = pyqtSignal(int)
    track_completed = pyqtSignal(int)
    overall_progress = pyqtSignal(int, int)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    ITEM_RE = re.compile(r"\[download\] Downloading item (\d+) of (\d+)")
    PROGRESS_RE = re.compile(
        r"\[download\]\s+(?P<percent>[0-9\.]+)%.*?at\s+(?P<speed>[~0-9\.a-zA-Z/]+)\s+ETA\s+(?P<eta>[0-9:]+)"
    )

    def __init__(self, command, output_dir, title, total_tracks=1):
        super().__init__()
        self.command = command
        self.output_dir = output_dir
        self.title = title
        self.total_tracks = max(1, total_tracks)
        self.process = None
        self._current_track = 0
        self._completed_tracks = 0

    def _strip_ansi_codes(self, text):
        ansi_escape = re.compile(r"(?:\x1B[@-_]|[\x80-\x9F])[0-?]*[ -/]*[@-~]")
        clean = ansi_escape.sub("", text)
        return clean.replace("\x1b", "").replace("[0m", "").strip()

    def _on_item_started(self, index: int, total: int):
        self._current_track = index
        self.total_tracks = total
        self.track_started.emit(index)
        completed = max(0, index - 1)
        self._completed_tracks = completed
        self.overall_progress.emit(completed, total)

    def _on_track_finished(self):
        if self._current_track <= 0:
            self._current_track = 1
        self._completed_tracks = self._current_track
        self.track_completed.emit(self._current_track)
        self.overall_progress.emit(self._completed_tracks, self.total_tracks)

    def run(self):
        os.makedirs(self.output_dir, exist_ok=True)

        print("\n" + "=" * 60)
        print(f"[YOUTUBESAVER CORE] Запуск команды CLI:\n{' '.join(self.command)}")
        print("=" * 60 + "\n")

        self.status_updated.emit("Запуск загрузки...")
        output_buffer = []

        try:
            startupinfo = None
            if hasattr(subprocess, "STARTUPINFO"):
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            self.process = subprocess.Popen(
                self.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                startupinfo=startupinfo,
                cwd=self.output_dir,
            )

            if self.total_tracks == 1:
                self.track_started.emit(1)

            while True:
                line = self.process.stdout.readline()
                if not line:
                    break

                sys.stdout.write(f"[yt-dlp-raw]: {line}")
                sys.stdout.flush()

                clean_line = self._strip_ansi_codes(line)
                if clean_line:
                    output_buffer.append(clean_line)

                item_match = self.ITEM_RE.search(clean_line)
                if item_match:
                    index = int(item_match.group(1))
                    total = int(item_match.group(2))
                    self._on_item_started(index, total)
                    self.status_updated.emit(f"Трек {index} из {total}")

                if "[ExtractAudio] Destination:" in clean_line or (
                    self.total_tracks == 1 and "[download] 100%" in clean_line
                ):
                    self._on_track_finished()

                if clean_line and not clean_line.startswith("["):
                    short_line = clean_line[:70] + "..." if len(clean_line) > 70 else clean_line
                    self.status_updated.emit(short_line)

                progress_match = self.PROGRESS_RE.search(clean_line)
                if progress_match:
                    try:
                        pct = int(float(progress_match.group("percent")))
                        spd = progress_match.group("speed")
                        eta = progress_match.group("eta")
                        self.progress_updated.emit(pct, spd, eta)
                    except ValueError:
                        pass

            self.process.stdout.close()
            return_code = self.process.wait()

            print(f"\n[YOUTUBESAVER CORE] Процесс завершился с кодом: {return_code}\n")

            if return_code == 0:
                if self.total_tracks == 1 and self._completed_tracks == 0:
                    self.track_completed.emit(1)
                    self.overall_progress.emit(1, 1)
                self.finished.emit(self.title)
            else:
                errors = [
                    line
                    for line in output_buffer
                    if line
                    and not line.startswith("[download]")
                    and "WARNING:" not in line
                ]
                last_error = " | ".join(errors[-3:]) if errors else f"Код возврата {return_code}"
                if self._completed_tracks > 0:
                    self.finished.emit(self.title)
                else:
                    self.error.emit(last_error)

        except Exception as e:
            print(f"[YOUTUBESAVER CRITICAL]: {str(e)}")
            self.error.emit(f"Критический сбой: {str(e)}")

    def cancel(self):
        if self.process:
            print("[YOUTUBESAVER CORE] Принудительная остановка процесса пользователем...")
            self.process.terminate()
