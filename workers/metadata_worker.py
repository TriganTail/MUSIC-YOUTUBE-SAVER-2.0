from PyQt5.QtCore import QThread, pyqtSignal

from core.playlist_info import DownloadTaskInfo, fetch_task_info
from core.url_utils import build_query


class MetadataWorker(QThread):
    metadata_ready = pyqtSignal(object)
    metadata_failed = pyqtSignal(str)

    def __init__(self, user_input: str):
        super().__init__()
        self.user_input = user_input

    def run(self):
        try:
            query = build_query(self.user_input)
            task_info = fetch_task_info(query, self.user_input)
            self.metadata_ready.emit(task_info)
        except Exception as e:
            self.metadata_failed.emit(str(e))
