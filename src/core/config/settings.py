import copy
from core.constance.setings_dict import DEFAULT_SETTINGS
from core.util.functions import get_user_data_dir, write_json, load_json, deep_merge


class Settings:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._data = copy.deepcopy(DEFAULT_SETTINGS)
        self._file_path = get_user_data_dir() / "settings.json"
        self.load()

    def get(self, category, key, default=None):
        cat = self._data.get(category, {})
        return cat.get(key, default)

    def set(self, category, key, value):
        if category not in self._data:
            self._data[category] = {}
        self._data[category][key] = value

    def apply(self):
        pass

    def save(self):
        write_json(self._file_path, self._data)

    def load(self):
        loaded = load_json(self._file_path)
        if loaded:
            self._data = deep_merge(copy.deepcopy(DEFAULT_SETTINGS), loaded)

    def reset_to_defaults(self):
        self._data = copy.deepcopy(DEFAULT_SETTINGS)
        self.save()

    def get_category(self, category):
        return copy.deepcopy(self._data.get(category, {}))

    def get_all(self):
        return copy.deepcopy(self._data)

    def set_all(self, data):
        self._data = copy.deepcopy(data)
