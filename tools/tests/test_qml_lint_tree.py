"""tools/qml-lint.sh: what the throwaway import tree must give qmllint 6.12.1. A stand-in qmllint records it.

It reports "Failed to import" for a module that declares no type of its own, such as Quickshell.Hyprland, and
then knows none of the types it re-exports: the tree carries a patched description of those modules.

It follows a symlink to the real directory, where there is no qmldir, and then forgets which types are
singletons: the tree holds copies, each file is linted there, and the paths in the output are the repository's.
"""
import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/qml-lint.sh"

# Prints the version, otherwise copies every module description found in the -I directories after the first
# (the first is Qt's own) to $SEEN, because the script removes its tree when it ends. For the file it was given
# it prints one warning saying how that file reached it.
FAKE_QMLLINT = textwrap.dedent("""\
    #!/usr/bin/env bash
    [ "$1" = --version ] && { echo "qmllint 6.12.1"; exit 0; }
    dirs=()
    while [ $# -gt 0 ]; do if [ "$1" = -I ]; then dirs+=("$2"); shift; else file=$1; fi; shift; done
    kind=copy; [ -L "$file" ] && kind=symlink
    beside=no; grep -qs "^singleton ${file##*/} \\|^singleton .* ${file##*/}$" "${file%/*}/qmldir" && beside=singleton
    echo "Warning: $file:1:1: $kind $beside [import]"
    for d in "${dirs[@]:1}"; do
        [ -d "$d/Quickshell" ] && cp -r "$d/Quickshell/." "$SEEN/"
    done
    exit 0
    """)


def module(types_dir, name, qmldir, qmltypes):
    d = types_dir / name
    d.mkdir(parents=True)
    (d / "qmldir").write_text(qmldir)
    (d / f"{name.lower()}.qmltypes").write_text(qmltypes)


class Tree(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        config = self.tmp / "repo/Configs/.config/quickshell"
        (config / "bar").mkdir(parents=True)
        (config / "island").mkdir()
        (config / "bar/A.qml").write_text("import QtQuick\nItem {}\n")
        self.types = self.tmp / "types"
        self.types.mkdir()
        self.seen = self.tmp / "seen"
        self.seen.mkdir()
        (self.tmp / "qt").mkdir()
        self.qmllint = self.tmp / "qmllint"
        self.qmllint.write_text(FAKE_QMLLINT)
        self.qmllint.chmod(0o755)

    def lint(self):
        env = dict(os.environ, QMLLINT=str(self.qmllint), QS_TYPES=str(self.types), QT_QML=str(self.tmp / "qt"),
                   QML_LINT_REPO=str(self.tmp / "repo"), SEEN=str(self.seen), TMPDIR=str(self.tmp))
        r = subprocess.run(["bash", str(SCRIPT), "--raw"], check=False, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stderr, "")
        return r.stdout.splitlines()

    def test_empty_reexporting_module_gets_one_exported_type(self):
        qmldir = "module Quickshell.Hyprland\ntypeinfo hyprland.qmltypes\nimport Quickshell.Hyprland._Ipc\n"
        module(self.types, "Hyprland", qmldir, "import QtQuick.tooling 1.2\n\nModule {}\n")
        self.lint()
        self.assertEqual((self.seen / "Hyprland/qmldir").read_text(), qmldir)
        stub = (self.seen / "Hyprland/hyprland.qmltypes").read_text()
        self.assertIn('exports: ["Quickshell.Hyprland/QmlLintStub 0.0"]', stub)
        self.assertTrue(stub.startswith("import QtQuick.tooling 1.2\n"))

    def test_modules_with_types_or_without_reexports_are_left_alone(self):
        module(self.types, "Wayland", "module Quickshell.Wayland\nimport Quickshell.Wayland._Screencopy\n",
               "import QtQuick.tooling 1.2\nModule {\n    Component { name: \"X\" }\n}\n")
        module(self.types, "Empty", "module Quickshell.Empty\n", "import QtQuick.tooling 1.2\nModule {}\n")
        self.lint()
        self.assertEqual(list(self.seen.iterdir()), [])

    def test_files_are_linted_as_copies_beside_their_qmldir_and_reported_with_repository_paths(self):
        config = self.tmp / "repo/Configs/.config/quickshell"
        (config / "bar/services").mkdir()
        (config / "bar/services/S.qml").write_text("pragma Singleton\nimport QtQuick\nQtObject {}\n")
        (config / "bar/services/Late.qml").write_text("import QtQuick\npragma Singleton\nQtObject {}\n")
        (config / "bar/services/Plain.qml").write_text("// not a `pragma Singleton` file\nimport QtQuick\nItem {}\n")
        (config / "shell.qml").write_text("import QtQuick\nItem {}\n")
        out = self.lint()
        base = "Warning: Configs/.config/quickshell/"
        self.assertIn(base + "bar/services/S.qml:1:1: copy singleton [import]", out)
        self.assertIn(base + "shell.qml:1:1: copy no [import]", out)
        self.assertIn(base + "bar/services/Late.qml:1:1: copy singleton [import]", out)
        self.assertIn(base + "bar/services/Plain.qml:1:1: copy no [import]", out)


if __name__ == "__main__":
    unittest.main()
