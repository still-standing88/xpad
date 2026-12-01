import re
from unicodedata import category


# Match an ASCII word in one pass without allocating a list of matches.
_ASCII_WORDS = re.compile(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+|(?<=[0-9])[.,][0-9]+)*")
_WORD_JOINERS = "'’-‐‑"
_LINE_ENDINGS = re.compile(r"(\r\n|\r|\n)")


def count_words(text):
    """Count runs of Unicode letters or numbers, with internal word joiners."""
    if text.isascii():
        return sum(1 for _ in _ASCII_WORDS.finditer(text))

    count = 0
    previous = ""
    joiner = ""
    for char in text:
        if char.isalnum():
            if not previous or (joiner in (".", ",") and
                                not (previous.isdecimal() and char.isdecimal())):
                count += 1
            previous = char
            joiner = ""
        elif previous and not joiner and category(char).startswith("M"):
            continue
        elif previous and not joiner and char in _WORD_JOINERS + ".,":
            joiner = char
        else:
            previous = joiner = ""
    return count


def transform_lines(text, action):
    parts = _LINE_ENDINGS.split(text)
    lines = parts[::2]
    endings = parts[1::2]
    final_ending = endings.pop() if endings and not lines[-1] else ""
    if final_ending:
        lines.pop()

    if action == "trim_trailing_whitespace":
        lines = [line.rstrip(" \t") for line in lines]
    elif action == "sort_lines":
        lines.sort(key=str.casefold)
    elif action == "remove_duplicate_lines":
        lines = list(dict.fromkeys(lines))
    else:
        raise ValueError(f"Unknown line transformation: {action}")

    pieces = [part for pair in zip(lines, endings[:len(lines) - 1]) for part in pair]
    return "".join(pieces) + lines[-1] + final_ending
