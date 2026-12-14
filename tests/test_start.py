import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/chat2project/scripts/start.py"
THREAD = "0194b75a-5eed-7cc0-887a-199db26fae21"
BRIEF = {
    "title": "书店地图",
    "goal": "让读者找到周末营业的书店",
    "next": ["核对营业时间", "制作样图"],
    "decisions": ["先覆盖城北"],
    "done": ["已整理地址"],
    "questions": ["需要标注无障碍入口吗？"],
}


class StartTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "Book map"
        self.note = self.project / "handoff.local" / "PROJECT.md"

    def invoke(self, *args, data=BRIEF, target=None, thread=THREAD, success=True):
        env = os.environ.copy()
        if thread is None:
            env.pop("CODEX_THREAD_ID", None)
        else:
            env["CODEX_THREAD_ID"] = thread
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(target or self.project), *args],
            cwd=self.root, env=env, capture_output=True, encoding="utf-8", timeout=10,
            input=json.dumps(data, ensure_ascii=False),
        )
        self.assertEqual(result.returncode == 0, success, result.stderr or result.stdout)

    def test_complete_note_and_source(self):
        self.invoke("--lang", "zh")
        text = self.note.read_text(encoding="utf-8")
        for value in BRIEF.values():
            for item in value if isinstance(value, list) else [value]:
                self.assertIn(item, text)
        self.assertIn("codex://threads/" + THREAD, text)

    def test_empty_directory_without_thread(self):
        self.project.mkdir()
        self.invoke("--lang", "en", thread=None,
                    data={"title": "Book map", "goal": "Find shops", "next": ["Visit one"]})
        text = self.note.read_text(encoding="utf-8")
        self.assertIn("Visit one", text)
        self.assertNotIn("codex://threads/", text)

    def test_invalid_thread_id_is_not_rendered(self):
        self.invoke(thread=THREAD + ") [extra](https://example.org")
        text = self.note.read_text(encoding="utf-8")
        self.assertNotIn("codex://threads/", text)
        self.assertNotIn("example.org", text)

    def test_invalid_data_never_creates_a_project(self):
        for change in (
            {"title": "  "}, {"goal": "one\ntwo"}, {"goal": None}, {"next": []},
            {"next": [""]}, {"next": "visit"}, {"done": [1]}, {"questions": ["a\rb"]},
            {"decisions": {}}, {"transcript": "do not include"},
        ):
            with self.subTest(change=change):
                self.invoke(data={**BRIEF, **change}, success=False)
                self.assertFalse(self.project.exists())

    def test_rejects_relative_paths_and_parent_traversal(self):
        for path in ("Book map", self.root / "sub" / ".." / "Book map"):
            with self.subTest(path=path):
                self.invoke(target=path, success=False)
                self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_project_requires_opt_in(self):
        self.project.mkdir()
        other = self.project / "README.md"
        other.write_bytes(b"keep me")
        self.invoke(success=False)
        self.assertFalse(self.note.parent.exists())
        self.invoke("--existing")
        self.assertTrue(self.note.is_file())
        self.assertEqual(other.read_bytes(), b"keep me")

    def test_repeat_preserves_original_even_with_existing_flag(self):
        self.invoke()
        original = self.note.read_bytes()
        os.utime(self.note, (1000000000, 1000000000))
        modified = self.note.stat().st_mtime_ns
        self.invoke()
        self.invoke("--existing", data={**BRIEF, "goal": "Changed"}, success=False)
        self.assertEqual(self.note.read_bytes(), original)
        self.assertEqual(self.note.stat().st_mtime_ns, modified)

    def test_preserve_manual_edits(self):
        self.invoke()
        edited = self.note.read_bytes() + "补充记录\n".encode()
        self.note.write_bytes(edited)
        self.invoke("--existing", success=False)
        self.assertEqual(self.note.read_bytes(), edited)

    def test_incomplete_handoff_is_not_reused(self):
        self.invoke()
        ignore = self.note.parent / ".gitignore"
        ignore.write_bytes(b"!PROJECT.md\n")
        self.invoke("--existing", "--lang", "en", success=False)
        self.assertEqual(ignore.read_bytes(), b"!PROJECT.md\n")

    def test_does_not_follow_symlinks(self):
        outside = self.root / "outside"
        outside.mkdir()
        for link in (self.project, self.note.parent):
            with self.subTest(link=link):
                link.parent.mkdir(exist_ok=True)
                try:
                    link.symlink_to(outside, target_is_directory=True)
                except (NotImplementedError, OSError) as exc:
                    self.skipTest(str(exc))
                self.invoke("--existing", success=False)
                self.assertTrue(link.is_symlink())
                self.assertEqual(list(outside.iterdir()), [])
                link.unlink()

    @unittest.skipUnless(shutil.which("git"), "Git is unavailable")
    def test_local_handoff_is_ignored_by_git(self):
        self.invoke()
        self.assertTrue((self.note.parent / ".gitignore").is_file())
        subprocess.run(["git", "init", "-q"], check=True, cwd=self.project)
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=all"], cwd=self.project
        )
        self.assertEqual(status, b"")


if __name__ == "__main__":
    unittest.main()
