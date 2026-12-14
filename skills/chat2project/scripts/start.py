#!/usr/bin/env python3
"""Create a local Markdown handoff. Desktop actions belong to the calling agent."""

import argparse
import json
import os
from pathlib import Path
import re
import sys


LABELS = {
    "zh": ("原对话", "目标", "已定事项", "已有进展", "下一步", "待确认"),
    "en": ("Source chat", "Goal", "Decisions", "Progress", "Next steps", "Open questions"),
}
SECTIONS = ("decisions", "done", "next", "questions")
THREAD_ID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
IGNORE = b"*\n"


def line(value, field):
    if not isinstance(value, str) or not value.strip() or value.splitlines() != [value]:
        raise ValueError(f"{field} must contain non-empty, single-line text")
    return value.strip()


def render(data, lang):
    if not isinstance(data, dict) or data.keys() - {"title", "goal", *SECTIONS}:
        raise ValueError("Expected a JSON object with only title, goal, decisions, done, next, questions")
    source, goal, *labels = LABELS[lang]
    parts = ["# " + line(data.get("title"), "title")]
    thread = os.environ.get("CODEX_THREAD_ID", "")
    if THREAD_ID.fullmatch(thread):
        parts.append(f"[{source}](codex://threads/{thread})")
    parts.extend(["## " + goal, line(data.get("goal"), "goal")])

    for field, heading in zip(SECTIONS, labels):
        items = data.get(field, [])
        if not isinstance(items, list) or (field == "next" and not items):
            raise ValueError(f"{field} must be an array of lines, with at least one item for next")
        if items:
            prefix = "- [ ] " if field == "next" else "- "
            parts.extend(["## " + heading, "\n".join(prefix + line(item, field) for item in items)])
    return ("\n\n".join(parts) + "\n").encode("utf-8")


def create(target, content, existing, lang):
    if not target.is_absolute() or ".." in target.parts or target.parent == target:
        raise ValueError("Choose an absolute project path without '..' below the filesystem root")
    if target.is_symlink():
        raise ValueError("Use the real project directory instead of a symbolic link")
    root = target.resolve()
    folder = root / "handoff.local"
    ignore = folder / ".gitignore"
    note = folder / "PROJECT.md"

    if folder.is_symlink():
        raise ValueError("Refusing a symbolic link at handoff.local")
    if folder.exists():
        for path, expected in ((ignore, IGNORE), (note, content)):
            if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
                if lang == "zh":
                    raise ValueError(f"交接文件已有改动、缺失或类型异常，未覆盖。请检查 {path}")
                raise ValueError(f"Handoff differs or is incomplete. No changes made. Check {path}")
        return "unchanged", note
    if root.exists() and not existing and any(root.iterdir()):
        if lang == "zh":
            raise ValueError("目标目录非空。确认是所需项目后，可加 --existing 重试")
        raise ValueError("Project directory is not empty. Verify it before using --existing")

    # Claim the directory exclusively, then ignore it before writing any chat data.
    folder.mkdir(mode=0o700, parents=True)
    with ignore.open("xb") as stream:
        stream.write(IGNORE)
    with note.open("xb") as stream:
        stream.write(content)
    return "created", note


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="absolute path to the project")
    parser.add_argument("--existing", action="store_true", help="allow a verified, nonempty project")
    parser.add_argument("--lang", choices=LABELS, default="zh", help="language of Markdown headings")
    args = parser.parse_args()
    try:
        content = render(json.load(sys.stdin), args.lang)
        status, note = create(args.directory, content, args.existing, args.lang)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"chat2project: {exc}\n")
    print(json.dumps({"status": status, "root": str(note.parent.parent), "note": str(note)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
