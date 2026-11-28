import os

from dotenv import load_dotenv


load_dotenv()


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, str(default)))


# =========================
# Audio
# =========================

# Silero VAD는 16000 / 8000 Hz만 지원한다.
SAMPLE_RATE = _int("SAMPLE_RATE", 16000)
CHANNELS = _int("CHANNELS", 1)
CHUNK_MS = _int("CHUNK_MS", 100)


# =========================
# VAD (Silero)
# =========================

VAD_THRESHOLD = _float("VAD_THRESHOLD", 0.5)
MIN_SPEECH_MS = _int("MIN_SPEECH_MS", 250)
MIN_SILENCE_MS = _int("MIN_SILENCE_MS", 400)

# 발화가 이 길이(ms)를 넘으면 무음을 기다리지 않고 구간을 확정한다.
MAX_SEGMENT_MS = _int("MAX_SEGMENT_MS", 5000)

# 발화 중 중간 결과(화면 전용 임시 자막) 주기(ms). 0이면 끈다.
PARTIAL_INTERVAL_MS = _int("PARTIAL_INTERVAL_MS", 1000)


# =========================
# Whisper
# =========================

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "auto")

# 환각 필터: 무음 확률이 높고 신뢰도가 낮은 segment는 버린다.
NO_SPEECH_THRESHOLD = _float("NO_SPEECH_THRESHOLD", 0.6)
LOGPROB_THRESHOLD = _float("LOGPROB_THRESHOLD", -1.0)


# =========================
# Translation
# =========================

TRANSLATION_PROVIDER = os.getenv("TRANSLATION_PROVIDER", "deepl")
DEEPL_API_KEY = os.getenv("DEEPL_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


# =========================
# Languages
# =========================

# 입력 언어로 인정하는 언어. 이외의 언어로 감지되면
# 번역 API에 source 언어를 넘기지 않고 자동 감지에 맡긴다.
SUPPORTED_LANGUAGES = {"KO", "EN", "JA", "ZH"}

TARGET_LANGUAGES = [
    language.strip().upper()
    for language in os.getenv(
        "TARGET_LANGUAGES",
        "KO,EN,JA,ZH",
    ).split(",")
    if language.strip()
]


# =========================
# WebSocket
# =========================

WS_HOST = os.getenv("WS_HOST", "localhost")
WS_PORT = _int("WS_PORT", 8765)


# =========================
# Overlay HTTP Server
# =========================

OVERLAY_HOST = os.getenv("OVERLAY_HOST", "localhost")
OVERLAY_PORT = _int("OVERLAY_PORT", 3000)


# =========================
# Caption Output
# =========================

CAPTION_FILE = os.getenv("CAPTION_FILE", "stream_caption.txt")
CAPTION_LANGUAGE = os.getenv("CAPTION_LANGUAGE", "JA").upper()
