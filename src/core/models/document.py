import os
from dataclasses import dataclass, field
from dataclasses_json import dataclass_json


@dataclass_json
@dataclass
class Document:
    file_path: str = ""
    encoding: str = "utf-8"
    modified: bool = False
    last_saved: str = ""
    is_new: bool = True
    cursor_pos: int = 0
    scroll_pos: int = 0
    auto_save_mode: str = "off"
    editor_type: str = "basic"

    @property
    def display_name(self):
        if self.file_path:
            return os.path.basename(self.file_path)
        return "Untitled"

    @property
    def is_modified(self):
        return self.modified
