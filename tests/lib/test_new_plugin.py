"""scripts/new_plugin.py: the code it chooses, what it refuses, and what it changes in the ready-made projects.
Runs on throwaway copies. python -m unittest discover -s tests/lib -p test_new_plugin.py -v"""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import new_plugin as np  # noqa: E402

CONFIG = 'set(wPLUGIN_NAME                "{}")\r\nset(wPLUGIN_MANUFACTURER_CODE   "WLAD")\r\nset(wPLUGIN_CODE  "{}")\r\n'


class NewPlugin(unittest.TestCase):
    def setUp(self):
        self.box = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.box, True)
        self.repo = self.plugin("MyDelay", *np.TEMPLATE)

    def plugin(self, folder, name, code):
        path = self.box / folder
        path.mkdir(parents=True)
        (path / "config.cmake").write_bytes(CONFIG.format(name, code).encode())
        return path

    def run_it(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            np.main(["--root", str(self.repo), *args])
        return out.getvalue()

    def settings(self):
        text = (self.repo / "config.cmake").read_bytes().decode()
        self.assertEqual(text.count("\r\n"), 3, "the file's line endings changed")
        return np.setting(text, "wPLUGIN_NAME"), np.setting(text, "wPLUGIN_CODE")

    def test_suggested_codes_are_usable_and_differ(self):
        taken = {}
        for name in ("MyDelay", "MyDelays", "Aeiou", "X", "Io", "808 Kick", "concept-reverb") * 30:
            code = np.suggest(name, taken)
            self.assertEqual(np.problem(code, taken), "")
            self.assertRegex(code, r"^[A-Z][a-z0-9]{3}$")
            taken[code.lower()] = name

    def test_refused_codes(self):
        for code in ("abc", "abcde", "abcd", "Ab-d", "8Abc", "Tmpl", "EXPL", "Expl", "mdlY"):
            self.assertTrue(np.problem(code, {"mdly": "Other"}), code)

    def test_codes_beside_this_repository_are_refused(self):
        self.plugin("One", "One", "Mydl")
        self.plugin("Two/staging", "Two", "MYDY")
        self.run_it("--name", "MyDelay", "--yes")
        name, code = self.settings()
        self.assertEqual(name, "MyDelay")
        self.assertNotIn(code.lower(), ("mydl", "mydy", "tmpl"))
        for used in ("MYDL", "Mydy"):
            with self.assertRaises(SystemExit):
                self.run_it("--name", "MyDelay", "--code", used, "--yes")

    def test_typed_code_is_kept_on_a_second_run(self):
        self.run_it("--name", "MyDelay", "--code", "MyD1", "--yes")
        self.run_it("--yes")
        self.assertEqual(self.settings(), ("MyDelay", "MyD1"))

    def test_template_name_and_unsafe_names_are_refused(self):
        for name in ("NewPluginTemplate", 'a"b', "a;b", "$x", ""):
            with self.assertRaises(SystemExit):
                self.run_it("--name", name or " ", "--yes")
        self.assertEqual(self.settings(), np.TEMPLATE)

    def test_projects_get_the_plugin(self):
        shutil.copytree(ROOT / np.PROJECTS, self.repo / np.PROJECTS)
        config = (ROOT / "config.cmake").read_text(encoding="utf-8")   # a plugin made from the template has its own
        was = np.setting(config, "wPLUGIN_NAME"), np.setting(config, "wPLUGIN_CODE")
        (self.repo / "config.cmake").write_bytes(CONFIG.format(*was).encode())
        folder = self.repo / np.PROJECTS

        def contents():   # by the path without the project's own name, which changes
            found = {}
            for p in folder.rglob("*"):
                if p.is_file():
                    key = p.relative_to(folder).as_posix()
                    for own in (self.settings()[0] + " ", was[0] + " "):
                        key = key.replace(own + np.PROJECT_NAME, np.PROJECT_NAME)
                    found[key] = p
            return found

        before = {key: p.read_bytes() for key, p in contents().items()}
        for name in ("MyDelay", "A Much Longer Plugin Name"):   # the second run retargets a retargeted project
            self.run_it("--name", name, "--code", "MyDl" if name == "MyDelay" else "Mlpn", "--yes")
            self.assertEqual(sorted(contents()), sorted(before), "a project was lost or added")
            for kind in ("cubase/{}.cpr", "reaper/{}.rpp", "logic/{}.logicx"):
                self.assertTrue((folder / kind.format(f"{name} {np.PROJECT_NAME}")).exists(), kind)
            for key, path in contents().items():
                data = path.read_bytes()
                if not np.retarget(path):
                    self.assertEqual(data, before[key], path)
                    continue
                self.assertNotEqual(data, before[key], path)
                for form in (lambda c: np.vst3_id("WLAD", c), lambda c: c.encode()[::-1],
                             lambda c: b"%d" % int.from_bytes(c.encode(), "big")):   # the three ways a host writes it
                    self.assertNotIn(form(was[1]), data, path)
                    self.assertGreaterEqual(data.count(form(self.settings()[1])), before[key].count(form(was[1])), path)
                self.assertNotIn(was[0][:11].encode(), data, path)
                self.assertIn(self.settings()[0][:11].encode(), data, path)
                if path.suffix != ".rpp":
                    self.assertEqual(len(data), len(before[key]), "a binary project must keep its length")

    def test_project_names(self):
        cubase = self.repo / np.PROJECTS / "cubase"
        cubase.mkdir(parents=True)
        for name in ("Test Project.cpr", "My song.cpr", "Test Project.bak"):
            (cubase / name).write_bytes(name.encode())
        self.run_it("--name", "MyDelay", "--code", "MyDl", "--yes")
        self.run_it("--yes")   # again: nothing more to do
        self.assertEqual(sorted(p.name for p in cubase.iterdir()),
                         ["My song.cpr", "MyDelay Test Project.cpr", "Test Project.bak"])
        (cubase / "Test Project.cpr").write_bytes(b"another")
        self.run_it("--yes")   # the name is taken: nothing is overwritten
        self.assertEqual((cubase / "MyDelay Test Project.cpr").read_bytes(), b"Test Project.cpr")
        self.assertEqual((cubase / "Test Project.cpr").read_bytes(), b"another")


if __name__ == "__main__":
    unittest.main()
