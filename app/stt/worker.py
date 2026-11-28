import asyncio
import time

from app.audio.vad import SpeechSegmenter
from app.config import (
    SAMPLE_RATE,
    VAD_THRESHOLD,
    MIN_SPEECH_MS,
    MIN_SILENCE_MS,
    MAX_SEGMENT_MS,
    PARTIAL_INTERVAL_MS,
)
from app.stt.whisper import WhisperSTT


class STTWorker:
    """
    VAD와 Whisper를 별도 루프로 분리한다.

        audio_queue → [VAD loop] → segment_queue → [STT loop] → result_queue
                            ↓                                     ↑
                      partial_queue → [Partial loop] ─────────────┘

    Whisper가 긴 발화를 처리하는 동안에도 VAD 루프가 audio_queue를
    계속 비우므로 마이크 chunk가 버려지지 않는다.

    Partial loop는 발화 중에 중간 결과(status="partial")를 만든다.
    확정 segment 처리가 밀려 있으면 중간 결과는 건너뛴다.
    """

    def __init__(
        self,
        audio_queue: asyncio.Queue,
        result_queue: asyncio.Queue,
    ):
        self.audio_queue = audio_queue
        self.result_queue = result_queue

        self.segment_queue: asyncio.Queue = asyncio.Queue(maxsize=10)

        # 중간 결과는 최신 1개만 유지한다.
        self.partial_queue: asyncio.Queue = asyncio.Queue(maxsize=1)

        # 확정 segment를 STT 중인지 여부 (중간 결과 우선순위 판단용)
        self.stt_busy = False

        self.segmenter = SpeechSegmenter(
            sample_rate=SAMPLE_RATE,
            min_speech_ms=MIN_SPEECH_MS,
            min_silence_ms=MIN_SILENCE_MS,
            speech_threshold=VAD_THRESHOLD,
            max_segment_ms=MAX_SEGMENT_MS,
            partial_interval_ms=PARTIAL_INTERVAL_MS,
        )

        self.stt = WhisperSTT()

    async def run(self):

        print("[STT Worker] Started")

        await asyncio.gather(
            self._vad_loop(),
            self._stt_loop(),
            self._partial_loop(),
        )

    # =========================
    # VAD
    # =========================

    async def _vad_loop(self):

        while True:

            chunk = await self.audio_queue.get()

            try:
                for segment in self.segmenter.process(chunk):

                    try:
                        self.segment_queue.put_nowait(segment)

                    except asyncio.QueueFull:
                        print("[VAD] Segment queue full - dropping segment")

                if PARTIAL_INTERVAL_MS > 0:

                    partial = self.segmenter.take_partial()

                    if partial is not None:
                        self._put_partial(partial)

            except Exception as error:
                print("[VAD Error]", repr(error))

            finally:
                self.audio_queue.task_done()

    def _put_partial(self, partial: dict):

        # 아직 처리되지 않은 이전 중간 결과는 버리고 최신 것만 넣는다.
        if self.partial_queue.full():
            try:
                self.partial_queue.get_nowait()

            except asyncio.QueueEmpty:
                pass

        self.partial_queue.put_nowait(partial)

    # =========================
    # STT (확정)
    # =========================

    async def _stt_loop(self):

        while True:

            segment = await self.segment_queue.get()

            try:
                print("[STT Worker] Transcribing...")

                self.stt_busy = True

                try:
                    result = await self._transcribe(segment, "final")

                finally:
                    self.stt_busy = False

                if result is None:
                    print("[STT Worker] Empty or filtered result")
                    continue

                self._push_result(result)

            except Exception as error:
                print("[STT Error]", repr(error))

            finally:
                self.segment_queue.task_done()

    # =========================
    # STT (중간 결과)
    # =========================

    async def _partial_loop(self):

        while True:

            partial = await self.partial_queue.get()

            # 확정 자막 처리가 밀려 있으면 중간 결과는 건너뛴다.
            if self.stt_busy or not self.segment_queue.empty():
                continue

            try:
                result = await self._transcribe(partial, "partial")

                if result is not None:
                    self._push_result(result)

            except Exception as error:
                print("[Partial Error]", repr(error))

    # =========================
    # Common
    # =========================

    async def _transcribe(
        self,
        segment: dict,
        status: str,
    ) -> dict | None:

        stt_start = time.perf_counter()

        result = await asyncio.to_thread(
            self.stt.transcribe,
            segment["audio"],
        )

        stt_latency = time.perf_counter() - stt_start

        if not result["text"]:
            return None

        result.update(
            start_time=segment["start_time"],
            end_time=segment["end_time"],
            speech_duration=segment["speech_duration"],
            vad_latency=segment["vad_latency"],
            stt_latency=stt_latency,
            status=status,
        )

        return result

    def _push_result(self, result: dict):

        try:
            self.result_queue.put_nowait(result)

        except asyncio.QueueFull:
            print("[STT Worker] Result queue full - dropping result")
