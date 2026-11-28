import aiohttp

from app.config import (
    TRANSLATION_PROVIDER,
    DEEPL_API_KEY,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)


class Translator:

    def __init__(self):
        self.provider = TRANSLATION_PROVIDER.lower()

        self.session: aiohttp.ClientSession | None = None

    # =========================
    # Session
    # =========================

    async def start(self):
        """
        번역 API 요청에 사용할 HTTP Session을 생성한다.

        프로그램 실행 중 하나의 Session을 재사용해서
        매번 HTTP 연결을 새로 생성하는 비용을 줄인다.
        """

        if self.session is None:

            timeout = aiohttp.ClientTimeout(
                total=10
            )

            self.session = aiohttp.ClientSession(
                timeout=timeout
            )

    async def close(self):
        """
        HTTP Session을 안전하게 종료한다.
        """

        if self.session is not None:

            await self.session.close()

            self.session = None

    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:

        if not text.strip():
            return ""

        # 같은 언어면 번역하지 않는다.
        if (
            source_language.lower()
            == target_language.lower()
        ):
            return text

        # Session이 아직 없으면 생성한다.
        if self.session is None:
            await self.start()

        if self.provider == "deepl":

            return await self._deepl(
                text,
                source_language,
                target_language,
            )

        if self.provider == "openai":

            return await self._openai(
                text,
                source_language,
                target_language,
            )

        raise ValueError(
            f"Unknown translation provider: "
            f"{self.provider}"
        )

    # =========================
    # DeepL
    # =========================

    async def _deepl(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:

        if not DEEPL_API_KEY:

            raise RuntimeError(
                "DEEPL_API_KEY is not configured."
            )

        if self.session is None:

            raise RuntimeError(
                "Translator session is not started."
            )

        url = (
            "https://api-free.deepl.com/v2/translate"
        )

        headers = {
            "Authorization":
                f"DeepL-Auth-Key {DEEPL_API_KEY}",
            "Content-Type":
                "application/x-www-form-urlencoded",
        }

        data = {
            "text": text,
            "target_lang":
                target_language.upper(),
        }

        if source_language:

            data["source_lang"] = (
                source_language.upper()
            )

        async with self.session.post(
            url,
            headers=headers,
            data=data,
        ) as response:

            if response.status != 200:

                body = await response.text()

                raise RuntimeError(
                    f"DeepL error: "
                    f"{response.status} "
                    f"{body}"
                )

            result = await response.json()

            translations = result.get(
                "translations",
                [],
            )

            if not translations:
                return ""

            return translations[0].get(
                "text",
                "",
            )

    # =========================
    # OpenAI
    # =========================

    async def _openai(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:

        if not OPENAI_API_KEY:

            raise RuntimeError(
                "OPENAI_API_KEY is not configured."
            )

        if self.session is None:

            raise RuntimeError(
                "Translator session is not started."
            )

        url = (
            "https://api.openai.com/v1/chat/completions"
        )

        headers = {
            "Authorization":
                f"Bearer {OPENAI_API_KEY}",
            "Content-Type":
                "application/json",
        }

        source_part = (
            f"from {source_language} "
            if source_language
            else ""
        )

        prompt = (
            f"Translate the following text "
            f"{source_part}to {target_language}.\n\n"
            f"Return only the translation.\n\n"
            f"Text:\n{text}"
        )

        payload = {
            "model": OPENAI_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "temperature": 0,
        }

        async with self.session.post(
            url,
            headers=headers,
            json=payload,
        ) as response:

            if response.status != 200:

                body = await response.text()

                raise RuntimeError(
                    f"OpenAI error: "
                    f"{response.status} "
                    f"{body}"
                )

            result = await response.json()

            return (
                result["choices"][0]
                ["message"]["content"]
                .strip()
            )
