import json
from pathlib import Path

BIBLE_PATH = Path(__file__).parent / "data" / "bible.json"

with open(BIBLE_PATH, encoding="utf-8") as file:
    bible = json.load(file)

verse_index = {}

for item in bible["verses"]:
    key = (
        item["book_name"].lower(),
        item["chapter"],
        item["verse"]
    )
    if item["text"].strip():
        verse_index[key] = item["text"]


def get_verse(book, chapter, verse):
    return verse_index.get((book.lower(), chapter, verse))

def get_chapter(book, chapter):
    verses = [
        {"verse": v, "text": text}
        for (b, c, v), text in verse_index.items()
        if b == book.lower() and c == chapter
    ]
    return sorted(verses, key=lambda item: item["verse"])

if __name__ == "__main__":
    for item in get_chapter("Psalms", 23):
        print(item["verse"], item["text"])