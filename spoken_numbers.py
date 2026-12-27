import re

SMALL = [
    "zero", "one", "two", "three", "four", "five",
    "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen"
]

TENS = {
    2: "twenty", 3: "thirty", 4: "forty", 5: "fifty",
    6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"
}


def number_name(n):
    if n < 20:
        return SMALL[n]
    if n < 100:
        tens, units = divmod(n, 10)
        return TENS[tens] + (" " + SMALL[units] if units else "")
    return "one hundred" + (" and " + number_name(n - 100) if n > 100 else "")


NUMBER_WORDS = {}
for n in range(1, 200):
    name = number_name(n)
    NUMBER_WORDS[name] = n
    NUMBER_WORDS[name.replace(" and ", " ")] = n


def normalize_numbers(transcript):
    words = "|".join(
        re.escape(word).replace(r"\ ", r"[\s-]+")
        for word in sorted(NUMBER_WORDS, key=len, reverse=True)
    )

    def replace(match):
        number = re.sub(r"[\s-]+", " ", match.group(2).lower())
        return f"{match.group(1)} {NUMBER_WORDS[number]}"

    return re.sub(
        rf"\b(chapter|verse)\s+({words})\b",
        replace,
        transcript,
        flags=re.IGNORECASE
    )


if __name__ == "__main__":
    print(normalize_numbers("Open Psalm chapter one hundred and nineteen verse one hundred and seventy-six."))