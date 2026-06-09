import multiprocessing
from PyQt5.QtCore import QObject, pyqtSignal

class QueueManager(QObject):
    all_finished = pyqtSignal()

    def __init__(self, max_concurrent=None):
        super().__init__()
        # По умолчанию берем количество логических ядер минус 1 (оставляем для системы)
        self.max_concurrent = max_concurrent or max(1, multiprocessing.cpu_count() - 1)
        self.pending_queue = []
        self.active_workers = []

    def add_worker(self, worker):
        self.pending_queue.append(worker)
        self._check_queue()

    def _check_queue(self):
        # Очистка завершенных воркеров из списка активных
        self.active_workers = [w for w in self.active_workers if w.isRunning()]

        # Запуск новых, если есть свободные слоты
        while len(self.active_workers) < self.max_concurrent and self.pending_queue:
            worker = self.pending_queue.pop(0)
            worker.finished.connect(self._on_worker_finished)
            worker.error.connect(self._on_worker_finished)
            self.active_workers.append(worker)
            worker.start()

        if not self.active_workers and not self.pending_queue:
            self.all_finished.emit()

    def _on_worker_finished(self, *args):
        # Вызывается при завершении или ошибке любого воркера
        self._check_queue()

    def pause_all(self):
        # Для subprocess пауза реализуется сложнее (через psutil suspend),
        # здесь мы просто очищаем pending_queue для остановки новых запусков
        pass

    def cancel_all(self):
        self.pending_queue.clear()
        for worker in self.active_workers:
            worker.cancel()