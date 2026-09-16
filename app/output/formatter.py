from app.output.caption import Caption


class CaptionFormatter:
    """
    Caption 데이터를 실제 출력 형태에 맞게 가공한다.

    Caption 자체의 원본 데이터는 수정하지 않고,
    TXT / OBS 등의 출력 단계에서 사용할 문자열을 만든다.
    """

    # 언어별 한 줄 최대 길이
    DEFAULT_MAX_LENGTH = {
        "KO": 20,
        "JA": 20,
        "ZH": 20,
        "EN": 30,
    }

    def __init__(
        self,
        max_lines: int = 2,
        max_length: dict[str, int] | None = None,
    ):
        self.max_lines = max_lines

        self.max_length = (
            max_length
            if max_length is not None
            else self.DEFAULT_MAX_LENGTH.copy()
        )

    def format_text(
        self,
        caption: Caption,
        language: str,
    ) -> str:
        """
        Caption에서 특정 언어의 번역문을 가져와
        방송 자막용 문자열로 변환한다.
        """

        language = language.upper()

        text = self._get_text(
            caption,
            language,
        )

        if not text:
            return ""

        max_length = self.max_length.get(
            language,
            20,
        )

        return self._wrap_text(
            text,
            max_length,
        )

    def _get_text(
        self,
        caption: Caption,
        language: str,
    ) -> str:
        """
        지정된 언어의 번역문을 가져온다.

        번역이 존재하지 않으면 원문을 사용한다.
        """

        translated_text = caption.translations.get(
            language,
            "",
        )

        if translated_text:
            return translated_text.strip()

        return caption.source_text.strip()

    def _wrap_text(
        self,
        text: str,
        max_length: int,
    ) -> str:
        """
        문장을 최대 2줄로 나눈다.

        영어는 단어 단위로 줄바꿈하고,
        한국어 / 일본어 / 중국어는 문자 길이를 기준으로 처리한다.
        """

        text = text.strip()

        if not text:
            return ""

        if len(text) <= max_length:
            return text

        if self.max_lines <= 1:
            return text[:max_length]

        if " " in text:
            return self._wrap_by_words(
                text,
                max_length,
            )

        return self._wrap_by_characters(
            text,
            max_length,
        )

    def _wrap_by_words(
        self,
        text: str,
        max_length: int,
    ) -> str:
        """
        공백을 기준으로 자연스럽게 줄바꿈한다.

        주로 영어 문장에 사용된다.
        """

        words = text.split()

        lines: list[str] = []
        current_line = ""

        for word in words:

            if not current_line:
                current_line = word
                continue

            candidate = (
                f"{current_line} {word}"
            )

            if len(candidate) <= max_length:
                current_line = candidate
                continue

            lines.append(current_line)
            current_line = word

            if len(lines) >= self.max_lines - 1:
                break

        if current_line:
            lines.append(current_line)

        # 아직 처리하지 못한 문장이 있다면
        # 마지막 줄에 이어 붙인다.
        remaining_words = words[
            sum(
                len(line.split())
                for line in lines
            ):
        ]

        if (
            remaining_words
            and len(lines) >= self.max_lines
        ):
            last_index = self.max_lines - 1

            remaining_text = " ".join(
                remaining_words
            )

            lines[last_index] = (
                lines[last_index]
                + " "
                + remaining_text
            )

        return "\n".join(
            lines[:self.max_lines]
        )

    def _wrap_by_characters(
        self,
        text: str,
        max_length: int,
    ) -> str:
        """
        공백이 없는 언어를 문자 단위로 줄바꿈한다.

        한국어 / 일본어 / 중국어 등에 사용할 수 있다.
        """

        lines: list[str] = []

        for start in range(
            0,
            len(text),
            max_length,
        ):

            lines.append(
                text[
                    start:start + max_length
                ]
            )

            if len(lines) >= self.max_lines:
                break

        return "\n".join(lines)
