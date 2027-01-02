from bible_parser import extract_references
from bible_lookup import get_verse, get_chapter, DEFAULT_VERSION


def resolve_reference(reference, version=DEFAULT_VERSION):
    book = reference['book']
    chapter = reference['chapter']
    verse = reference['verse']
    end_verse = reference.get('end_verse')
    version = version.upper()

    if verse is None:
        verses = get_chapter(book, chapter, version)

    elif end_verse is not None:
        if end_verse < verse:
            return None

        verses = [
            item for item in get_chapter(book, chapter, version)
            if verse <= item['verse'] <= end_verse
        ]

        if len(verses) != end_verse - verse + 1:
            return None

    else:
        text = get_verse(book, chapter, verse, version)
        verses = [{'verse': verse, 'text': text}] if text else []

    if not verses:
        return None

    return {**reference, 'version': version, 'verses': verses}


def process_transcript(transcript, version=DEFAULT_VERSION):
    notes = []
    unresolved = []
    queue = []

    references = extract_references(transcript, command_only=False)

    for reference in references:
        resolved = resolve_reference(reference, version)

        if resolved:
            notes.append(reference)
            queue.append(resolved)
        else:
            unresolved.append(reference)

    return {
        'transcript': transcript,
        'sermon_references': notes,
        'unresolved_references': unresolved,
        'projection_queue': queue
    }


if __name__ == '__main__':
    for version in ['WEB', 'ASV', 'KJV']:
        print(process_transcript('Open John 3:16.', version))