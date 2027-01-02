import re
from bible_parser import BOOKS, BOOK_ALIASES
from bible_lookup import get_chapter, DEFAULT_VERSION


COMMANDS = {
    'next': 'next',
    'next verse': 'next_verse',
    'go forward': 'next',
    'next chapter': 'next_chapter',
    'previous': 'previous',
    'previous verse': 'previous_verse',
    'go back': 'previous',
    'previous chapter': 'previous_chapter',
    'go back one chapter': 'previous_chapter'
}


def extract_navigation_command(transcript):
    text = transcript.lower().replace('’', "'")
    text = re.sub(r'[.,!?;]', ' ', text)
    text = ' '.join(text.split())

    text = re.sub(
        r"^(?:(?:now|please|can you|can we|let's)\s+)+",
        '',
        text
    )
    text = re.sub(r'\s+please$', '', text)
    text = re.sub(
        r'^(?:go to|turn to|move to|open|show)\s+(?:the\s+)?',
        '',
        text
    )

    return COMMANDS.get(text)


def adjacent_chapter(book, chapter, direction, version=DEFAULT_VERSION):
    target = chapter + direction

    if target >= 1 and get_chapter(book, target, version):
        return book, target

    index = BOOKS.index(book) + direction

    if not 0 <= index < len(BOOKS):
        return None

    new_book = BOOKS[index]
    new_chapter = 1

    if direction == -1:
        while get_chapter(new_book, new_chapter + 1, version):
            new_chapter += 1

    return new_book, new_chapter


def navigate_reference(current, command):
    if not current or command not in COMMANDS.values():
        return None

    book = BOOK_ALIASES.get(current['book'].strip().lower())
    if book not in BOOKS:
        return None

    chapter = current['chapter']
    verse = current.get('verse')
    version = current.get('version', DEFAULT_VERSION)
    direction = 1 if command.startswith('next') else -1

    if command.endswith('_chapter') or (
        verse is None and command in ('next', 'previous')
    ):
        target = adjacent_chapter(book, chapter, direction, version)
        if not target:
            return None

        book, chapter = target
        verse = None

    else:
        if verse is None:
            return None

        if direction == 1:
            verse = current.get('end_verse') or verse

        numbers = [
            item['verse'] for item in get_chapter(book, chapter, version)
        ]

        candidates = [
            number for number in numbers
            if (number - verse) * direction > 0
        ]

        if candidates:
            verse = min(candidates) if direction == 1 else max(candidates)
        else:
            target = adjacent_chapter(book, chapter, direction, version)

            if not target:
                return None

            book, chapter = target
            numbers = [
                item['verse'] for item in get_chapter(book, chapter, version)
            ]

            if not numbers:
                return None

            verse = min(numbers) if direction == 1 else max(numbers)

    return {
        'book': book,
        'chapter': chapter,
        'verse': verse,
        'end_verse': None,
        'version': version
    }


if __name__ == '__main__':
    current = {
        'book': 'Romans',
        'chapter': 8,
        'verse': 28,
        'end_verse': None,
        'version': 'KJV'
    }

    for command in ['next', 'previous', 'next_chapter', 'previous_chapter']:
        print(command, '->', navigate_reference(current, command))