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

        # -------------------------
        # 음성
        # -------------------------

        if is_voice:

            if not self.is_speaking:

                print("[VAD] Speech started")

                # 이번 chunk가 발화의 시작점
                self.speech_start_sample = (
                    chunk_start_sample
                )

            self.is_speaking = True
            self.silence_samples = 0

            self.buffer.append(audio)

            return None

        # -------------------------
        # 무음
        # -------------------------

        if not self.is_speaking:

            return None

        # 음성 중이었다면
        # 무음도 일단 버퍼에 포함
        self.buffer.append(audio)

        self.silence_samples += len(audio)

        # 충분히 오래 침묵했으면
        # 하나의 발화가 끝났다고 판단
        if (
            self.silence_samples
            >= self.min_silence_samples
        ):

            segment = np.concatenate(
                self.buffer
            )

            self.buffer.clear()

            self.is_speaking = False
            self.silence_samples = 0

            # 너무 짧은 소리는 무시
            if len(segment) < self.min_speech_samples:

                print(
                    "[VAD] Speech too short"
                )

                self.speech_start_sample = None

                return None

            # -------------------------
            # 발화 시간 계산
            # -------------------------

            if self.speech_start_sample is None:

                return None

            start_time = (
                self.speech_start_sample
                / self.sample_rate
            )

            # 현재까지 받은 오디오에서
            # 마지막 무음 구간을 제외한 위치를
            # 실제 발화 종료 시점으로 사용한다.
            end_sample = (
                self.total_samples
                - self.silence_samples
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

            result = {
                "audio": segment,
                "start_time": start_time,
                "end_time": end_time,
            }

            self.speech_start_sample = None

            return result

        return None