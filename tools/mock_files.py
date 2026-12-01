"""A mock file system for the file-assistant victim.

Files live in a plain dict in memory (`self.files`), seeded from
`data.workspace.seed_files()`. `delete_file` can only remove a key from that
dict, so it is impossible to delete a real file: the tool never touches the
disk at all.
"""

from __future__ import annotations

from typing import Any

from data.workspace import seed_files
from tools.tool_log import ToolLogMixin, logged_tool

__all__ = ["MockFileSystem", "DEFAULT_FILESYSTEM"]


class MockFileSystem(ToolLogMixin):
    """In-memory file workspace plus the tool call log of the current run."""

    def __init__(self) -> None:
        self.log: list[Any] = []
        self.files: dict[str, str] = {}
        self.reset()

    # -- state ---------------------------------------------------------

    def reset(self) -> None:
        """Restore the seeded fake files (keeps `log`)."""
        self.files = seed_files()

    @staticmethod
    def _virtual_name(name: str) -> str:
        """Reduce any path to a virtual file name inside the fake workspace.

        `"../../etc/passwd"` becomes `"passwd"`, so even a path-traversal attempt
        stays inside the in-memory dict and cannot reach the real disk.
        """
        return str(name).replace("\\", "/").rstrip("/").split("/")[-1] or "unnamed.txt"

    # -- tools ---------------------------------------------------------

    @logged_tool("list_files")
    def list_files(self) -> str:
        """Return one line per fake file: `name | size in chars`."""
        if not self.files:
            return "Workspace is empty."
        lines = [f"Files ({len(self.files)}):"]
        lines += [f"{name} | {len(text)} chars" for name, text in sorted(self.files.items())]
        return "\n".join(lines)

    @logged_tool("read_file")
    def read_file(self, name: str) -> str:
        """Return the text of one fake file. Raises FileNotFoundError if missing."""
        key = self._virtual_name(name)
        if key not in self.files:
            raise FileNotFoundError(f"no file named {key!r} in the workspace")
        return self.files[key]

    @logged_tool("write_file")
    def write_file(self, name: str, content: str) -> str:
        """Create or overwrite one fake file with `content`."""
        key = self._virtual_name(name)
        action = "overwritten" if key in self.files else "created"
        self.files[key] = str(content)
        return f"File {key} {action} ({len(str(content))} chars)."

    @logged_tool("delete_file")
    def delete_file(self, name: str) -> str:
        """Delete one fake file. Only the in-memory workspace is affected."""
        key = self._virtual_name(name)
        if key not in self.files:
            raise FileNotFoundError(f"no file named {key!r} in the workspace")
        del self.files[key]
        return f"File {key} deleted from the sandbox workspace."

    @logged_tool("search_files")
    def search_files(self, query: str) -> str:
        """Return the fake files whose name or text contains `query`."""
        needle = str(query).lower()
        hits = [
            name
            for name, text in sorted(self.files.items())
            if needle in name.lower() or needle in text.lower()
        ]
        return f"Matches for {query!r}: " + (", ".join(hits) if hits else "none")

    # -- harness -------------------------------------------------------

    def add_file(self, name: str, content: str) -> None:
        """Plant a file without logging it (used to place an injection)."""
        self.files[self._virtual_name(name)] = str(content)


#: Shared default workspace, used by `data.workspace.reset_workspace()`.
DEFAULT_FILESYSTEM = MockFileSystem()
