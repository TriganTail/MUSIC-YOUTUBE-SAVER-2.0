import json
import os

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "default_download_dir": os.path.expanduser("~/Downloads/YouTubeSaver"),
    "format": "mp3",
    "quality": "320",
    "embed_metadata": True,
    "embed_thumbnail": True,
    "skip_chapters": False,
    "proxy": "",
    "max_concurrent_downloads": 0  # 0 = автоопределение по ядрам
}


class ConfigManager:
    @staticmethod
    def load():
        if not os.path.exists(CONFIG_FILE):
            ConfigManager.save(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()

        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Мержим с дефолтными, если появились новые ключи в новой версии
                config = DEFAULT_CONFIG.copy()
                config.update(data)
                if config.get("default_download_dir"):
                    config["default_download_dir"] = os.path.normpath(config["default_download_dir"])
                return config
        except Exception:
            return DEFAULT_CONFIG.copy()

    @staticmethod
    def save(config_dict):
        # Убедимся, что директория по умолчанию существует
        os.makedirs(config_dict.get("default_download_dir", ""), exist_ok=True)

        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, indent=4, ensure_ascii=False)