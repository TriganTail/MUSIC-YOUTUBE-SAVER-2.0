import subprocess
import sys
from PyQt5.QtCore import QThread, pyqtSignal


class EnvManager(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(bool)

    def run(self):
        self.progress.emit("Проверка окружения и зависимостей...")
        try:
            self._check_ffmpeg()
            self._ensure_ytdlp()
            self.progress.emit("Окружение успешно настроено!")
            self.finished.emit(True)
        except Exception as e:
            self.progress.emit(f"Ошибка инициализации: {str(e)}")
            self.finished.emit(False)

    def _check_ffmpeg(self):
        try:
            subprocess.run(
                ["ffmpeg", "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except FileNotFoundError:
            self.progress.emit("Внимание: FFmpeg не найден в PATH. Конвертация может не работать.")

    def _ensure_ytdlp(self):
        python_exe = sys.executable
        self.progress.emit("Обновление yt-dlp...")

        subprocess.run(
            [python_exe, "-m", "pip", "install", "-U", "yt-dlp"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )

        result = subprocess.run(
            [python_exe, "-m", "yt_dlp", "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError("yt-dlp не установлен или недоступен")
