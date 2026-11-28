# 작업 기록

최신 기록을 위에 추가한다.

## 2026-11-28 (후반: 테스트/방향 결정)
- 마이크 없이 wav로 end-to-end 테스트 (실제 Silero VAD + faster-whisper base, 테스트 스크립트는 scratchpad, 프로젝트 미포함)
  - 한국어 3문장, 일본어 2문장, 영어 2문장: 발화 분할/중간·확정 결과 정상
  - 일본어 `今日` → `表` 오인식 (base)
  - 확정 STT 지연 약 1.5~4초 (CPU), 말한 길이보다 느려서 중간 결과가 밀림
- 번역 확인: DeepL EN/JA/ZH 정상 (짧은 문장 3건 호출)
- tiny vs base 비교: tiny가 약 1.5배 빠름. 합성 음성에서는 정확도 비슷했으나 실제 마이크 결과는 부족 (사용자 실측: "조정입니다.", "역시, 사업,..." 등 오인식)
- 파이프라인 알려진 문제: Windows 파이프/리다이렉트(cp949) 출력에서 일본어 print 실패 시 main의 process_results 예외로 자막이 조용히 버려짐 → `PYTHONUTF8=1`로 회피 가능, 코드 수정은 미정
- 방송용 방향 결정: 클라우드 음성 인식(방식 B) 선택, Azure Speech 추천 (무료 5시간/월, 한·일·영 지원). 유료 요금은 미확인
- 견적(방식 B 기준): 약 3~4주 (1인, 하루 3~4시간 기준)
- 다음 단계: 사용자 Azure Speech 리소스(Free F0) 생성 → 키/지역을 `.env`에 입력 → 음성 인식 Azure 교체 코드 작성 → 방송 전 1주일 실마이크 테스트

## 2026-11-28
- 지연 개선: 발화 최대 길이 `MAX_SEGMENT_MS`(기본 5000) 초과 시 무음을 기다리지 않고 segment 확정 (`SpeechSegmenter.process`는 이제 목록 반환)
- 중간 결과: `PARTIAL_INTERVAL_MS`(기본 1000)마다 발화 중인 구간을 STT해 `status="partial"`로 WebSocket에만 전송 (번역 API 미호출, txt 미기록, 확정 segment가 밀리면 생략)
- 실측값(`vad_latency`/`stt_latency`)은 아직 미측정. 구현 후 콘솔 `[Latency]` 로그로 확인 필요
- README.md 전면 갱신: 실제 코드 기준으로 수정 (Silero VAD, 기본 모델 `base`, 텍스트 출력은 `CAPTION_LANGUAGE` 한 언어, 중간 결과/강제 확정 반영, 설정 표·OBS 연동·WS_URL 고정 주의·로드맵 체크 상태 정리)
- Silero VAD 512샘플 window 처리 + 발화마다 `reset_states()` (기존: 1600샘플 입력으로 예외)
- STT 워커를 VAD 루프 / STT 루프로 분리 (segment_queue), 루프별 예외 처리
- `start_time`/`end_time`/`vad_latency` 복원, 설정을 `.env`로 복원 (`TARGET_LANGUAGES` 기본 KO,EN,JA,ZH)
- Whisper 환각 필터 (`no_speech_prob`/`avg_logprob`), 미지원 언어 감지 시 source 생략
- 자막 파일 원자적 쓰기, `CAPTION_LANGUAGE`/`OVERLAY_*` 설정 반영
- requirements에 torch, silero-vad 추가, `.env.example` 갱신
- `CLAUDE.md`에 현재 구조(파이프라인, VAD 제약, 검사 명령) 반영
- `CLAUDE.md`, `docs/WORKLOG.md` 생성
- `.github/` 추가: 이슈 템플릿(버그/기능, 마크다운 본문형), PR 템플릿, CI(문법 검사), dependabot
