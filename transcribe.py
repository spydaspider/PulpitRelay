from functools import lru_cache
from faster_whisper import WhisperModel


@lru_cache(maxsize=1)
def get_model():
    return WhisperModel(
        "small.en",
        device="cpu",
        compute_type="int8"
    )


def transcribe_audio(audio):
    model = get_model()

    segments, info = model.transcribe(
    audio,
    language="en",
    vad_filter=True,
    condition_on_previous_text=False,
    beam_size=5,
    hotwords="Philippians, Isaiah, Romans, chapter, verse"
)

    return " ".join(
        segment.text.strip() for segment in segments
    )