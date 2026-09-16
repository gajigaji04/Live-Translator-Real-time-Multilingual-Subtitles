import asyncio
import numpy as np

from app.audio.vad import SpeechSegmenter
from app.stt.whisper import WhisperSTT


class STTWorker:

    def __init__(
        self,
        audio_queue: asyncio.Queue,
        result_queue: asyncio.Queue,
    ):
        self.audio_queue = audio_queue
        self.result_queue = result_queue

        self.segmenter = SpeechSegmenter(
            sample_rate=16000,
            threshold=0.01,
            min_speech_ms=250,
            min_silence_ms=400,
        )

        self.stt = WhisperSTT()

    async def run(self):

        print(
            "[STT Worker] Started"
        )

        while True:

            chunk = await self.audio_queue.get()

            try:

                segment_result = (
                    self.segmenter.process(
                        chunk
                    )
                )

                if segment_result is None:
                    continue

                # -------------------------
                # VAD 결과
                # -------------------------

                segment = segment_result["audio"]

                start_time = (
                    segment_result["start_time"]
                )

                end_time = (
                    segment_result["end_time"]
                )

                print(
                    "[STT Worker] "
                    "Transcribing..."
                )

                # Whisper는 CPU를 오래 점유할 수 있으므로
                # asyncio event loop를 막지 않도록
                # 별도 thread에서 실행한다.
                result = await asyncio.to_thread(
                    self.stt.transcribe,
                    segment,
                )

                text = result["text"]

                if not text:
                    continue

                # -------------------------
                # 시간 정보 추가
                # -------------------------

                result["start_time"] = start_time
                result["end_time"] = end_time

                await self.result_queue.put(
                    result
                )

            finally:

                self.audio_queue.task_done()