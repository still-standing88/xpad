from typing import Optional, List
from core.models.session import Session
from core.models.document import Document
from core.util.functions import get_user_data_dir, write_json, load_json, write_file_atomic, read_file_with_encoding


class SessionHandler:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._file_path = get_user_data_dir() / "session.json"
        self._session = Session()

    def save_session(self, session=None):
        if session is not None:
            self._session = session
        data = self._session.to_dict()
        write_json(self._file_path, data)

    def load_session(self):
        data = load_json(self._file_path)
        if data:
            try:
                self._session = Session.from_dict(data)
            except Exception:
                self._session = Session()
        else:
            self._session = Session()
        return self._session

    def add_closed_tab(self, path):
        if path and path not in self._session.closed_tabs:
            self._session.closed_tabs.append(path)
            if len(self._session.closed_tabs) > 50:
                self._session.closed_tabs = self._session.closed_tabs[-50:]

    def pop_closed_tab(self):
        if self._session.closed_tabs:
            return self._session.closed_tabs.pop()
        return None

    def has_closed_tabs(self):
        return len(self._session.closed_tabs) > 0

    def get_session(self):
        return self._session

    def set_session(self, session):
        self._session = session
