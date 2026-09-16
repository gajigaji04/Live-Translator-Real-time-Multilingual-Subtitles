import asyncio
import time

from app.audio.microphone import MicrophoneStream
from app.config import (
    TARGET_LANGUAGES,
    WS_HOST,
    WS_PORT,
    CAPTION_FILE,
)
from app.output.caption import Caption
from app.output.text_file import TextFileOutput
from app.server.websocket import CaptionServer
from app.stt.worker import STTWorker
from app.translation.translator import Translator


# =========================
# Audio Producer
# =========================

async def feed_audio(
    microphone: MicrophoneStream,
    audio_queue: asyncio.Queue,
):
    """
    Microphone에서 들어오는 오디오를
    STT Worker용 Queue로 전달한다.

    Microphone과 STT 처리를 분리해서
    Whisper가 실행되는 동안에도
    마이크 입력을 계속 받을 수 있게 한다.
    """

    print("[Audio Producer] Started")

    async for chunk in microphone.read():

        try:
            audio_queue.put_nowait(
                chunk
            )

        except asyncio.QueueFull:

            print(
                "[Audio Producer] "
                "STT queue full - "
                "dropping chunk"
            )


# =========================
# Translation / Output
# =========================

async def process_results(
    result_queue: asyncio.Queue,
    translator: Translator,
    server: CaptionServer,
    output: TextFileOutput,
):
    """
    STT 결과를 받아서

    STT
      ↓
    Translation
      ↓
    Caption 생성
      ↓
    WebSocket
      ↓
    TXT

    순서로 처리한다.

    각 단계의 처리 시간을 측정해서
    실시간 번역 시스템의 latency를 확인할 수 있다.
    """

    print("[Result Processor] Started")

    while True:

        result = await result_queue.get()

        try:

            text = result.get(
                "text",
                "",
            )

            source_language = result.get(
                "language",
                "",
            )

            if not text:
                continue

            print(
                f"[{source_language}] "
                f"{text}"
            )

            # =========================
            # STT Latency
            # =========================

            stt_latency = result.get(
                "stt_latency",
                0.0,
            )

            translations = {}

            # =========================
            # Translation
            # =========================

            translation_tasks = []
            target_languages = []

            for target_language in TARGET_LANGUAGES:

                # 같은 언어면 번역하지 않는다.
                if (
                    target_language.lower()
                    == source_language.lower()
                ):
                    translations[
                        target_language
                    ] = text

                    continue

                target_languages.append(
                    target_language
                )

                translation_tasks.append(
                    translator.translate(
                        text,
                        source_language,
                        target_language,
                    )
                )

            # 번역 시작 시간
            translation_start = (
                time.perf_counter()
            )

            # 여러 언어를 동시에 번역한다.
            if translation_tasks:

                translated_results = (
                    await asyncio.gather(
                        *translation_tasks,
                        return_exceptions=True,
                    )
                )

                for (
                    target_language,
                    translated,
                ) in zip(
                    target_languages,
                    translated_results,
                ):

                    if isinstance(
                        translated,
                        Exception,
                    ):

                        print(
                            f"[Translation Error] "
                            f"{target_language}: "
                            f"{translated}"
                        )

                        # 특정 언어의 번역이 실패해도
                        # 다른 언어의 결과는 유지한다.
                        translations[
                            target_language
                        ] = ""

                        continue

                    translations[
                        target_language
                    ] = translated

                    print(
                        f"[{target_language}] "
                        f"{translated}"
                    )

            translation_latency = (
                time.perf_counter()
                - translation_start
            )

            # =========================
            # Caption 생성
            # =========================

            caption = Caption(
                source_language=source_language,
                source_text=text,
                translations=translations,
                start_time=result.get(
                    "start_time",
                    0.0,
                ),
                end_time=result.get(
                    "end_time",
                    0.0,
                ),
            )

            # =========================
            # WebSocket
            # =========================

            await server.broadcast(
                caption.to_dict()
            )

            # =========================
            # TXT Output
            # =========================

            await output.write(
                caption
            )

            # =========================
            # Total Latency
            # =========================

            pipeline_start = result.get(
                "pipeline_start"
            )

            if pipeline_start is not None:

                total_latency = (
                    time.perf_counter()
                    - pipeline_start
                )

            else:

                total_latency = (
                    stt_latency
                    + translation_latency
                )

            # =========================
            # Latency Log
            # =========================

            print(
                "[Latency]"
            )

            print(
                f"  STT: "
                f"{stt_latency:.3f}s"
            )

            print(
                f"  Translation: "
                f"{translation_latency:.3f}s"
            )

            print(
                f"  Total: "
                f"{total_latency:.3f}s"
            )

        except Exception as error:

            print(
                "[Result Processor Error]",
                error,
            )

        finally:

            result_queue.task_done()


# =========================
# Main
# =========================

async def main():

    print("=" * 50)
    print("Realtime Speech Translator")
    print("=" * 50)

    print(
        "Target languages:",
        ", ".join(TARGET_LANGUAGES),
    )

    # =========================
    # Components
    # =========================

    microphone = MicrophoneStream()

    # Microphone과 STT Worker 사이의 Queue
    audio_queue = asyncio.Queue(
        maxsize=100
    )

    # STT 결과 Queue
    result_queue = asyncio.Queue(
        maxsize=20
    )

    stt_worker = STTWorker(
        audio_queue=audio_queue,
        result_queue=result_queue,
    )

    translator = Translator()

    server = CaptionServer(
        WS_HOST,
        WS_PORT,
    )

    output = TextFileOutput(
        CAPTION_FILE
    )

    # =========================
    # WebSocket
    # =========================

    await server.start()

    # =========================
    # Tasks
    # =========================

    audio_task = asyncio.create_task(
        feed_audio(
            microphone,
            audio_queue,
        )
    )

    stt_task = asyncio.create_task(
        stt_worker.run()
    )

    result_task = asyncio.create_task(
        process_results(
            result_queue,
            translator,
            server,
            output,
        )
    )

    print("Listening...")

    try:

        await asyncio.gather(
            audio_task,
            stt_task,
            result_task,
        )

    except KeyboardInterrupt:

        print(
            "\nStopping..."
        )

    finally:

        for task in (
            audio_task,
            stt_task,
            result_task,
        ):

            task.cancel()

        await asyncio.gather(
            audio_task,
            stt_task,
            result_task,
            return_exceptions=True,
        )


# =========================
# Entry Point
# =========================

if __name__ == "__main__":

    try:

        asyncio.run(
            main()
        )

    except KeyboardInterrupt:

        print(
            "\n👋 Translator stopped."
        )
