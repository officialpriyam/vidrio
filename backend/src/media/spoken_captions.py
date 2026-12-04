"""Drop explicit music and singing cues while preserving timed dialogue."""

import re

_CUE = re.compile(
    r"[\[(<]\s*(?:(?:background|instrumental|intro|outro|upbeat|soft)\s+)?"
    r"(?:music(?:\s+(?:plays|playing|continues|fades))?|instrumental|singing|lyrics|humming)\s*[\])>]",
    re.IGNORECASE,
)
_SINGING = re.compile(r"^\s*[\[(<]\s*(?:singing|lyrics|humming)\s*[\])>]", re.IGNORECASE)
_NOTES = re.compile(r"[♪♫♬]+[^♪♫♬]*[♪♫♬]+|[♪♫♬]+")


def _excluded_spans(text: str) -> list[tuple[int, int]]:
    stripped = text.lstrip()
    if _SINGING.match(text) or (stripped.startswith(("♪", "♫", "♬")) and
                               not any(mark in stripped[1:] for mark in "♪♫♬")):
        return [(0, len(text))]
    spans = []
    for begin, end in sorted(match.span() for pattern in (_CUE, _NOTES) for match in pattern.finditer(text)):
        if spans and begin <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(end, spans[-1][1]))
        else:
            spans.append((begin, end))
    return spans


def caption_text(text: str) -> str:
    if "\n" in text:
        return "\n".join(line for raw in text.splitlines() if (line := caption_text(raw)))
    for begin, end in reversed(_excluded_spans(text)):
        text = text[:begin] + " " + text[end:]
    return text.strip()


def _timed_words(words: list[dict]) -> list[dict]:
    tokens = [str(word.get("text") or "") for word in words]
    spans = iter(_excluded_spans(" ".join(tokens)))
    span = next(spans, None)
    if span is None:
        return words
    result = []
    start = 0
    for word, token in zip(words, tokens):
        end = start + len(token)
        keep = start
        pieces = []
        while span is not None and span[0] < end:
            if span[1] > keep:
                pieces.append(token[keep-start:max(keep, span[0])-start])
                keep = max(keep, span[1])
            if span[1] > end:
                break
            span = next(spans, None)
        if keep < end:
            pieces.append(token[keep-start:])
        value = "".join(pieces)
        if value.strip():
            result.append(word if value == token else {**word, "text": value})
        start = end + 1
    return result


def spoken_transcript(data: dict) -> dict:
    utterances = data.get("utterances") or []
    spoken = []
    excluded = []
    for utterance in utterances:
        original = str(utterance.get("text") or "")
        text = caption_text(original)
        if text:
            spoken.append({**utterance, "text": text, "words": _timed_words(utterance.get("words") or [])})
        elif original:
            excluded.append((utterance.get("start") or 0, utterance.get("end") or 0))
    words = []
    for word in data.get("words") or []:
        if excluded:
            try:
                midpoint = (float(word.get("start") or 0) + float(word.get("end") or 0)) / 2
                if any(float(begin) <= midpoint < float(end) for begin, end in excluded):
                    continue
            except (ValueError, TypeError):
                pass
        words.append(word)
    if any(_excluded_spans(str(utterance.get("text") or "")) for utterance in utterances):
        text = " ".join(item["text"] for item in spoken)
    else:
        text = caption_text(str(data.get("text") or ""))
    return {**data, "text": text, "words": _timed_words(words), "utterances": spoken}
