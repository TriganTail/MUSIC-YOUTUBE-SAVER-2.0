ASIMOV_STYLE = """
QWidget {
    background-color: #F4F7F6;
    color: #2D3142;
    font-family: 'Segoe UI', 'Roboto', sans-serif;
}

/* Главная панель - Glassmorphism */
#MainPanel {
    background-color: rgba(255, 255, 255, 0.85);
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.5);
}

/* Кнопки */
QPushButton {
    background-color: #FF7300; /* Asimov Orange */
    color: white;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: bold;
    border: none;
}
QPushButton:hover {
    background-color: #FF8C33;
}
QPushButton:pressed {
    background-color: #E66800;
}
QPushButton[type="secondary"] {
    background-color: transparent;
    color: #FF7300;
    border: 1px solid #FF7300;
}

/* Поля ввода */
QLineEdit {
    background-color: white;
    border: 1px solid #D1D8E0;
    border-radius: 6px;
    padding: 8px;
    color: #2D3142;
}
QLineEdit:focus {
    border: 1px solid #FF7300;
}

/* Прогресс-бар */
QProgressBar {
    border: none;
    background-color: #E2E8F0;
    border-radius: 4px;
    text-align: center;
    color: transparent; /* Скрываем текст внутри, выводим его отдельно */
    height: 8px;
}
QProgressBar::chunk {
    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #FF7300, stop:1 #FFA751);
    border-radius: 4px;
}

/* Список треков в карточке задачи */
QListWidget {
    outline: none;
}
"""