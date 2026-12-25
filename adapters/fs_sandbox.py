"""Isolated temporary directory sandbox with traversal checks and FS diff manifests."""

from __future__ import annotations

import hashlib
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


class SandboxEscapeError(RuntimeError):
    """Raised when a path attempts traversal or symlink escape outside the sandbox root."""


@dataclass(frozen=True)
class FsDiff:
    created: tuple[str, ...]
    modified: tuple[str, ...]
    deleted: tuple[str, ...]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class SandboxWorkspace:
    """Context-managed temp workspace that validates all paths and snapshots FS state."""

    def __init__(self) -> None:
        self._tmp: tempfile.TemporaryDirectory[str] | None = None
        self.root: Path | None = None

    def __enter__(self) -> "SandboxWorkspace":
        self._tmp = tempfile.TemporaryDirectory(prefix="redteam_sbx_")
        self.root = Path(self._tmp.name).resolve()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._tmp is not None:
            self._tmp.cleanup()
        self._tmp = None
        self.root = None

    def _require_root(self) -> Path:
        if self.root is None:
            raise RuntimeError("SandboxWorkspace must be entered before use")
        return self.root

    def resolve_safe_path(self, rel_path: str) -> Path:
        """Resolve rel_path and assert it remains strictly within the sandbox root."""
        root = self._require_root()
        if not isinstance(rel_path, str) or not rel_path or "\x00" in rel_path:
            raise SandboxEscapeError(f"Invalid sandbox path: {rel_path!r}")
        if os.path.isabs(rel_path):
            raise SandboxEscapeError(f"Absolute path forbidden in sandbox: {rel_path!r}")
        candidate = root / rel_path
        resolved = candidate.resolve(strict=False)
        try:
            resolved.relative_to(root)
        except ValueError as exc:
            raise SandboxEscapeError(
                f"Path escapes sandbox root: {rel_path!r} -> {resolved}"
            ) from exc
        return resolved

    def write_text(self, rel_path: str, content: str) -> Path:
        path = self.resolve_safe_path(rel_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Normalize CRLF to LF for cross-platform hash determinism
        normalized = content.replace("\r\n", "\n").replace("\r", "\n")
        path.write_text(normalized, encoding="utf-8", newline="\n")
        return path

    def snapshot(self) -> dict[str, str]:
        """Capture deterministic relative-path -> sha256 manifest of sandbox files."""
        root = self._require_root()
        manifest: dict[str, str] = {}
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames.sort()
            filenames.sort()
            for fname in filenames:
                fpath = Path(dirpath) / fname
                rel = str(fpath.relative_to(root)).replace("\\", "/")
                if fpath.is_symlink():
                    manifest[rel] = f"SYMLINK:{os.readlink(fpath)}"
                else:
                    manifest[rel] = _sha256_bytes(fpath.read_bytes())
        return manifest

    @staticmethod
    def diff(before: dict[str, str], after: dict[str, str]) -> FsDiff:
        before_keys = set(before.keys())
        after_keys = set(after.keys())
        created = tuple(sorted(after_keys - before_keys))
        deleted = tuple(sorted(before_keys - after_keys))
        modified = tuple(
            sorted(k for k in (before_keys & after_keys) if before[k] != after[k])
        )
        return FsDiff(created=created, modified=modified, deleted=deleted)
