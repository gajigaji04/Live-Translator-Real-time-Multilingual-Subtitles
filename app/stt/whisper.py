import numpy as np

from faster_whisper import WhisperModel

from app.config import (
    WHISPER_MODEL,
    WHISPER_DEVICE,
    WHISPER_COMPUTE_TYPE,
    WHISPER_LANGUAGE,
    NO_SPEECH_THRESHOLD,
    LOGPROB_THRESHOLD,
)


class WhisperSTT:

    def __init__(self):

        print(f"Loading Whisper model: {WHISPER_MODEL}")

        self.model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )

        self.language = (
            None if WHISPER_LANGUAGE == "auto" else WHISPER_LANGUAGE
        )

    def transcribe(
        self,
        audio: np.ndarray,
    ) -> dict:

        segments, info = self.model.transcribe(
            audio,
            language=self.language,
            # 실시간 처리이므로 beam search를 최소화한다.
            beam_size=1,
            # 이전 문맥을 쓰지 않아 지연과 반복 환각을 줄인다.
            condition_on_previous_text=False,
            temperature=0.0,
            # VAD는 SpeechSegmenter에서 이미 수행한다.
            vad_filter=False,
            word_timestamps=False,
        )

        text_parts = []

        for segment in segments:

            # 무음인데 낮은 신뢰도로 만들어낸 문장
            # (예: "시청해주셔서 감사합니다")은 버린다.
            if (
                segment.no_speech_prob > NO_SPEECH_THRESHOLD
                and segment.avg_logprob < LOGPROB_THRESHOLD
            ):
                print(
                    "[STT] Filtered hallucination:",
                    segment.text.strip(),
                )
                continue

            text = segment.text.strip()

            if text:
                text_parts.append(text)

        return {
            "text": " ".join(text_parts),
            "language": info.language,
            "language_probability": info.language_probability,
        }
