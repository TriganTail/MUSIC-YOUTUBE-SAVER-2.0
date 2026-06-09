import sys
import traceback
from PyQt5.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt
from gui.main_window import MainWindow
from core.env_manager import EnvManager

# Глобальная переменная, чтобы сборщик мусора не удалял окно до завершения программы
main_window = None


def handle_exception(exc_type, exc_value, exc_traceback):
    """Перехват любых необработанных исключений и запись в файл."""
    with open("crash.log", "w", encoding="utf-8") as f:
        traceback.print_exception(exc_type, exc_value, exc_traceback, file=f)
    # Вызов стандартного обработчика для вывода в консоль
    sys.__excepthook__(exc_type, exc_value, exc_traceback)


def main():
    # Подключаем перехватчик падений
    sys.excepthook = handle_exception

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # Сплэш-скрин
    splash = QWidget()
    splash.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint)
    splash.resize(400, 200)
    splash.setStyleSheet("background-color: #2D3142; color: #F4F7F6; border-radius: 10px;")

    layout = QVBoxLayout(splash)
    title = QLabel("YOUTUBESAVER\nИнициализация ядра...")
    title.setAlignment(Qt.AlignCenter)
    title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FF7300;")

    status_label = QLabel("Проверка окружения...")
    status_label.setAlignment(Qt.AlignCenter)

    layout.addWidget(title)
    layout.addWidget(status_label)
    splash.show()

    env_manager = EnvManager()

    def on_env_progress(msg):
        status_label.setText(msg)

    def on_env_finished(success):
        global main_window
        if success:
            try:
                # Инициализируем главное окно и сохраняем ссылку в глобальной области видимости
                main_window = MainWindow()
                main_window.show()
                splash.close()
            except Exception as e:
                # Если падение происходит прямо при создании MainWindow
                with open("crash.log", "w", encoding="utf-8") as f:
                    traceback.print_exc(file=f)
                sys.exit(1)
        else:
            status_label.setText("Критическая ошибка. Проверьте логи.")
            status_label.setStyleSheet("color: red;")

    env_manager.progress.connect(on_env_progress)
    env_manager.finished.connect(on_env_finished)
    env_manager.start()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()