from bible_parser import extract_references
from bible_lookup import get_verse, get_chapter


def resolve_reference(reference):
    book = reference["book"]
    chapter = reference["chapter"]
    verse = reference["verse"]
    end_verse = reference.get("end_verse")

    if verse is None:
        verses = get_chapter(book, chapter)

    elif end_verse is not None:
        if end_verse < verse:
            return None

        verses = [
            item for item in get_chapter(book, chapter)
            if verse <= item["verse"] <= end_verse
        ]

        if len(verses) != end_verse - verse + 1:
            return None

    else:
        text = get_verse(book, chapter, verse)
        verses = [{"verse": verse, "text": text}] if text else []

    if not verses:
        return None

    return {**reference, "verses": verses}


def process_transcript(transcript):
    notes = []
    unresolved = []
    queue = []

    for reference in extract_references(transcript):
        if resolve_reference(reference):
            notes.append(reference)
        else:
            unresolved.append(reference)

    for reference in extract_references(transcript, command_only=True):
        resolved = resolve_reference(reference)
        if resolved:
            queue.append(resolved)

    return {
        "transcript": transcript,
        "sermon_references": notes,
        "unresolved_references": unresolved,
        "projection_queue": queue
    }


if __name__ == "__main__":
    transcript = "Open John 3:16 to 18."
    print(process_transcript(transcript))