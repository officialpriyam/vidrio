from src.media.spoken_captions import caption_text, spoken_transcript
from src.media.transcription import _whisper_result_to_transcript_data, format_transcript_for_analysis


def test_marks_music_and_lyrics_but_preserves_dialogue():
    assert caption_text("[Background music] We queued the video.") == "We queued the video."
    assert caption_text("[Singing] Let the river run") == ""
    assert caption_text("♪ Let the river run ♪") == ""
    assert caption_text("We talked about music.") == "We talked about music."
    assert caption_text("♪ An open song cue\nWe are back.") == "We are back."


def test_timed_cue_tokens_are_removed_without_moving_spoken_words():
    tokens = ["[background", "music]", "hello", "there"]
    words = [{"text": token, "start": i * 1000, "end": (i + 1) * 1000} for i, token in enumerate(tokens)]
    result = spoken_transcript({"text": " ".join(tokens), "words": words})
    assert result["words"] == words[2:]
    assert result["text"] == "hello there"


def test_whisper_low_confidence_non_speech_is_excluded_from_caption_and_analysis():
    data = {
        "segments": [
            {"text": "Unreliable prediction", "no_speech_prob": 0.9, "avg_logprob": -1.1, "start": 0, "end": 1},
            {"text": "[Music]", "start": 1, "end": 2, "words": [{"word": "[Music]", "start": 1, "end": 2}]},
            {"text": "Hello", "start": 3, "end": 4, "words": [{"word": "Hello", "start": 3, "end": 4}]},
        ],
    }
    result = _whisper_result_to_transcript_data(data)
    assert result["text"] == "Hello"
    assert result["words"] == [{"text": "Hello", "start": 3000, "end": 4000, "confidence": 1.0, "speaker": None}]
    assert format_transcript_for_analysis(data) == ["[00:03 - 00:04] Hello"]
