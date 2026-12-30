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

    references = extract_references(
        transcript,
        command_only=False
    )

    for reference in references:
        resolved = resolve_reference(reference)

        if resolved:
            notes.append(reference)
            queue.append(resolved)
        else:
            unresolved.append(reference)

    return {
        "transcript": transcript,
        "sermon_references": notes,
        "unresolved_references": unresolved,
        "projection_queue": queue
    }


if __name__ == "__main__":
    transcript = (
        "In Hebrews chapter 11 verse 1 we learn about faith. "
        "Please open Second Timothy chapter 1 verse 7. "
        "Let's turn to Psalm chapter 23 verse 1."
    )

    print(process_transcript(transcript))