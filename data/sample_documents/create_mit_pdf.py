"""Create a paginated PDF from the OSI MIT license text.

Source: https://opensource.org/license/mit (retrieved 2026-12-11).
PDF page numbers refer to this generated demonstration file.
"""
from pathlib import Path
import fitz

TEXT = """The MIT License
Version N/A; SPDX identifier: MIT

Copyright <YEAR> <COPYRIGHT HOLDER>

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE."""

def create(path: Path) -> None:
    pdf = fitz.open()
    page = pdf.new_page()
    # Use a standard PDF font and ASCII-safe typography for reliable extraction.
    text = TEXT.replace('“', '"').replace('”', '"')
    assert page.insert_textbox(fitz.Rect(60, 60, 535, 780), text, fontsize=11, lineheight=1.4) >= 0
    pdf.save(path)
    pdf.close()

if __name__ == "__main__":
    create(Path(__file__).with_name("mit-license.pdf"))
