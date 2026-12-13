"""Safe temporary file cleanup helpers."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


def safe_remove_file(file_path: Optional[Path | str]) -> bool:
    """Delete a temporary file if it exists, ignoring missing-file errors.

    Returns True if a file was removed, False otherwise.
    """
    if not file_path:
        return False
    try:
        path = Path(file_path)
        if path.exists() and path.is_file():
            os.unlink(path)
            return True
    except OSError:
        return False
    return False
