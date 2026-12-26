import re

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
    "James", "1 Peter", "2 Peter", "1 John", "2 John", "3 John",
    "Jude", "Revelation"
]


def extract_references(transcript):
    book_pattern = "|".join(
        re.escape(book)
        for book in sorted(BOOKS, key=len, reverse=True)
    )

    pattern = (
        rf"\b({book_pattern})\s+"
        r"(?:chapter\s+)?(\d+)"
        r"(?:(?:\s*:\s*|\s*,?\s+verse\s+)(\d+))?\b"
    )

    references = []

    for match in re.finditer(pattern, transcript, re.IGNORECASE):
        references.append({
            "book": match.group(1).title(),
            "chapter": int(match.group(2)),
            "verse": int(match.group(3)) if match.group(3) else None
        })

    return references


if __name__ == "__main__":
    transcript = (
        "Open Genesis chapter 1 verse 1. "
        "Turn to 2 Timothy 3:16 and Psalms 23."
    )
    print(extract_references(transcript))