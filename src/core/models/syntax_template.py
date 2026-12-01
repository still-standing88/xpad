from dataclasses import dataclass, field
from dataclasses_json import dataclass_json
from typing import List, Dict


@dataclass_json
@dataclass
class SyntaxTemplate:
    name: str = ""
    file_extensions: List[str] = field(default_factory=list)
    lexer_id: int = 0
    keywords: List[str] = field(default_factory=list)
    styles: Dict[str, Dict] = field(default_factory=dict)
    snippets: Dict[str, str] = field(default_factory=dict)
