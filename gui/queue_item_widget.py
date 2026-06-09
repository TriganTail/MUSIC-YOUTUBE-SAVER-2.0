from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QListWidget, QListWidgetItem, QSizePolicy,
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QFont


class QueueItemWidget(QWidget):
    STATUS_PENDING = "pending"
    STATUS_LOADING = "loading"
    STATUS_DOWNLOADING = "downloading"
    STATUS_DONE = "done"
    STATUS_ERROR = "error"
    STATUS_CANCELLED = "cancelled"

    def __init__(self, title: str):
        super().__init__()
        self.worker = None
        self.task_info = None
        self.list_item = None
        self._track_labels = {}
        self._completed_count = 0

        root = QHBoxLayout()
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)

        self.cover_label = QLabel()
        self.cover_label.setFixedSize(88, 88)
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setStyleSheet(
            "background-color: #EDF2F7; border-radius: 8px; color: #A0AEC0; font-size: 28px;"
        )
        self.cover_label.setText("♪")

        content = QVBoxLayout()
        content.setSpacing(6)

        top = QHBoxLayout()
        self.lbl_title = QLabel(title)
        self.lbl_title.setWordWrap(True)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(10)
        self.lbl_title.setFont(title_font)

        self.btn_cancel = QPushButton("✕")
        self.btn_cancel.setFixedSize(24, 24)
        self.btn_cancel.setProperty("type", "secondary")
        self.btn_cancel.setStyleSheet("border-radius: 12px; padding: 0;")
        self.btn_cancel.clicked.connect(self.cancel_download)

        top.addWidget(self.lbl_title, 1)
        top.addWidget(self.btn_cancel)

        self.lbl_counter = QLabel("Подготовка...")
        self.lbl_counter.setStyleSheet("color: #718096; font-size: 11px;")

        self.overall_progress = QProgressBar()
        self.overall_progress.setValue(0)
        self.overall_progress.setTextVisible(False)
        self.overall_progress.setFixedHeight(8)

        self.track_progress = QProgressBar()
        self.track_progress.setValue(0)
        self.track_progress.setTextVisible(False)
        self.track_progress.setFixedHeight(6)
        self.track_progress.setStyleSheet(
            "QProgressBar { background-color: #E2E8F0; border-radius: 3px; }"
            "QProgressBar::chunk { background-color: #FFA751; border-radius: 3px; }"
        )

        self.lbl_status = QLabel("Получение информации о плейлисте...")
        self.lbl_status.setStyleSheet("color: #718096; font-size: 11px;")
        self.lbl_status.setWordWrap(True)

        self.track_list = QListWidget()
        self.track_list.setMaximumHeight(180)
        self.track_list.setSpacing(2)
        self.track_list.setStyleSheet(
            "QListWidget { border: 1px solid #E2E8F0; border-radius: 6px; background: #FAFAFA; }"
            "QListWidget::item { padding: 4px 8px; border: none; }"
        )
        self.track_list.hide()

        content.addLayout(top)
        content.addWidget(self.lbl_counter)
        content.addWidget(self.overall_progress)
        content.addWidget(self.track_progress)
        content.addWidget(self.lbl_status)
        content.addWidget(self.track_list)

        root.addWidget(self.cover_label)
        root.addLayout(content, 1)

        self.setLayout(root)
        self.setStyleSheet(
            "QueueItemWidget { background-color: white; border-radius: 10px; border: 1px solid #E2E8F0; }"
        )
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def set_worker(self, worker):
        self.worker = worker

    def attach_list_item(self, list_item):
        self.list_item = list_item
        self._refresh_size()

    def apply_task_info(self, task_info):
        self.task_info = task_info
        self.lbl_title.setText(task_info.title)

        if task_info.thumbnail_data:
            pixmap = QPixmap()
            if pixmap.loadFromData(task_info.thumbnail_data):
                self.cover_label.setPixmap(
                    pixmap.scaled(88, 88, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
                self.cover_label.setStyleSheet("border-radius: 8px;")

        total = task_info.total_tracks
        if task_info.is_playlist and total > 1:
            self.lbl_counter.setText(f"Скачано: 0 из {total}")
            self.track_list.show()
            self._populate_tracks(task_info)
        else:
            artist = task_info.tracks[0].artist if task_info.tracks else ""
            track = task_info.tracks[0].title if task_info.tracks else task_info.title
            label = f"{artist} — {track}" if artist else track
            self.lbl_counter.setText(label)
            self.track_list.hide()

        self.lbl_status.setText("Ожидание в очереди...")
        self._refresh_size()

    def _populate_tracks(self, task_info):
        self.track_list.clear()
        self._track_labels.clear()
        for track in task_info.tracks:
            artist = track.artist or "Unknown"
            text = f"○  {artist} — {track.title}"
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, track.index)
            self.track_list.addItem(item)
            self._track_labels[track.index] = item
            self._style_track_item(item, self.STATUS_PENDING)

    def _style_track_item(self, item, status):
        if status == self.STATUS_DONE:
            item.setText(item.text().replace("○", "✓").replace("▶", "✓"))
            item.setForeground(Qt.darkGreen)
            font = item.font()
            font.setBold(False)
            item.setFont(font)
        elif status == self.STATUS_DOWNLOADING:
            text = item.text()
            if text.startswith("○"):
                item.setText(text.replace("○", "▶", 1))
            item.setForeground(Qt.darkYellow)
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        elif status == self.STATUS_ERROR:
            item.setForeground(Qt.red)
        else:
            item.setForeground(Qt.gray)

    def on_track_started(self, index: int):
        item = self._track_labels.get(index)
        if item:
            self._style_track_item(item, self.STATUS_DOWNLOADING)
        if self.task_info and self.task_info.is_playlist:
            track = next((t for t in self.task_info.tracks if t.index == index), None)
            if track:
                self.lbl_status.setText(f"Сейчас: {track.artist} — {track.title}")
        self.track_progress.setValue(0)
        self._refresh_size()

    def on_track_completed(self, index: int):
        item = self._track_labels.get(index)
        if item:
            self._style_track_item(item, self.STATUS_DONE)

    def on_overall_progress(self, completed: int, total: int):
        self._completed_count = completed
        if total > 0:
            self.lbl_counter.setText(f"Скачано: {completed} из {total}")
            self._update_overall_bar(0)
        self._refresh_size()

    def _update_overall_bar(self, current_track_pct: int):
        total = self.task_info.total_tracks if self.task_info else 1
        if total <= 1:
            self.overall_progress.setValue(current_track_pct)
            return
        overall = int(((self._completed_count + current_track_pct / 100) / total) * 100)
        self.overall_progress.setValue(min(100, overall))

    def update_progress(self, pct, spd, eta):
        self.track_progress.setValue(pct)
        self._update_overall_bar(pct)
        if self.task_info and self.task_info.is_playlist:
            current = self.lbl_status.text()
            if current.startswith("Сейчас:"):
                self.lbl_status.setText(f"{current}  ·  {spd}  ·  ETA {eta}")
        else:
            self.lbl_status.setText(f"Скорость: {spd}  ·  ETA: {eta}")

    def mark_finished(self):
        total = self.task_info.total_tracks if self.task_info else 1
        self.overall_progress.setValue(100)
        self.track_progress.setValue(100)
        self.lbl_counter.setText(f"Скачано: {total} из {total}" if total > 1 else "Готово")
        self.lbl_status.setText("Успешно завершено.")
        self.lbl_status.setStyleSheet("color: #38A169; font-size: 11px; font-weight: bold;")
        self.overall_progress.setStyleSheet("QProgressBar::chunk { background-color: #38A169; }")
        self.track_progress.setStyleSheet("QProgressBar::chunk { background-color: #38A169; }")
        self.btn_cancel.setEnabled(False)
        self._refresh_size()

    def mark_error(self, err: str):
        self.lbl_status.setText(f"Ошибка: {err}")
        self.lbl_status.setStyleSheet("color: #E53E3E; font-size: 11px;")
        self.overall_progress.setStyleSheet("QProgressBar::chunk { background-color: #E53E3E; }")
        self.track_progress.setStyleSheet("QProgressBar::chunk { background-color: #E53E3E; }")
        self.btn_cancel.setEnabled(False)
        self._refresh_size()

    def mark_cancelled(self):
        self.lbl_status.setText("Отменено пользователем.")
        self.lbl_status.setStyleSheet("color: #E53E3E; font-size: 11px;")
        self.btn_cancel.setEnabled(False)
        self._refresh_size()

    def mark_metadata_error(self, err: str):
        self.lbl_status.setText(f"Не удалось получить данные: {err}")
        self.lbl_status.setStyleSheet("color: #E53E3E; font-size: 11px;")
        self.btn_cancel.setEnabled(False)
        self._refresh_size()

    def cancel_download(self):
        if self.worker:
            self.worker.cancel()
        self.mark_cancelled()

    def _refresh_size(self):
        if self.list_item is not None:
            self.list_item.setSizeHint(self.sizeHint())

    def sizeHint(self):
        height = 130
        if self.track_list.isVisible():
            rows = min(self.track_list.count(), 6)
            height += 24 + rows * 26
        return QSize(900, height)
