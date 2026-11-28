# Live Translator

마이크 음성을 실시간으로 인식(faster-whisper)하고, 여러 언어로 번역(DeepL / OpenAI)해서
WebSocket 오버레이와 OBS용 텍스트 파일로 출력하는 **실시간 다국어 자막 프로그램**입니다.

---

## ✨ 주요 기능

- 🎙️ 마이크 실시간 입력 (100ms 단위 chunk)
- 🔊 Silero VAD 기반 발화 구간 검출
- 📝 faster-whisper 음성 인식, 입력 언어 자동 감지
- 🌍 한 번에 여러 언어로 병렬 번역 (DeepL / OpenAI 선택)
- ⚡ 발화 중 중간 결과(partial) 표시, 최대 발화 길이 강제 확정으로 지연 감소
- 🧹 Whisper 환각(hallucination) 필터
- 📡 WebSocket 브로드캐스트 + 브라우저 오버레이 페이지
- 📄 `stream_caption.txt` 원자적 쓰기 (OBS "Read from file" 용)
- 🔐 모든 설정은 `.env`에서 읽기

---

## 🌍 지원 언어

| 언어   | 코드 | 입력 | 번역 대상 |
| ------ | ---- | ---: | --------: |
| 한국어 | `KO` |   ✅ |        ✅ |
| 영어   | `EN` |   ✅ |        ✅ |
| 일본어 | `JA` |   ✅ |        ✅ |
| 중국어 | `ZH` |   ✅ |        ✅ |

> 중국어는 `ZH`를 사용합니다. `CN`은 국가 코드라서 쓰지 않습니다.

- **입력 언어**는 Whisper가 자동으로 감지합니다 (`WHISPER_LANGUAGE=auto`).
- **번역 대상**은 `TARGET_LANGUAGES`로 정합니다. 입력 언어와 같은 언어는 번역 API를 부르지 않고 원문을 그대로 씁니다.
- 지원 언어 목록(`KO, EN, JA, ZH`)은 `app/config.py`의 `SUPPORTED_LANGUAGES`에 고정되어 있습니다.

---

## 🏗️ 처리 흐름

```text
Microphone (100ms chunk)
   │
   ▼
audio_queue
   │
   ▼
VAD loop  (Silero VAD, 512 샘플 window)
   │
   ├── 확정 segment ──────────► segment_queue ──► STT loop     (Whisper, 확정 자막)
   │                                                 │
   └── 발화 중 1초마다 ──────► partial_queue ──► Partial loop (Whisper, 중간 결과)
                                 (최신 1개만 유지, 확정 작업이 밀려 있으면 건너뜀)
                                                     │
                                                     ▼
                                               result_queue
                                                     │
                                                     ▼
                                           Result processor (main.py)
                                                     │
                       ┌─────────────────────────────┴──────────────────────────────┐
                       │ status = partial                                           │ status = final
                       ▼                                                            ▼
            WebSocket 전송만 (번역·txt 기록 없음)                 번역 (DeepL/OpenAI, 병렬)
                                                                                    │
                                                                ┌───────────────────┴──────────┐
                                                                ▼                              ▼
                                                     WebSocket 전송                 stream_caption.txt
```

### 발화 확정 조건

한 발화는 아래 두 경우 중 하나에 확정되어 STT로 넘어갑니다.

1. 무음이 `MIN_SILENCE_MS`(기본 400ms) 이상 이어질 때
2. 발화가 `MAX_SEGMENT_MS`(기본 5000ms)에 도달했을 때 (무음을 기다리지 않고 강제 확정, 발화는 이어서 인식)

발화가 `MIN_SPEECH_MS`(기본 250ms)보다 짧으면 버립니다.

---

## 📁 프로젝트 구조

```text
live-translator/
├─ app/
│  ├─ main.py                  # 실행 흐름, 번역/출력 처리
│  ├─ config.py                # .env 설정 로드
│  ├─ audio/
│  │  ├─ microphone.py         # sounddevice 마이크 입력 → 100ms chunk
│  │  └─ vad.py                # Silero VAD 기반 SpeechSegmenter
│  ├─ stt/
│  │  ├─ whisper.py            # faster-whisper 래퍼, 환각 필터
│  │  └─ worker.py             # VAD / STT / 중간 결과 루프
│  ├─ translation/
│  │  └─ translator.py         # DeepL / OpenAI 번역 (aiohttp 세션 재사용)
│  ├─ output/
│  │  ├─ caption.py            # Caption 데이터 모델
│  │  ├─ formatter.py          # 방송용 2줄 줄바꿈
│  │  └─ text_file.py          # stream_caption.txt 원자적 쓰기
│  └─ server/
│     ├─ websocket.py          # WebSocket 브로드캐스트
│     └─ http.py               # 오버레이 HTTP 서버
├─ web/
│  └─ index.html               # OBS 브라우저 소스용 오버레이
├─ docs/
│  └─ WORKLOG.md               # 작업 기록
├─ .github/                    # CI(문법 검사), 이슈/PR 템플릿, dependabot
├─ .env.example
├─ requirements.txt
├─ todo.txt                    # 로드맵
└─ README.md
```

---

## ▶️ 설치

Python 3.14 기준으로 작성되었고 CI도 3.14에서 돌아갑니다.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> `torch`(Silero VAD 의존)는 설치 용량이 큽니다.

설정 파일을 만듭니다.

```powershell
copy .env.example .env
```

그리고 `.env`에서 사용할 번역 API Key를 입력합니다.

---

## ▶️ 실행

```powershell
python -m app.main
```

실행하면 다음과 비슷한 로그가 나옵니다.

```text
Target languages: KO, EN, JA, ZH
Loading Whisper model: base
WebSocket server: ws://localhost:8765
[VAD] Silero VAD loaded.
🎙️ Microphone started
[VAD] Speech started (prob=0.93)
[VAD] Speech ended (2.10s)
[STT Worker] Transcribing...
[ko] 안녕하세요
[EN] Hello
[JA] こんにちは
[ZH] 大家好
[Latency]
  Speech Duration: 2.100s
  VAD:             0.012s
  STT:             0.450s
  Translation:     0.320s
  Output:          0.001s
  Processing:      0.780s
```

오버레이는 브라우저에서 `http://localhost:3000/overlay`로 열 수 있습니다.

---

## 🎥 OBS 연동

### 방법 1: 브라우저 소스 (권장)

1. 소스 추가 → **브라우저**
2. URL: `http://localhost:3000/overlay`
3. 너비/높이는 방송 해상도에 맞게 설정 (예: 1920 × 1080)

오버레이 페이지는 배경이 투명하고, 확정 자막이 오면 번역 줄을 갱신합니다.

### 방법 2: 텍스트 파일

1. 소스 추가 → **텍스트** → "파일에서 읽기"(Read from file) 옵션 사용
2. 파일 경로: 프로그램 폴더의 `stream_caption.txt`

> 텍스트 파일에는 확정 자막만 `CAPTION_LANGUAGE` 한 언어로 기록됩니다.
> OBS 버전에 따라 메뉴 이름이 다를 수 있습니다.

---

## ⚙️ 설정 (`.env`)

모든 값은 `.env`에서 읽습니다. 아래 기본값은 `.env.example`과 `app/config.py`의 기본값입니다.

| 키 | 기본값 | 설명 |
| --- | --- | --- |
| `SAMPLE_RATE` | `16000` | 샘플레이트. Silero VAD는 `16000` 또는 `8000`만 지원 |
| `CHANNELS` | `1` | 입력 채널 수 |
| `CHUNK_MS` | `100` | 마이크 chunk 길이(ms) |
| `VAD_THRESHOLD` | `0.5` | Silero 음성 판정 임계값 |
| `MIN_SPEECH_MS` | `250` | 이보다 짧은 발화는 버림 |
| `MIN_SILENCE_MS` | `400` | 이 시간 이상 무음이면 발화 확정 |
| `MAX_SEGMENT_MS` | `5000` | 발화가 이 길이를 넘으면 강제 확정 |
| `PARTIAL_INTERVAL_MS` | `1000` | 발화 중 중간 결과 주기(ms). `0`이면 끔 |
| `WHISPER_MODEL` | `base` | `tiny`, `base`, `small`, `medium`, `large-v3` 등 |
| `WHISPER_DEVICE` | `cpu` | `cpu` 또는 `cuda` |
| `WHISPER_COMPUTE_TYPE` | `int8` | CPU는 `int8`, GPU는 `float16` 권장 |
| `WHISPER_LANGUAGE` | `auto` | `auto`면 자동 감지 |
| `NO_SPEECH_THRESHOLD` | `0.6` | 환각 필터: 무음 확률 기준 |
| `LOGPROB_THRESHOLD` | `-1.0` | 환각 필터: 평균 로그확률 기준 |
| `TRANSLATION_PROVIDER` | `deepl` | `deepl` 또는 `openai` |
| `DEEPL_API_KEY` | (없음) | DeepL 사용 시 필수 |
| `OPENAI_API_KEY` | (없음) | OpenAI 사용 시 필수 |
| `OPENAI_MODEL` | `gpt-4o-mini` | 번역에 쓸 OpenAI 모델 |
| `TARGET_LANGUAGES` | `KO,EN,JA,ZH` | 번역 대상 언어 (쉼표 구분) |
| `CAPTION_LANGUAGE` | `JA` | 텍스트 파일에 쓸 언어 |
| `WS_HOST` / `WS_PORT` | `localhost` / `8765` | WebSocket 서버 주소 |
| `OVERLAY_HOST` / `OVERLAY_PORT` | `localhost` / `3000` | 오버레이 HTTP 서버 주소 |
| `CAPTION_FILE` | `stream_caption.txt` | 자막 텍스트 파일 경로 |

### 번역 언어 설정 예

```env
TARGET_LANGUAGES=JA,EN,ZH        # 일본어 + 영어 + 중국어
TARGET_LANGUAGES=EN              # 영어만
TARGET_LANGUAGES=KO,JA,EN,ZH     # 모든 지원 언어
```

### API Key 설정

```env
# DeepL
TRANSLATION_PROVIDER=deepl
DEEPL_API_KEY=YOUR_API_KEY

# 또는 OpenAI
TRANSLATION_PROVIDER=openai
OPENAI_API_KEY=YOUR_API_KEY
OPENAI_MODEL=gpt-4o-mini
```

> API Key는 Git에 커밋하지 않습니다. `.gitignore`에 `.env`가 포함되어 있는지 확인하세요.

---

## 📡 출력 형식

### WebSocket (`ws://localhost:8765`)

확정 자막(`status: "final"`)은 번역 결과를 모두 포함합니다.

```json
{
  "type": "caption",
  "status": "final",
  "timestamp": 1764300000.0,
  "start_time": 3.2,
  "end_time": 5.3,
  "source_language": "ko",
  "source_text": "안녕하세요",
  "translations": {
    "KO": "안녕하세요",
    "EN": "Hello",
    "JA": "こんにちは",
    "ZH": "大家好"
  }
}
```

중간 결과(`status: "partial"`)는 원문만 담고 `translations`가 비어 있습니다. 번역 API를 부르지 않습니다.

> `source_language`는 Whisper가 준 소문자 코드(`ko`)이고, `translations`의 키는 대문자(`KO`)입니다.

### 텍스트 파일 (`stream_caption.txt`)

- `CAPTION_LANGUAGE` 언어의 번역문을 씁니다. 해당 번역이 없으면 원문을 씁니다.
- 최대 2줄로 나눕니다. 줄 길이 기준은 KO/JA/ZH 20자, EN 30자입니다.
- 임시 파일에 쓴 뒤 교체하므로 OBS가 쓰다 만 파일을 읽지 않습니다.
- 확정 자막만 기록합니다.

---

## 🌐 번역 동작

- 대상 언어마다 요청을 `asyncio.gather()`로 **동시에** 보냅니다.
- 입력 언어가 `TARGET_LANGUAGES`에 있으면 그 언어는 API 없이 원문을 씁니다.
- 입력 언어가 지원 목록(`KO, EN, JA, ZH`) 밖이면 source 언어를 보내지 않고 API의 자동 감지에 맡깁니다.
- HTTP 세션은 프로그램 실행 중 하나를 재사용하고, 요청 타임아웃은 10초입니다.
- 특정 언어 번역이 실패하면 그 언어만 빈 값으로 두고, 나머지 언어는 계속 출력합니다.

---

## ⏱️ 지연 줄이기

콘솔의 `[Latency]` 로그에서 `VAD`, `STT`, `Translation`, `Processing` 값을 보고 조정합니다.

| 조정 | 효과 | 주의 |
| --- | --- | --- |
| `MAX_SEGMENT_MS` 낮추기 (예: 3000) | 긴 발화도 빨리 확정 | 문장이 더 자주 잘림 |
| `MIN_SILENCE_MS` 낮추기 (예: 250) | 말 끝나고 확정까지 대기 감소 | 짧은 pause에서 끊김 |
| `PARTIAL_INTERVAL_MS` 늘리기 또는 `0` | CPU 부담 감소 | 중간 결과 갱신이 느려짐 |
| `WHISPER_MODEL=tiny` 또는 `base` | STT 속도 향상 | 인식 정확도 감소 |
| NVIDIA GPU 사용: `WHISPER_DEVICE=cuda`, `WHISPER_COMPUTE_TYPE=float16` | STT 크게 빨라짐 | CUDA 라이브러리 설치 필요 (미검증) |

---

## ⚠️ 현재의 한계

- **오버레이 깜빡임:** 중간 결과가 오면 번역 줄이 잠깐 비워지고, 확정 자막이 오면 다시 채워집니다.
- **STT 오인식:** 인식 결과가 틀리면 번역도 그 오류를 따라갑니다.
- **중간 결과의 CPU 부담:** GPU가 없으면 중간 결과 때문에 확정 자막이 늦어질 수 있습니다. 이때는 `PARTIAL_INTERVAL_MS=0`으로 끕니다.
- **VAD 민감도:** 주변 소음이나 음악이 많으면 `VAD_THRESHOLD`를 올려야 할 수 있습니다.
- **테스트 없음:** CI는 문법 검사(`python -m compileall -q app`)만 수행합니다.

---

## 🚧 로드맵

`todo.txt`의 순서: ① 지연 최적화 → ② 언어 선택 오버레이 → ③ 자막 애니메이션/스타일 → ④ OBS 방송 테스트 → ⑤ README 갱신

### Phase 1 — Core
- [x] 마이크 입력, Audio Queue
- [x] Silero VAD
- [x] faster-whisper STT, 자동 언어 감지
- [x] DeepL / OpenAI 번역, 다국어 동시 번역
- [x] 비동기 STT Worker (VAD / STT 루프 분리)
- [x] WebSocket 서버, 오버레이 페이지
- [x] 텍스트 파일 출력

### Phase 2 — Real-time
- [x] 중간 결과(Partial STT / Partial Caption), 화면 전용 기본 구현
- [x] 최대 발화 길이 강제 확정
- [x] 번역 HTTP 세션 재사용
- [ ] 중간 결과 오버레이 깜빡임 제거
- [ ] Streaming translation (현재 중간 결과는 번역하지 않음)
- [ ] 번역 결과 캐싱
- [~] 지연 측정: 콘솔 로그만 있음, 집계/그래프 없음

### Phase 3 — OBS
- [ ] 언어 선택 오버레이
- [ ] 자막 애니메이션 / 스타일
- [ ] 다국어 레이아웃, 자막 위치 자동 조정

### Phase 4 — Production
- [ ] 오류 복구 강화 (API 재시도 등)
- [ ] 로깅 시스템
- [ ] 성능 모니터링
- [ ] GPU 최적화
- [ ] Docker 지원
- [ ] 설정 UI

---

## 🛠️ 문제 해결

**`DEEPL_API_KEY is not configured`**
`.env`에 키를 넣고 `TRANSLATION_PROVIDER=deepl`인지 확인합니다.

**WebSocket 포트가 이미 사용 중**
다른 프로그램이 `8765` 포트를 쓰고 있습니다. `.env`에서 `WS_PORT`를 바꾸고, **`web/index.html`의 `WS_URL`도 같은 포트로 함께 바꿔야 합니다.** 오버레이 주소는 HTML에 고정되어 있습니다.

**오버레이가 열리지 않음**
프로그램이 실행 중인지, `OVERLAY_PORT`(기본 3000)가 비어 있는지 확인합니다.

**자막이 전혀 안 나옴**
- 콘솔에 `[VAD] Speech started`가 찍히는지 확인합니다. 안 찍히면 마이크 입력 장치나 `VAD_THRESHOLD`를 확인합니다.
- Windows 기본 입력 장치가 실제 마이크인지 확인합니다.

**Whisper가 느림**
`WHISPER_MODEL=tiny` 또는 `base`를 쓰고, `PARTIAL_INTERVAL_MS`와 `MAX_SEGMENT_MS`를 조정합니다. 자세한 내용은 [지연 줄이기](#️-지연-줄이기)를 참고하세요.

**번역 결과가 이상함**
STT 결과부터 확인합니다. 콘솔의 `[ko] ...` 줄이 실제 발화와 다르면 인식 문제입니다. 인식은 맞는데 번역만 어색하면 `TRANSLATION_PROVIDER`를 바꿔 비교합니다.

---

## 🧑‍💻 개발

```powershell
python -m compileall -q app   # CI와 같은 문법 검사
```

- 작업 기록은 `docs/WORKLOG.md`에 최신 날짜를 위에 추가합니다.
- 프로젝트 구조와 규칙은 `CLAUDE.md`를 참고하세요.
