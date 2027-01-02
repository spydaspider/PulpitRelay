import json
from pathlib import Path
from functools import lru_cache
from bible_parser import BOOK_ALIASES

DATA_DIR = Path(__file__).parent / 'data'
DEFAULT_VERSION = 'WEB'

BIBLE_FILES = {
    'WEB': ('World English Bible', DATA_DIR / 'bible.json'),
    'ASV': ('American Standard Version', DATA_DIR / 'bibles' / 'asv.json'),
    'KJV': ('King James Version', DATA_DIR / 'bibles' / 'kjv.json'),
}


def get_bible_versions():
    return [
        {'code': code, 'name': name}
        for code, (name, path) in BIBLE_FILES.items()
        if path.is_file()
    ]


def normalize_book(book):
    name = book.strip().lower()
    return BOOK_ALIASES.get(name, book).strip().lower()


@lru_cache(maxsize=3)
def load_bible(version):
    if version not in BIBLE_FILES:
        raise ValueError('Unknown Bible translation')

    _, path = BIBLE_FILES[version]

    with path.open(encoding='utf-8-sig') as file:
        bible = json.load(file)

    index = {}
    chapters = {}

    for item in bible['verses']:
        book = normalize_book(item['book_name'])
        chapter = int(item['chapter'])
        verse = int(item['verse'])
        text = item['text']

        if not text.strip():
            continue

        index[(book, chapter, verse)] = text
        chapters.setdefault((book, chapter), {})[verse] = text

    return index, chapters


def get_verse(book, chapter, verse, version=DEFAULT_VERSION):
    index, _ = load_bible(version.upper())
    return index.get((normalize_book(book), chapter, verse))


def get_chapter(book, chapter, version=DEFAULT_VERSION):
    _, chapters = load_bible(version.upper())
    verses = chapters.get((normalize_book(book), chapter), {})

    return [
        {'verse': number, 'text': text}
        for number, text in sorted(verses.items())
    ]


if __name__ == '__main__':
    for bible in get_bible_versions():
        print(bible['code'], get_verse('John', 3, 16, bible['code']))