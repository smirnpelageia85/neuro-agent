from datetime import timedelta
from app.config import settings


class TranscriptionService:
    def __init__(self, test_mode: bool = None):
        self.test_mode = test_mode if test_mode is not None else settings.test_mode
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel("large-v2", device="cpu", compute_type="int8")
        return self._model

    @staticmethod
    def _fmt(seconds: float) -> str:
        td = timedelta(seconds=int(seconds))
        h, rem = divmod(td.seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def transcribe_file(self, audio_path: str, channel_map: dict = None) -> list[dict]:
        if self.test_mode:
            return self._mock_segments()
        model = self._get_model()
        segments, _ = model.transcribe(
            audio_path,
            language="ru",
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        result = []
        for seg in segments:
            speaker, position = "Участник", ""
            if channel_map:
                ch = getattr(seg, "channel", 0) or 0
                info = channel_map.get(ch, {})
                speaker = info.get("name", "Участник")
                position = info.get("position", "")
            result.append({
                "timestamp_start": seg.start,
                "timestamp_str": self._fmt(seg.start),
                "text": seg.text.strip(),
                "speaker_name": speaker,
                "speaker_position": position,
                "confidence": max(0.0, 1.0 - seg.no_speech_prob),
            })
        return result

    def _mock_segments(self) -> list[dict]:
        return [
            {
                "timestamp_start": 0, "timestamp_str": "00:00:00",
                "speaker_name": "Губернатор",
                "speaker_position": "Губернатор Камчатского края",
                "text": "Добрый день, коллеги. Прошу доложить о ситуации с реализацией программы капитального ремонта.",
                "confidence": 0.98,
            },
            {
                "timestamp_start": 15, "timestamp_str": "00:00:15",
                "speaker_name": "Иванов И.И.",
                "speaker_position": "Министр ЖКХ",
                "text": "По состоянию на сегодня выполнено 67% от плана. Основная проблема — задержка поставок материалов.",
                "confidence": 0.95,
            },
            {
                "timestamp_start": 38, "timestamp_str": "00:00:38",
                "speaker_name": "Губернатор",
                "speaker_position": "Губернатор Камчатского края",
                "text": "Прошу Иванова Ивана Ивановича до 20 июня представить план по устранению отставания с указанием конкретных мер.",
                "confidence": 0.97,
            },
            {
                "timestamp_start": 55, "timestamp_str": "00:00:55",
                "speaker_name": "Петров С.А.",
                "speaker_position": "Министр финансов",
                "text": "Со своей стороны готовы рассмотреть дополнительное финансирование. Прошу подать заявку до 18 июня.",
                "confidence": 0.93,
            },
            {
                "timestamp_start": 78, "timestamp_str": "00:01:18",
                "speaker_name": "Губернатор",
                "speaker_position": "Губернатор Камчатского края",
                "text": "Принято. Петрову Сергею Александровичу — подготовить решение по дополнительному финансированию до 25 июня. Совещание закрыто.",
                "confidence": 0.99,
            },
        ]
