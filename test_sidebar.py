"""Check the rendered sidebar for the graph from Sphinx issue 13012."""

import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin
from xml.etree import ElementTree

from sphinx.testing.util import SphinxTestApp


def write_project(directory: Path, root: str) -> Path:
    src = directory / "src"
    (src / "_templates").mkdir(parents=True)
    (src / "extra").mkdir()
    (src / "conf.py").write_text(
        f"root_doc = {root!r}\n"
        "html_theme = 'basic'\n"
        "templates_path = ['_templates']\n"
        "html_sidebars = {'**': ['navigation.html']}\n",
        encoding="utf8",
    )
    (src / "_templates/navigation.html").write_text(
        '<nav id="test">{{ toctree(collapse=True) }}</nav>', encoding="utf8"
    )
    # The selected parent for Alpha is whichever root sorts last.
    graph = {
        root: ["alpha"],
        "orphan_root": ["alpha", "extra/bravo"],
        "alpha": ["delta"],
        "delta": [],
        "extra/bravo": ["charlie"],
        "extra/charlie": [],
        "alone": [],
        "cycle1": ["cycle2"],
        "cycle2": ["cycle1"],
    }
    for name, children in graph.items():
        text = ":orphan:\n\n" if name in {"alone", "orphan_root"} else ""
        text += f"{name}\n{'=' * len(name)}\n"
        if children:
            text += "\n.. toctree::\n\n" + "".join(f"   {c}\n" for c in children)
        (src / f"{name}.rst").write_text(text, encoding="utf8")

    return src


class SidebarTest(unittest.TestCase):
    def test_navigation(self) -> None:
        for builder in ("html", "dirhtml"):
            for root in ("index", "zguide"):
                with (
                    self.subTest(builder=builder, root=root),
                    TemporaryDirectory() as tmp,
                ):
                    self.check_build(Path(tmp), builder, root)

    def check_build(self, directory: Path, builder: str, root: str) -> None:
        src = write_project(directory, root)
        warnings = StringIO()
        app = SphinxTestApp(builder, srcdir=src, warning=warnings)
        try:
            self.check_pages(app, root, warnings)
        finally:
            app.cleanup()

    def check_pages(self, app: SphinxTestApp, root: str, warnings: StringIO) -> None:
        app.build()
        messages = warnings.getvalue().splitlines()
        self.assertTrue(messages, "The fixture includes an intentional cycle")
        for message in messages:
            self.assertIn("circular toctree", message)
        shared = ["alpha", "delta"]
        if root < "orphan_root":
            shared.append("extra/bravo")
        expected = {
            root: ["alpha"],
            "orphan_root": ["alpha", "extra/bravo"],
            "alpha": shared,
            "delta": shared,
            "extra/bravo": ["alpha", "extra/bravo", "extra/charlie"],
            "extra/charlie": ["alpha", "extra/bravo", "extra/charlie"],
            "alone": ["alpha"],
            "genindex": ["alpha"],
            "cycle1": ["alpha"],
            "cycle2": ["alpha"],
        }
        for name, labels in expected.items():
            with self.subTest(page=name):
                page = app.builder.get_output_path(name)
                html = page.read_text(encoding="utf8")
                _, opening, rest = html.partition('<nav id="test">')
                self.assertTrue(opening, "Missing navigation block")
                fragment, closing, _ = rest.partition("</nav>")
                self.assertTrue(closing, "Unclosed navigation block")
                links = ElementTree.fromstring(fragment.strip()).findall(".//a")
                self.assertEqual([a.text for a in links], labels)
                base = "/" + app.builder.get_target_uri(name)
                for link, target in zip(links, labels, strict=True):
                    resolved = urljoin(base, link.attrib["href"])
                    self.assertEqual(resolved, "/" + app.builder.get_target_uri(target))
                    current = "current" in link.attrib["class"].split()
                    self.assertEqual(current, target == name, target)


if __name__ == "__main__":
    unittest.main()
