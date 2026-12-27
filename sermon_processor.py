from bible_parser import extract_references
from bible_lookup import get_verse, get_chapter


def resolve_reference(reference):
    book = reference["book"]
    chapter = reference["chapter"]
    verse = reference["verse"]

    if verse is None:
        verses = get_chapter(book, chapter)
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
    transcript = "In John 3:16 we learn about love. Open Romans 8:28. Open John 99:99."
    print(process_transcript(transcript))