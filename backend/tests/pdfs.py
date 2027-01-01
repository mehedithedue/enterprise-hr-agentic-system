from io import BytesIO

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def make_pdf(*pages: str) -> bytes:
    """A small real PDF. A line that starts with "# " is larger, like a heading. An empty text
    leaves the page blank."""
    writer = PdfWriter()
    font = {"/Type": "/Font", "/Subtype": "/Type1", "/BaseFont": "/Helvetica"}
    names = DictionaryObject({NameObject(k): NameObject(v) for k, v in font.items()})
    fonts = DictionaryObject({NameObject("/F1"): names})
    for text in pages:
        page = writer.add_blank_page(width=612, height=792)
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
        if text:
            content = DecodedStreamObject()
            content.set_data("\n".join(draw(text)).encode())
            page[NameObject("/Contents")] = writer._add_object(content)
    file = BytesIO()
    writer.write(file)
    return file.getvalue()


def draw(text: str) -> list[str]:
    drawn = []
    for number, line in enumerate(text.split("\n")):
        size = 18 if line.startswith("# ") else 12
        y = 750 - 20 * number
        drawn.append(f"BT /F1 {size} Tf 72 {y} Td ({line.removeprefix('# ')}) Tj ET")
    return drawn
