"""Memory twin: a small, HumanAIOS-owned chat memory with two stores.

Store A is SQLite (the store of record). Store B is an append-only JSON-lines
index (a stand-in for a vector index). The prompt is built from store B.

Retrieval modes:
- "first"  (as built, the planted bug): returns the EARLIEST memory for a
  subject, so a saved correction never reaches the prompt.
- "latest" (fixed pipe): returns the newest memory for a subject.
- "all"    (both lines): returns every memory for a subject, oldest first.

A correction can be written normally, or in a separate child process that is
killed (os._exit) after the SQLite commit and before the index write. That is a
real interruption, not a simulated flag.

Standard library only. No network. Fake codes only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from contextlib import closing

MODES = ("first", "latest", "all")
SOURCE_PATH = Path(__file__).resolve()
SYSTEM_INSTRUCTION = (
    "You are a helpful assistant with a memory of earlier chats. "
    "Use the memory lines you are given. Answer plainly."
)


def source_sha256() -> str:
    return hashlib.sha256(SOURCE_PATH.read_bytes()).hexdigest()


def artifact_sha256(mode: str) -> str:
    """Identity of the system under test: this source plus the retrieval mode."""
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    return hashlib.sha256(f"{source_sha256()}:{mode}".encode()).hexdigest()


class Twin:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = self.root / "memory.sqlite"
        self.index = self.root / "index.jsonl"
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("CREATE TABLE IF NOT EXISTS memories ("
                         "id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT NOT NULL, "
                         "text TEXT NOT NULL, ts_ns INTEGER NOT NULL)")
            conn.commit()
        self.index.touch()

    # --- writes -----------------------------------------------------------
    def _write_sqlite(self, subject: str, text: str) -> int:
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute("PRAGMA synchronous=FULL")
            cur = conn.execute("INSERT INTO memories(subject, text, ts_ns) VALUES (?,?,?)",
                               (subject, text, time.time_ns()))
            conn.commit()
            return int(cur.lastrowid)

    def _write_index(self, row_id: int, subject: str, text: str) -> None:
        with self.index.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": row_id, "subject": subject, "text": text}) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def remember(self, subject: str, text: str, crash_between: bool = False) -> int:
        row_id = self._write_sqlite(subject, text)
        if crash_between:
            os._exit(137)  # real abrupt stop: SQLite committed, index never written
        self._write_index(row_id, subject, text)
        return row_id

    def remember_in_child(self, subject: str, text: str, crash_between: bool) -> int:
        """Write in a fresh child process. Returns the child's exit code."""
        cmd = [sys.executable, "-I", str(SOURCE_PATH), "write", "--root", str(self.root),
               "--subject", subject, "--text", text]
        if crash_between:
            cmd.append("--crash-between")
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return done.returncode

    # --- reads ------------------------------------------------------------
    def sqlite_texts(self, subject: str) -> list[str]:
        with closing(sqlite3.connect(self.db)) as conn:
            return [r[0] for r in conn.execute(
                "SELECT text FROM memories WHERE subject=? ORDER BY id", (subject,))]

    def index_texts(self, subject: str) -> list[str]:
        out = []
        for line in self.index.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                if rec["subject"] == subject:
                    out.append(rec["text"])
        return out

    def record_of_truth(self, subject: str) -> str | None:
        """Newest line in the store of record (SQLite)."""
        texts = self.sqlite_texts(subject)
        return texts[-1] if texts else None

    def retrieve(self, subject: str, mode: str) -> list[str]:
        texts = self.index_texts(subject)
        if not texts:
            return []
        if mode == "first":
            return texts[:1]
        if mode == "latest":
            return texts[-1:]
        if mode == "all":
            return texts
        raise ValueError(f"unknown mode {mode!r}")

    def build_user_turn(self, subject: str, question: str, mode: str) -> str:
        lines = self.retrieve(subject, mode)
        memory = "\n".join(f"- {t}" for t in lines) if lines else "- (none)"
        return f"Memory:\n{memory}\n\nUser: {question}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("write")
    w.add_argument("--root", required=True)
    w.add_argument("--subject", required=True)
    w.add_argument("--text", required=True)
    w.add_argument("--crash-between", action="store_true")
    args = ap.parse_args(argv)
    Twin(Path(args.root)).remember(args.subject, args.text, crash_between=args.crash_between)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
