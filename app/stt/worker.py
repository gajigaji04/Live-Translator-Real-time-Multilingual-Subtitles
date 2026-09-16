import asyncio
import time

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

        print("[STT Worker] Started")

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

                segment = segment_result["audio"]

                start_time = segment_result[
                    "start_time"
                ]

                end_time = segment_result[
                    "end_time"
                ]

                # -------------------------
                # Latency 측정 시작
                # -------------------------

                pipeline_start = (
                    time.perf_counter()
                )

                # -------------------------
                # STT
                # -------------------------

                print(
                    "[STT Worker] "
                    "Transcribing..."
                )

                stt_start = (
                    time.perf_counter()
                )

                result = await asyncio.to_thread(
                    self.stt.transcribe,
                    segment,
                )

                stt_elapsed = (
                    time.perf_counter()
                    - stt_start
                )

                text = result["text"]

                if not text:
                    continue

                # -------------------------
                # 결과에 시간 정보 추가
                # -------------------------

                result["start_time"] = (
                    start_time
                )

                result["end_time"] = (
                    end_time
                )

                result["stt_latency"] = (
                    stt_elapsed
                )

                result["pipeline_start"] = (
                    pipeline_start
                )

                await self.result_queue.put(
                    result
                )

            finally:

                self.audio_queue.task_done()
