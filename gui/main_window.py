import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLineEdit, QLabel, QListWidget,
                             QListWidgetItem, QFileDialog, QMessageBox)
from gui.styles import ASIMOV_STYLE
from gui.queue_item_widget import QueueItemWidget
from workers.download_worker import DownloadWorker
from workers.metadata_worker import MetadataWorker
from workers.queue_manager import QueueManager
from core.config_manager import ConfigManager
from core.url_utils import build_query
from core.ytdlp_wrapper import YtdlpCommandBuilder


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YOUTUBESAVER")
        self.resize(980, 720)
        self.setStyleSheet(ASIMOV_STYLE)

        self.config = ConfigManager.load()
        self.queue_manager = QueueManager(
            max_concurrent=self.config.get("max_concurrent_downloads") or None
        )
        self._pending_tasks = {}

        self._setup_ui()

    def _setup_ui(self):
        central_widget = QWidget()
        central_widget.setObjectName("MainPanel")
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        input_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Введите URL YouTube, плейлиста или название трека...")
        self.url_input.returnPressed.connect(self.add_to_queue)

        self.btn_add = QPushButton("Скачать")
        self.btn_add.setMinimumWidth(120)
        self.btn_add.clicked.connect(self.add_to_queue)

        input_layout.addWidget(self.url_input)
        input_layout.addWidget(self.btn_add)

        control_layout = QHBoxLayout()

        self.lbl_dir = QLabel(f"Папка: {self.config.get('default_download_dir', 'Не задана')}")
        self.lbl_dir.setStyleSheet("color: #718096; font-size: 12px;")

        self.btn_change_dir = QPushButton("Изменить папку")
        self.btn_change_dir.setProperty("type", "secondary")
        self.btn_change_dir.clicked.connect(self.change_directory)

        self.btn_settings = QPushButton("Настройки ⚙")
        self.btn_settings.setProperty("type", "secondary")
        self.btn_settings.clicked.connect(self.open_settings)

        control_layout.addWidget(self.lbl_dir)
        control_layout.addStretch()
        control_layout.addWidget(self.btn_change_dir)
        control_layout.addWidget(self.btn_settings)

        self.queue_list = QListWidget()
        self.queue_list.setDragDropMode(QListWidget.InternalMove)
        self.queue_list.setSpacing(10)
        self.queue_list.setStyleSheet("""
            QListWidget { 
                border: none; 
                background: transparent; 
            }
            QListWidget::item {
                background: transparent;
                margin-bottom: 8px;
            }
        """)

        bottom_layout = QHBoxLayout()
        self.btn_clear_finished = QPushButton("Очистить завершенные")
        self.btn_clear_finished.setProperty("type", "secondary")
        self.btn_clear_finished.clicked.connect(self.clear_finished_items)

        bottom_layout.addStretch()
        bottom_layout.addWidget(self.btn_clear_finished)

        main_layout.addLayout(input_layout)
        main_layout.addLayout(control_layout)
        main_layout.addWidget(QLabel("<b>Активные задачи:</b>"))
        main_layout.addWidget(self.queue_list)
        main_layout.addLayout(bottom_layout)

    def add_to_queue(self):
        url = self.url_input.text().strip()
        if not url:
            return

        item_widget = QueueItemWidget(url)
        list_item = QListWidgetItem(self.queue_list)
        list_item.setSizeHint(item_widget.sizeHint())
        self.queue_list.addItem(list_item)
        self.queue_list.setItemWidget(list_item, item_widget)
        item_widget.attach_list_item(list_item)

        meta_worker = MetadataWorker(url)
        self._pending_tasks[meta_worker] = (item_widget, url)

        meta_worker.metadata_ready.connect(self._on_metadata_ready)
        meta_worker.metadata_failed.connect(self._on_metadata_failed)
        meta_worker.finished.connect(lambda: self._cleanup_meta_worker(meta_worker))
        meta_worker.start()

        self.url_input.clear()

    def _cleanup_meta_worker(self, meta_worker):
        self._pending_tasks.pop(meta_worker, None)

    def _on_metadata_failed(self, err):
        sender = self.sender()
        item_widget, _ = self._pending_tasks.get(sender, (None, None))
        if item_widget:
            item_widget.mark_metadata_error(err)

    def _on_metadata_ready(self, task_info):
        sender = self.sender()
        item_widget, original_url = self._pending_tasks.get(sender, (None, None))
        if not item_widget:
            return

        item_widget.apply_task_info(task_info)

        builder = YtdlpCommandBuilder(self.config)
        query = build_query(original_url)
        command = builder.build_command(query, is_playlist=task_info.is_playlist)
        output_dir = self.config.get("default_download_dir", os.path.expanduser("~/Downloads/YouTubeSaver"))

        worker = DownloadWorker(
            command,
            output_dir=output_dir,
            title=task_info.title,
            total_tracks=task_info.total_tracks,
        )
        item_widget.set_worker(worker)

        worker.progress_updated.connect(item_widget.update_progress)
        worker.status_updated.connect(lambda s, w=item_widget: w.lbl_status.setText(s))
        worker.track_started.connect(item_widget.on_track_started)
        worker.track_completed.connect(item_widget.on_track_completed)
        worker.overall_progress.connect(item_widget.on_overall_progress)
        worker.finished.connect(lambda _res, w=item_widget: w.mark_finished())
        worker.error.connect(item_widget.mark_error)

        self.queue_manager.add_worker(worker)

    def change_directory(self):
        current_dir = self.config.get("default_download_dir", "")
        new_dir = QFileDialog.getExistingDirectory(self, "Выберите папку для сохранения", current_dir)

        if new_dir:
            self.config["default_download_dir"] = new_dir
            ConfigManager.save(self.config)
            self.lbl_dir.setText(f"Папка: {new_dir}")

    def open_settings(self):
        QMessageBox.information(self, "Настройки",
                                "Здесь будет полноценное окно настроек:\n"
                                "- Выбор формата (MP3, M4A, FLAC)\n"
                                "- Настройки метаданных и обложек\n"
                                "- Прокси-сервер\n"
                                "- Лимит потоков\n\n"
                                "Конфиг уже работает под капотом (config.json).")

    def clear_finished_items(self):
        for i in range(self.queue_list.count() - 1, -1, -1):
            item = self.queue_list.item(i)
            widget = self.queue_list.itemWidget(item)
            status_text = widget.lbl_status.text().lower()
            if "завершено" in status_text or "отменено" in status_text or "ошибка" in status_text or "не удалось" in status_text:
                self.queue_list.takeItem(i)

    def closeEvent(self, event):
        self.queue_manager.cancel_all()
        event.accept()
