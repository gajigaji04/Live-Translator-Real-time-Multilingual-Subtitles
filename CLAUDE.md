# CLAUDE.md

## 규칙 (반드시 지킬 것)
- Git은 **조회 명령어만** 사용한다: `status`, `log`, `diff`, `show`, `branch`, `blame` 등.
- `add`, `commit`, `push`, `pull`, `merge`, `rebase`, `reset`, `checkout`, `switch`, `stash` 등 상태를 바꾸는 명령은 **사용 금지**. 커밋과 푸시는 사용자가 직접 한다.
- 작업 기록은 `docs/WORKLOG.md`에 남긴다. 이 파일(CLAUDE.md)에는 기록을 쓰지 않는다.

## 프로젝트
마이크 음성 → VAD → faster-whisper STT → DeepL/OpenAI 번역(KO/EN/JA/ZH) → WebSocket 오버레이 + `stream_caption.txt` (OBS용 실시간 다국어 자막).

- 실행: `python -m app.main`
- 오버레이: `http://localhost:3000/overlay` (WebSocket `ws://localhost:8765`)
- 설정: 모든 값은 `.env`에서 읽는다 (`app/config.py`, 키 목록은 `.env.example`)
- 검사: `python -m compileall -q app` (CI와 동일, 테스트는 아직 없음)

## 구조
- 흐름: `audio_queue → VAD 루프 → segment_queue → STT 루프 → result_queue → 번역/출력`
- `app/audio/` 마이크 입력, Silero VAD(`SpeechSegmenter`, 16kHz는 512샘플 window 고정)
- `app/stt/` Whisper 래퍼(환각 필터), STT 워커(VAD/STT 루프 분리)
- `app/translation/` 번역기(aiohttp 세션 하나 재사용)
- `app/output/` Caption 모델, 줄바꿈 포매터, 텍스트 파일 출력
- `app/server/` WebSocket 브로드캐스트, 오버레이 HTTP 서버
- `web/index.html` OBS 브라우저 소스용 오버레이
- 로드맵: `todo.txt`
