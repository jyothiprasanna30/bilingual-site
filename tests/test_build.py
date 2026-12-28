import contextlib, io, shutil, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build

class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.content = self.tmp / "content"
        shutil.copytree(ROOT / "content", self.content)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_build(self, date="2026-12-12"):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = build.main(["--content", str(self.content), "--out", str(self.tmp / "site"), "--date", date])
        return code, text.getvalue()

    def add(self, name, row):
        with open(self.content / name, "a", encoding="utf-8") as f:
            f.write("\n" + row + "\n")

    def page(self, path):
        return (self.tmp / "site" / path).read_text(encoding="utf-8")

    def test_missing_hindi_and_unknown_jetty_are_both_reported(self):
        self.add("jetties.csv", "j20,Test Ghat,,no,none")
        self.add("fares.csv", "j1,j99,10,5")
        code, message = self.run_build()
        self.assertEqual(code, 1)
        self.assertIn("jetty 'j20' has no Hindi name", message)
        self.assertIn("there is no jetty 'j99'", message)
        self.assertFalse((self.tmp / "site").exists())

    def test_notice_shows_on_last_day_only_until_then(self):
        self.add("notices.csv", "t1,2026-12-10,2026-12-12,info,TEST <b>x</b>,परीक्षण")
        self.run_build("2026-12-12")
        self.assertIn("TEST &lt;b&gt;x&lt;/b&gt;", self.page("en/index.html"))
        self.run_build("2026-12-13")
        self.assertNotIn("TEST", self.page("en/index.html"))
        self.run_build("2026-12-09")
        self.assertNotIn("TEST", self.page("en/index.html"))

if __name__ == "__main__":
    unittest.main()
