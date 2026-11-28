import time

import numpy as np
import torch

from silero_vad import load_silero_vad


class SpeechSegmenter:
    """
    Silero VAD 기반 음성 구간 검출기.

    Silero VAD는 16kHz에서 정확히 512 샘플 단위만 입력받으므로
    들어온 chunk를 512 샘플 window로 잘라서 판정하고,
    남는 샘플은 다음 chunk와 이어 붙인다.

        Audio Chunk → 512 window → Silero VAD → Speech Segment

    발화가 max_segment_ms를 넘으면 무음을 기다리지 않고 구간을 확정한다.
    발화 중에는 take_partial()로 중간 결과용 구간을 꺼낼 수 있다.
    """

    WINDOW_SAMPLES = {
        8000: 256,
        16000: 512,
    }

    def __init__(
        self,
        sample_rate: int = 16000,
        min_speech_ms: int = 250,
        min_silence_ms: int = 400,
        speech_threshold: float = 0.5,
        max_segment_ms: int = 5000,
        partial_interval_ms: int = 1000,
    ):
        if sample_rate not in self.WINDOW_SAMPLES:
            raise ValueError(
                f"Unsupported sample rate for Silero VAD: {sample_rate}"
            )

        self.sample_rate = sample_rate
        self.window = self.WINDOW_SAMPLES[sample_rate]

        self.min_speech_samples = int(sample_rate * min_speech_ms / 1000)
        self.min_silence_samples = int(sample_rate * min_silence_ms / 1000)
        self.max_segment_samples = int(sample_rate * max_segment_ms / 1000)
        self.partial_interval_samples = int(
            sample_rate * partial_interval_ms / 1000
        )
        self.speech_threshold = speech_threshold

        print("[VAD] Loading Silero VAD model...")
        self.model = load_silero_vad()
        print("[VAD] Silero VAD loaded.")

        # window 단위로 처리하고 남은 샘플
        self.pending = np.zeros(0, dtype=np.float32)

        # 현재 발화 버퍼
        self.buffer: list[np.ndarray] = []
        self.buffer_samples = 0
        self.is_speaking = False
        self.speech_samples = 0
        self.silence_samples = 0

        # 중간 결과를 마지막으로 꺼낸 시점 (buffer_samples 기준)
        self.last_partial_samples = 0

        # 오디오 기준 타임스탬프 계산용
        self.total_samples = 0
        self.speech_start_sample: int | None = None
        self.speech_start_clock: float | None = None

    def process(
        self,
        audio: np.ndarray,
    ) -> list[dict]:
        """
        오디오 chunk를 받아 확정된 segment 목록을 반환한다.

        반환값(각 항목):
            {
                "audio", "start_time", "end_time",
                "speech_duration", "vad_latency",
            }
        """

        if audio is None or len(audio) == 0:
            return []

        audio = np.asarray(audio, dtype=np.float32).flatten()
        samples = np.concatenate([self.pending, audio])

        segments: list[dict] = []
        offset = 0

        while offset + self.window <= len(samples):
            window = samples[offset:offset + self.window]
            offset += self.window

            segment = self._process_window(window)

            if segment is not None:
                segments.append(segment)

        self.pending = samples[offset:]

        return segments

    def take_partial(self) -> dict | None:
        """
        발화 중인 구간을 중간 결과용으로 복사해서 반환한다.

        partial_interval_samples만큼 새로 쌓일 때마다 한 번만 반환하며,
        확정 상태(버퍼, 발화 상태)는 바꾸지 않는다.
        """

        if not self.is_speaking or self.partial_interval_samples <= 0:
            return None

        if (
            self.buffer_samples - self.last_partial_samples
            < self.partial_interval_samples
        ):
            return None

        if self.speech_samples < self.min_speech_samples:
            return None

        self.last_partial_samples = self.buffer_samples

        return {
            "audio": np.concatenate(self.buffer),
            "start_time": self.speech_start_sample / self.sample_rate,
            "end_time": self.total_samples / self.sample_rate,
            "speech_duration": (
                self.total_samples - self.speech_start_sample
            ) / self.sample_rate,
            "vad_latency": 0.0,
        }

    def _process_window(
        self,
        window: np.ndarray,
    ) -> dict | None:

        window_start_sample = self.total_samples
        self.total_samples += len(window)

        with torch.no_grad():
            probability = self.model(
                torch.from_numpy(window),
                self.sample_rate,
            ).item()

        # =========================
        # Speech
        # =========================

        if probability >= self.speech_threshold:

            if not self.is_speaking:
                print(f"[VAD] Speech started (prob={probability:.2f})")

                self.is_speaking = True
                self.speech_start_sample = window_start_sample
                self.speech_start_clock = time.perf_counter()

            self.silence_samples = 0
            self.speech_samples += len(window)
            self.buffer.append(window)
            self.buffer_samples += len(window)

            # 말이 계속 이어져도 최대 길이에서 끊어 STT 지연을 제한한다.
            if self.buffer_samples >= self.max_segment_samples:
                return self._cut_segment()

            return None

        # =========================
        # Silence
        # =========================

        if not self.is_speaking:
            return None

        # 발화 중 무음도 여유를 위해 버퍼에 포함한다.
        self.buffer.append(window)
        self.buffer_samples += len(window)
        self.silence_samples += len(window)

        if self.silence_samples < self.min_silence_samples:
            return None

        return self._finish_segment()

    def _build_segment(self) -> dict | None:
        """
        현재 버퍼를 segment dict로 만든다. 발화가 너무 짧으면 None.
        """

        speech_samples = self.speech_samples
        silence_samples = self.silence_samples
        start_sample = self.speech_start_sample
        start_clock = self.speech_start_clock

        if speech_samples < self.min_speech_samples:
            print("[VAD] Speech too short")
            return None

        segment = np.concatenate(self.buffer)

        start_time = start_sample / self.sample_rate
        end_time = (self.total_samples - silence_samples) / self.sample_rate
        duration = end_time - start_time

        print(f"[VAD] Speech ended ({duration:.2f}s)")

        return {
            "audio": segment,
            "start_time": start_time,
            "end_time": end_time,
            "speech_duration": duration,
            # 발화 시작부터 segment 확정까지 걸린 시간
            "vad_latency": time.perf_counter() - start_clock,
        }

    def _finish_segment(self) -> dict | None:

        segment = self._build_segment()

        self._reset()

        return segment

    def _cut_segment(self) -> dict | None:
        """
        최대 길이에 도달한 구간을 확정하고, 발화는 이어서 계속 모은다.
        """

        segment = self._build_segment()

        self.buffer.clear()
        self.buffer_samples = 0
        self.last_partial_samples = 0
        self.speech_samples = 0
        self.silence_samples = 0
        self.speech_start_sample = self.total_samples
        self.speech_start_clock = time.perf_counter()

        print("[VAD] Max segment length reached - cutting")

        return segment

    def _reset(self):

        self.buffer.clear()
        self.buffer_samples = 0
        self.last_partial_samples = 0
        self.is_speaking = False
        self.speech_samples = 0
        self.silence_samples = 0
        self.speech_start_sample = None
        self.speech_start_clock = None

        # Silero는 RNN 상태를 가지므로 발화 단위로 초기화한다.
        self.model.reset_states()
