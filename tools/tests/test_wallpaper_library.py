"""Configs/.local/bin/wallpaper-library: the links into the theme wallpapers, and --own, which makes them files of
the folder (hard links) so the wallpapers survive the removal of a theme. Run:

    python3 -I tools/tests/test_wallpaper_library.py
"""
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "Configs/.local/bin/wallpaper-library"


class Library(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.themes = self.tmp / "hyde/themes"
        self.pics = self.tmp / "Pictures"
        for theme, names in {"Alpha": ["a1.png", "wallpaper-1.png"], "Beta": ["wallpaper-1.png", "b1.jpg"]}.items():
            for n in names:
                f = self.themes / theme / "wallpapers" / n
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(f"{theme}/{n}".encode())
        self.dest = self.pics / "Wallpapers"
        self.dest.mkdir(parents=True)

    def run_lib(self, *args):
        env = dict(os.environ, HYDE_CONFIG_HOME=str(self.tmp / "hyde"), XDG_PICTURES_DIR=str(self.pics),
                   XDG_CACHE_HOME=str(self.tmp / "cache"))
        return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env)

    def names(self):
        return sorted(p.name for p in self.dest.iterdir())

    def test_links_are_named_theme_dash_file_and_idempotent(self):
        r = self.run_lib()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.names(), ["Alpha - a1.png", "Alpha - wallpaper-1.png", "Beta - b1.jpg", "Beta - wallpaper-1.png"])
        self.assertIn("4 new, 4 wallpapers", r.stdout)
        self.assertIn("0 new, 4 wallpapers", self.run_lib().stdout)

    def test_own_turns_links_into_hard_links_with_the_same_names_and_data(self):
        self.run_lib()
        r = self.run_lib("--own")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("4 links in", r.stdout)
        for p in self.dest.iterdir():
            self.assertFalse(p.is_symlink(), p.name)
        src = self.themes / "Beta/wallpapers/b1.jpg"
        mine = self.dest / "Beta - b1.jpg"
        self.assertEqual(mine.read_bytes(), b"Beta/b1.jpg")
        self.assertTrue(os.path.samefile(src, mine))             # one copy of the data on disk
        self.assertEqual(os.stat(mine).st_nlink, 2)

    def test_the_wallpapers_survive_removing_the_themes(self):
        self.run_lib()
        self.run_lib("--own")
        shutil.rmtree(self.themes)
        self.assertEqual((self.dest / "Alpha - a1.png").read_bytes(), b"Alpha/a1.png")
        self.assertEqual(len(self.names()), 4)
        r = self.run_lib()                                       # nothing to drop, nothing to add
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.names()), 4)

    def test_own_is_idempotent_and_a_later_default_run_adds_no_link(self):
        self.run_lib()
        self.run_lib("--own")
        self.assertIn("0 links in", self.run_lib("--own").stdout)
        self.assertIn("0 new, 4 wallpapers", self.run_lib().stdout)
        self.assertEqual([p for p in self.dest.iterdir() if p.is_symlink()], [])

    def test_own_leaves_a_broken_link_and_a_file_of_the_user_alone(self):
        self.run_lib()
        (self.dest / "mine.png").write_bytes(b"user's own")
        (self.themes / "Alpha/wallpapers/a1.png").unlink()       # its link is now broken
        r = self.run_lib("--own")
        self.assertIn("1 broken left as they are", r.stdout)
        self.assertTrue((self.dest / "Alpha - a1.png").is_symlink())
        self.assertEqual((self.dest / "mine.png").read_bytes(), b"user's own")
        self.assertEqual(os.stat(self.dest / "mine.png").st_nlink, 1)

    def test_own_removes_what_an_interrupted_run_left(self):
        self.run_lib()
        (self.dest / ".own.AbC123").write_bytes(b"half")
        self.run_lib("--own")
        self.assertFalse((self.dest / ".own.AbC123").exists())

    def test_clean_removes_only_links_not_owned_files(self):
        self.run_lib()
        self.run_lib("--own")
        self.run_lib("--clean")
        self.assertEqual(len(self.names()), 4)                   # files of the folder are never touched

    def test_unknown_option_prints_the_help_with_every_mode(self):
        r = self.run_lib("--nope")
        self.assertEqual(r.returncode, 2)
        for word in ("--own", "--clean", "next | prev | random"):
            self.assertIn(word, r.stderr + r.stdout)

# Stand-ins that log what they were asked, in order. hyde-shell behaves like HyDE's: it takes a while,
# replaces wall.set, shows its image through awww at the end and leaves a background job behind.
AWWW = """#!/bin/sh
echo "show ${2##*/}" >>"$LOG"
"""
HYDE = """#!/bin/sh
echo "start ${4##*/}" >>"$LOG"
sleep "${HYDE_TAKES:-0}"
ln -sfn "$4" "$XDG_CACHE_HOME/hyde/wall.set"
awww img "$4"
sleep 5 >/dev/null 2>&1 &
echo "end ${4##*/}" >>"$LOG"
exit "${HYDE_RC:-0}"
"""


class Stepping(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.walls = self.tmp / "Pictures/Wallpapers"
        self.walls.mkdir(parents=True)
        for n in "abcde":
            (self.walls / f"{n}.png").write_bytes(n.encode())
        (self.tmp / "cache/hyde").mkdir(parents=True)
        (self.tmp / "cache/hyde/wall.set").symlink_to(self.walls / "a.png")
        (self.tmp / "run").mkdir()
        (self.tmp / "bin").mkdir()
        for name, body in {"awww": AWWW, "hyde-shell": HYDE}.items():
            (self.tmp / "bin" / name).write_text(body)
            (self.tmp / "bin" / name).chmod(0o755)
        self.log = self.tmp / "log"
        self.env = dict(os.environ, PATH=f"{self.tmp / 'bin'}:{os.environ['PATH']}", LOG=str(self.log),
                        XDG_PICTURES_DIR=str(self.tmp / "Pictures"), XDG_CACHE_HOME=str(self.tmp / "cache"),
                        XDG_RUNTIME_DIR=str(self.tmp / "run"), WALLPAPER_SETTLE="0.8")

    def start(self, *args, **env):
        return subprocess.Popen(["bash", str(SCRIPT), *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env=dict(self.env, **env))

    def lines(self, word):
        return [line.split()[1] for line in self.log.read_text().splitlines() if line.startswith(word + " ")]

    def wait_for(self, line):
        until = time.monotonic() + 10
        while not (self.log.exists() and line in self.log.read_text().splitlines()):
            self.assertLess(time.monotonic(), until, f"never logged: {line}")
            time.sleep(0.02)

    def test_quick_steps_show_every_picture_but_colour_only_the_last(self):
        runs = []
        for n in "bcde":
            runs.append(self.start("next"))
            self.wait_for(f"show {n}.png")
        self.assertEqual([r.wait(timeout=20) for r in runs], [0, 0, 0, 0])
        self.assertEqual(self.lines("start"), ["e.png"])
        self.assertEqual(self.lines("show")[:4], ["b.png", "c.png", "d.png", "e.png"])

    def test_colours_wait_for_the_pause(self):
        began = time.monotonic()
        run = self.start("next", WALLPAPER_SETTLE="1.5")
        self.wait_for("start b.png")
        self.assertGreaterEqual(time.monotonic() - began, 1.5)
        run.wait(timeout=20)

    def test_a_step_during_the_colours_runs_after_them_and_stays_on_screen(self):
        first = self.start("next", HYDE_TAKES="1.5")
        self.wait_for("start b.png")
        second = self.start("next", HYDE_TAKES="0.2")
        self.assertEqual((first.wait(timeout=20), second.wait(timeout=20)), (0, 0))
        events = [e for e in self.log.read_text().splitlines() if not e.startswith("show")]
        self.assertEqual(events, ["start b.png", "end b.png", "start c.png", "end c.png"])
        log = self.log.read_text().splitlines()
        # The older run puts the newer picture back after HyDE showed its own.
        self.assertIn("show c.png", log[log.index("end b.png"):log.index("start c.png")])

    def test_set_does_not_wait_passes_the_status_on_and_frees_the_lock(self):
        began = time.monotonic()
        for n, rc in (("c", "0"), ("d", "3")):
            run = self.start("set", str(self.walls / f"{n}.png"), WALLPAPER_SETTLE="30", HYDE_RC=rc)
            self.assertEqual(run.wait(timeout=20), int(rc))
        self.assertLess(time.monotonic() - began, 4)   # HyDE's background job must not keep the lock
        self.assertEqual(self.lines("start"), ["c.png", "d.png"])

    def test_a_pick_left_by_a_dead_run_is_ignored(self):
        state = self.tmp / "run/wallpaper-library"
        state.mkdir()
        gone = subprocess.Popen(["true"])
        gone.wait()
        (state / "pending").write_text(f"{gone.pid}\n{self.walls / 'd.png'}\n")
        self.start("next", WALLPAPER_SETTLE="0").wait(timeout=20)
        self.assertEqual(self.lines("start"), ["b.png"])


if __name__ == "__main__":
    unittest.main()
