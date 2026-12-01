from dataclasses import dataclass, field
from dataclasses_json import dataclass_json
from typing import List, Tuple
from core.models.document import Document


@dataclass_json
@dataclass
class Session:
    documents: List[Document] = field(default_factory=list)
    active_index: int = -1
    window_size: Tuple[int, int] = (1200, 800)
    window_pos: Tuple[int, int] = (-1, -1)
    maximized: bool = False
    last_opened_dir: str = ""
    closed_tabs: List[str] = field(default_factory=list)
