from copy import deepcopy

from core.constance.key_dict import DEFAULT_KEY_DICT
from core.util.functions import get_user_data_dir, load_json, write_json


class KeyConfig:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def defaults():
        return {**deepcopy(DEFAULT_KEY_DICT), "_disabled": []}

    def __init__(self):
        self._file_path = get_user_data_dir() / "key_config.json"
        self._data = self.defaults()
        loaded = load_json(self._file_path)
        if not isinstance(loaded, dict):
            return
        for category, defaults in DEFAULT_KEY_DICT.items():
            saved = loaded.get(category, {})
            if isinstance(saved, dict):
                for action in defaults:
                    if isinstance(saved.get(action), str):
                        self._data[category][action] = saved[action]
        if isinstance(loaded.get("_disabled"), list):
            self._data["_disabled"] = [action for action in loaded["_disabled"] if isinstance(action, str)]

    def get(self, category, action):
        if f"{category}.{action}" in self._data["_disabled"]:
            return ""
        return self._data.get(category, {}).get(action, "")

    def get_all(self):
        return deepcopy(self._data)

    def commit(self, data):
        write_json(self._file_path, data)
        self._data = deepcopy(data)
