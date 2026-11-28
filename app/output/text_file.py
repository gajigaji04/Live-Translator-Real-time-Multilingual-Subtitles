import asyncio
import os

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
        self.formatter = formatter or CaptionFormatter()

    async def write(
        self,
        caption: Caption,
    ):
        text = self.formatter.format_text(caption, self.language)

        await asyncio.to_thread(self._write_sync, text)

    def _write_sync(
        self,
        text: str,
    ):
        """
        임시 파일에 쓴 뒤 교체해서 OBS가 빈 파일이나
        쓰다 만 파일을 읽지 않도록 한다.
        """

        tmp_path = f"{self.filename}.tmp"

        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(text)

        try:
            os.replace(tmp_path, self.filename)

        except PermissionError:
            # Windows에서 OBS가 파일을 잡고 있으면 교체가 실패할 수 있다.
            with open(self.filename, "w", encoding="utf-8") as f:
                f.write(text)

            os.remove(tmp_path)
