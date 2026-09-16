import time

import numpy as np


class SpeechSegmenter:

    def __init__(
        self,
        sample_rate: int = 16000,
        threshold: float = 0.01,
        min_speech_ms: int = 250,
        min_silence_ms: int = 400,
    ):
        self.sample_rate = sample_rate
        self.threshold = threshold

        self.min_speech_samples = int(
            sample_rate * min_speech_ms / 1000
        )

        self.min_silence_samples = int(
            sample_rate * min_silence_ms / 1000
        )

        self.buffer: list[np.ndarray] = []

        self.is_speaking = False
        self.silence_samples = 0

        # 지금까지 처리한 전체 오디오 샘플 수
        self.total_samples = 0

        # 현재 발화의 시작 샘플 위치
        self.speech_start_sample: int | None = None

        # 실제 음성이 시작된 monotonic clock
        self.speech_start_clock: float | None = None

    def process(
        self,
        audio: np.ndarray,
    ) -> dict | None:

        # 현재 chunk가 시작되는 위치
        chunk_start_sample = self.total_samples

        # RMS 기반 음성 감지
        rms = np.sqrt(
            np.mean(
                np.square(audio)
            )
        )

        is_voice = rms >= self.threshold

        # 전체 오디오 위치 갱신
        self.total_samples += len(audio)

        # =========================
        # 음성
        # =========================

        if is_voice:

            if not self.is_speaking:

                print(
                    "[VAD] Speech started"
                )

                self.speech_start_sample = (
                    chunk_start_sample
                )

                self.speech_start_clock = (
                    time.perf_counter()
                )

            self.is_speaking = True
            self.silence_samples = 0

            self.buffer.append(audio)

            return None

        # =========================
        # 무음
        # =========================

        if not self.is_speaking:
            return None

        self.buffer.append(audio)

        self.silence_samples += len(audio)

        if (
            self.silence_samples
            >= self.min_silence_samples
        ):

            segment = np.concatenate(
                self.buffer
            )

            self.buffer.clear()

            # 종료 전에 trailing silence 길이를 저장
            silence_duration_samples = (
                self.silence_samples
            )

            speech_start_clock = (
                self.speech_start_clock
            )

            self.is_speaking = False
            self.silence_samples = 0

            if len(segment) < self.min_speech_samples:

                print(
                    "[VAD] Speech too short"
                )

                self.speech_start_sample = None
                self.speech_start_clock = None

                return None

            if self.speech_start_sample is None:
                return None

            # =========================
            # Audio Timestamp
            # =========================

            start_time = (
                self.speech_start_sample
                / self.sample_rate
            )

            end_sample = (
                self.total_samples
                - silence_duration_samples
            )

            end_time = (
                end_sample
                / self.sample_rate
            )

            duration = (
                end_time
                - start_time
            )

            print(
                f"[VAD] Speech ended "
                f"({duration:.2f}s)"
            )

            # =========================
            # VAD Latency
            # =========================

            vad_latency = 0.0

            if speech_start_clock is not None:

                vad_latency = (
                    time.perf_counter()
                    - speech_start_clock
                )

            result = {
                "audio": segment,
                "start_time": start_time,
                "end_time": end_time,
                "speech_duration": duration,
                "vad_latency": vad_latency,
            }

            self.speech_start_sample = None
            self.speech_start_clock = None

            return result

        return None
