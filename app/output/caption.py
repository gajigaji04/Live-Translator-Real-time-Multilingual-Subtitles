from dataclasses import dataclass, field
from time import time
from typing import Dict


@dataclass
class Caption:
    """
    실시간 자막 하나를 표현하는 데이터 모델.

    STT 결과와 번역 결과를 하나의 객체로 묶어서
    TXT, WebSocket, OBS, SRT/VTT 등의 출력에서
    공통으로 사용할 수 있도록 한다.
    """

    source_language: str
    source_text: str
    translations: Dict[str, str] = field(
        default_factory=dict
    )

    # 오디오 기준 자막 시간
    start_time: float = 0.0
    end_time: float = 0.0

    # Caption 생성 시각
    timestamp: float = field(
        default_factory=time
    )

    type: str = "caption"
    status: str = "final"

    def to_dict(self) -> dict:
        """
        WebSocket이나 JSON 출력에 사용할 수 있는
        일반 Python dictionary로 변환한다.
        """

        return {
            "type": self.type,
            "status": self.status,
            "timestamp": self.timestamp,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "source_language": self.source_language,
            "source_text": self.source_text,
            "translations": self.translations,
        }