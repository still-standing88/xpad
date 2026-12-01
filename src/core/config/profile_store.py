from core.util.functions import get_user_data_dir, write_json, load_json
from core.models.syntax_template import SyntaxTemplate


class ProfileStore:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._file_path = get_user_data_dir() / "profiles.json"
        self._profiles = []
        self.load()

    def load(self):
        data = load_json(self._file_path)
        items = data.get("profiles", []) if isinstance(data, dict) else []
        self._profiles = [SyntaxTemplate.from_dict(item) for item in items]

    def save(self):
        write_json(self._file_path, {"profiles": [p.to_dict() for p in self._profiles]})

    def get_all(self):
        return list(self._profiles)

    def get_by_name(self, name):
        for p in self._profiles:
            if p.name == name:
                return p
        return None

    def add(self, profile):
        self._profiles.append(profile)
        self.save()

    def update(self, name, profile):
        for i, p in enumerate(self._profiles):
            if p.name == name:
                self._profiles[i] = profile
                self.save()
                return

    def delete(self, name):
        self._profiles = [p for p in self._profiles if p.name != name]
        self.save()

    def profiles_for_extension(self, ext):
        return [p for p in self._profiles if ext in p.file_extensions]
