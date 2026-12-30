import re
from difflib import SequenceMatcher
from spoken_numbers import normalize_numbers


BOOKS = [
    "Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy",
    "Joshua", "Judges", "Ruth", "1 Samuel", "2 Samuel",
    "1 Kings", "2 Kings", "1 Chronicles", "2 Chronicles",
    "Ezra", "Nehemiah", "Esther", "Job", "Psalms", "Proverbs",
    "Ecclesiastes", "Song of Solomon", "Isaiah", "Jeremiah",
    "Lamentations", "Ezekiel", "Daniel", "Hosea", "Joel", "Amos",
    "Obadiah", "Jonah", "Micah", "Nahum", "Habakkuk",
    "Zephaniah", "Haggai", "Zechariah", "Malachi",
    "Matthew", "Mark", "Luke", "John", "Acts", "Romans",
    "1 Corinthians", "2 Corinthians", "Galatians", "Ephesians",
    "Philippians", "Colossians", "1 Thessalonians", "2 Thessalonians",
    "1 Timothy", "2 Timothy", "Titus", "Philemon", "Hebrews",
    "James", "1 Peter", "2 Peter", "1 John", "2 John",
    "3 John", "Jude", "Revelation"
]

BOOK_ALIASES = {book.lower(): book for book in BOOKS}

PREFIXES = {
    "1": ["first", "one", "1st"],
    "2": ["second", "two", "2nd"],
    "3": ["third", "three", "3rd"]
}

for book in BOOKS:
    if book[0].isdigit():
        number, name = book.split(" ", 1)

        for prefix in PREFIXES[number]:
            BOOK_ALIASES[f"{prefix} {name.lower()}"] = book


BOOK_ALIASES.update({
    "gen": "Genesis",
    "exo": "Exodus",
    "exod": "Exodus",
    "lev": "Leviticus",
    "num": "Numbers",
    "deut": "Deuteronomy",
    "josh": "Joshua",
    "judg": "Judges",
    "psalm": "Psalms",
    "ps": "Psalms",
    "prov": "Proverbs",
    "eccl": "Ecclesiastes",
    "song of songs": "Song of Solomon",
    "isa": "Isaiah",
    "jer": "Jeremiah",
    "lam": "Lamentations",
    "ezek": "Ezekiel",
    "dan": "Daniel",
    "hos": "Hosea",
    "obad": "Obadiah",
    "mic": "Micah",
    "hab": "Habakkuk",
    "zeph": "Zephaniah",
    "hag": "Haggai",
    "zech": "Zechariah",
    "mal": "Malachi",
    "matt": "Matthew",
    "mt": "Matthew",
    "mrk": "Mark",
    "lk": "Luke",
    "jn": "John",
    "rom": "Romans",
    "gal": "Galatians",
    "eph": "Ephesians",
    "phil": "Philippians",
    "col": "Colossians",
    "heb": "Hebrews",
    "jas": "James",
    "revelations": "Revelation",
    "rev": "Revelation"
})


# Common speech recognition mistakes.
# These require a complete chapter and verse reference.
SPEECH_ALIASES = {
    "philippines": "Philippians",
    "rumors": "Romans",
    "rumours": "Romans",
    "romance": "Romans",
    "eyes out": "Isaiah",
    "extortus": "Exodus",
    "excellence": "Exodus",
    "excellus": "Exodus",
    "xodus": "Exodus",
    "execost": "Exodus",
    "leviticas": "Leviticus",
    "detrimony": "Deuteronomy",
    "deteronomy": "Deuteronomy",
    "theronomy": "Deuteronomy",
    "detronomy": "Deuteronomy",
    "first some more": "1 Samuel",
    "second some more": "2 Samuel",
    "sams": "Psalms",
    "salms": "Psalms",
    "some": "Psalms",
    "sum": "Psalms",
    "esta": "Esther",
    "look": "Luke",
    "titles": "Titus",
    "jute": "Jude",
    "juice": "Jude",
    "due": "Jude",
    "revealation": "Revelation",
    "revealations": "Revelation"
}


COMMAND_PREFIX = (
    r"\b(?:open|turn\s+to|show|display|let['’]s\s+send\s+to)\b"
    r"\s*,?\s*(?:the\s+book\s+of\s+)?"
)

SEPARATOR = r"\s*,?\s*"

FULL_REFERENCE = (
    r"\s*,?\s*(?:chapter\s+)?\d+\b"
    r"(?:\s*:\s*|\s*,?\s*verses?\s+)\d+\b"
)


def correct_book_names(transcript):
    aliases = "|".join(
        re.escape(name)
        for name in sorted(SPEECH_ALIASES, key=len, reverse=True)
    )

    # Correct known misheard names only near full references.
    transcript = re.sub(
        rf"\b({aliases})\b(?={FULL_REFERENCE})",
        lambda match: SPEECH_ALIASES[match.group(1).lower()],
        transcript,
        flags=re.IGNORECASE
    )

    # Fuzzy matching is restricted to explicit projection cues.
    pattern = (
        rf"(?P<command>{COMMAND_PREFIX})"
        r"(?P<name>(?:[123]\s+)?[a-z]+(?:\s+[a-z]+){0,3}?)"
        rf"(?={FULL_REFERENCE})"
    )

    def replace_similar_book(match):
        name = match.group("name").lower()

        if name in BOOK_ALIASES or len(name) < 5:
            return match.group(0)

        # Never invent the number of a numbered Bible book.
        prefix = name.split()[0] if name[0].isdigit() else None

        candidates = [
            book for book in BOOKS
            if (book.split()[0] if book[0].isdigit() else None)
            == prefix
        ]

        scores = sorted(
            (
                SequenceMatcher(None, name, book.lower()).ratio(),
                book
            )
            for book in candidates
        )

        if len(scores) < 2:
            return match.group(0)

        best_score, best_book = scores[-1]
        second_score = scores[-2][0]

        if best_score >= 0.85 and best_score - second_score >= 0.08:
            return match.group("command") + best_book

        return match.group(0)

    return re.sub(
        pattern,
        replace_similar_book,
        transcript,
        flags=re.IGNORECASE
    )


def extract_references(transcript, command_only=False):
    transcript = normalize_numbers(transcript)
    transcript = correct_book_names(transcript)

    book_pattern = "|".join(
        re.escape(book)
        for book in sorted(BOOK_ALIASES, key=len, reverse=True)
    )

    command_prefix = COMMAND_PREFIX if command_only else r"\b"

    pattern = (
        command_prefix
        + rf"({book_pattern})\b"
        + SEPARATOR
        + r"(?:chapter\s+)?(\d+)\b"
        + r"(?:(?:\s*:\s*|\s*,?\s*verses?\s+)(\d+)\b"
        + r"(?:\s*(?:[-–—]|to|through)\s*(\d+)\b)?"
        + r"|(?!\s*(?::|,?\s*verses?\b)))"
    )

    references = []

    for match in re.finditer(pattern, transcript, re.IGNORECASE):
        references.append({
            "book": BOOK_ALIASES[match.group(1).lower()],
            "chapter": int(match.group(2)),
            "verse": int(match.group(3)) if match.group(3) else None,
            "end_verse": int(match.group(4)) if match.group(4) else None
        })

    return references


if __name__ == "__main__":
    tests = [
        "Please open Philippines Chapter 4 verse 13.",
        "Please open Isaiah chapter 41 verse 10.",
        "Open John 3:16 to 18.",
        "In John 3:16 we learn about love.",
        "I travelled to the Philippines for 13 days."
    ]

    for transcript in tests:
        print("\nTranscript:", transcript)
        print("Sermon notes:", extract_references(transcript))
        print("Projection queue:", extract_references(
            transcript, command_only=True
        ))