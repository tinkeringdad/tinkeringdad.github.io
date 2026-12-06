import base64, io, os, sys, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(BUCKET="t", CLIENT_ID="c", ALLOWED_EMAILS="me@example.com")
import main  # noqa: E402

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def docx(paras):
    body = "".join(
        f'<w:p>{f"<w:pPr><w:pStyle w:val=\"{s}\"/></w:pPr>" if s else ""}<w:r><w:t>{t}</w:t></w:r></w:p>' for s, t in paras)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f'<w:document {W}><w:body>{body}</w:body></w:document>')
    return buf.getvalue()


class TextSources(unittest.TestCase):
    def setUp(self):
        self.store = {}
        main.get_bytes = lambda n: self.store.get(n)
        main.put = lambda n, d, c: self.store.__setitem__(n, d)
        main.secret = lambda: b"k" * 32
        self.client = main.app.test_client()
        self.auth = {"Authorization": "Bearer " + main.make_session("me@example.com")}

    def post(self, body):
        return self.client.post("/api/text", json=body, headers=self.auth)

    def test_docx_headings(self):
        md = main.docx_to_markdown(docx([("Title", "My Doc"), ("", "Intro."), ("Heading2", "Part One"), ("", "Body.")]))
        self.assertEqual(md, "# My Doc\n\nIntro.\n\n## Part One\n\nBody.")

    def test_html_to_markdown(self):
        md = main.html_to_markdown("<html><style>x{}</style><h1>T</h1><p>One <b>two</b>.</p><ul><li>a</li></ul><script>no()</script></html>")
        self.assertEqual(md, "# T\n\nOne two.\n\n- a")

    def test_paste_text_makes_chapters_and_recent(self):
        text = "# Claude Notes\n\n## First\n\n" + "Alpha. " * 250 + "\n\n## Second\n\n" + "Beta. " * 250
        r = self.post({"text": text})
        self.assertEqual(r.status_code, 200, r.get_json())
        d = r.get_json()
        self.assertTrue(d["id"].startswith("txt-"))
        self.assertEqual(d["title"], "Claude Notes")
        self.assertEqual(d["source"], "text")
        self.assertEqual([c["title"] for c in d["chapters"]], ["First", "Second"])
        self.assertEqual(d["chapters"][0]["blocks"][0]["t"], "Listening. Claude Notes.")
        lib = self.client.get("/api/home", headers=self.auth).get_json()
        self.assertEqual(lib["docs"][0]["source"], "text")
        again = self.client.get(f"/api/doc/{d['id']}", headers=self.auth)
        self.assertEqual(again.status_code, 200)

    def test_docx_upload(self):
        b64 = base64.b64encode(docx([("Heading1", "Plan"), ("", "Some words here.")])).decode()
        d = self.post({"docx": b64, "name": "plan.docx"}).get_json()
        self.assertEqual(d["title"], "Plan")

    def test_empty_rejected(self):
        self.assertEqual(self.post({"text": "  "}).status_code, 400)

    def test_needs_session(self):
        self.assertEqual(self.client.post("/api/text", json={"text": "hi there"}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
