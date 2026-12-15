"""Writing of TOML values."""

import json


def toml_string(text: str) -> str:
    """Return `text` as a quoted TOML string."""
    # A JSON string is a TOML basic string, except that TOML also forbids a raw DEL.
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")
