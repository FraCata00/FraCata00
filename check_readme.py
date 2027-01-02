"""Checks README.md: its images are in the repository, and its HTML tags are well nested.

    python3 check_readme.py
"""

import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parent
VOID = {"br", "hr", "img", "source"}


class Readme(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open, self.errors, self.images = [], [], 0

    def error(self, message):
        self.errors.append(f"README.md:{self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("src", "srcset") and not (value or "").startswith("https://"):
                self.images += 1
                if not value or not (ROOT / value).is_file():
                    self.error(f"no image {value}")
        if tag == "p" and self.open:
            self.error(f"<p> inside <{self.open[-1][0]}>")
        if tag not in VOID:
            self.open.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if self.open and self.open[-1][0] == tag:
            self.open.pop()
        else:
            self.error(f"</{tag}> does not close the last open tag")


readme = Readme()
readme.feed((ROOT / "README.md").read_text())
readme.close()
readme.errors += [f"README.md:{line}: <{tag}> is never closed" for tag, line in readme.open]
if not readme.images:
    readme.errors.append("README.md: no images found")
if readme.errors:
    sys.exit("\n".join(readme.errors))
print(f"{readme.images} images found, tags well nested")
