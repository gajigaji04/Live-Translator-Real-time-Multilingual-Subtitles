import asyncio

from app.output.caption import Caption
from app.output.formatter import CaptionFormatter


class TextFileOutput:

    def __init__(
        self,
        filename: str,
        language: str = "JA",
        formatter: CaptionFormatter | None = None,
    ):

        self.filename = filename
        self.language = language

        self.formatter = (
            formatter
            if formatter is not None
            else CaptionFormatter()
        )

    async def write(
        self,
        caption: Caption,
    ):

        formatted_text = (
            self.formatter.format_text(
                caption,
                self.language,
            )
        )

        await asyncio.to_thread(
            self._write_sync,
            formatted_text,
        )

    def _write_sync(
        self,
        text: str,
    ):

        with open(
            self.filename,
            "w",
            encoding="utf-8",
        ) as f:

            f.write(text)