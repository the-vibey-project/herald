"""Draws quote cards with Pillow's bundled font, so no font file has to ship."""

import io

from PIL import Image, ImageDraw, ImageFont

from herald.application.interfaces.card_renderer_interface import CardRendererInterface

SIZE = 1080
MARGIN = 100
BACKGROUND = (18, 26, 44)
INK = (244, 240, 230)
ACCENT = (214, 168, 72)


class QuoteCardRenderer(CardRendererInterface):
    """A square card: the line in large type, a rule, and a footer."""

    def render(self, text: str, footer: str) -> bytes:
        """Return the card as JPEG bytes (Instagram accepts JPEG only)."""
        image = Image.new("RGB", (SIZE, SIZE), BACKGROUND)
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=68)
        lines = self._wrap(draw, text, font, SIZE - 2 * MARGIN)
        height = len(lines) * 88
        top = (SIZE - height) // 2 - 40
        for number, line in enumerate(lines):
            draw.text((MARGIN, top + number * 88), line, font=font, fill=INK)
        rule_y = top + height + 30
        draw.rectangle((MARGIN, rule_y, MARGIN + 140, rule_y + 6), fill=ACCENT)
        draw.text((MARGIN, rule_y + 36), footer, font=ImageFont.load_default(size=40), fill=ACCENT)
        out = io.BytesIO()
        image.save(out, "JPEG", quality=92)
        return out.getvalue()

    @staticmethod
    def _wrap(
        draw: ImageDraw.ImageDraw,
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        width: int,
    ) -> list[str]:
        lines: list[str] = []
        current = ""
        for word in text.split():
            trial = f"{current} {word}".strip()
            if current and draw.textlength(trial, font=font) > width:
                lines.append(current)
                current = word
            else:
                current = trial
        return [*lines, current]
