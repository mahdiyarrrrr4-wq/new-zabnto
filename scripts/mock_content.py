"""Writes a small mock course in the same format as export_content.js, so the app
can be run and tested without the old ZabanTo source.

    python3 scripts/mock_content.py mock-content.json

Everything here is invented for testing. It is not course material.
"""

import json
import sys

WORDS_DE = [
    ["Hund", "سگ"], ["Katze", "گربه"], ["Haus", "خانه"], ["Buch", "کتاب"],
    ["Wasser", "آب"], ["Brot", "نان"], ["Auto", "ماشین"], ["Sonne", "خورشید"],
]
WORDS_EN = [
    ["apple", "سیب"], ["book", "کتاب"], ["water", "آب"], ["house", "خانه"],
    ["friend", "دوست"], ["school", "مدرسه"], ["window", "پنجره"], ["river", "رودخانه"],
]


def lesson(position, unit_index, level, title, title_fa, body):
    return {"position": position, "unit_index": unit_index, "level": level, "title": title, "title_fa": title_fa, "body": body}


def body(words, phrases, quiz):
    return {"w": words, "x": phrases, "g": quiz, "d": None}


def mc(question, options, answer_index):
    return [question, options, answer_index]


def language(code, name, words, prefix):
    lessons = [
        lesson(0, 0, "A1", f"{name}: greetings (mock)", "سلام (نمونه)",
               body(words[:4], [[f"{prefix} mock phrase one", "عبارت نمونهٔ یک"]],
                    [[f"Pick the meaning of «{words[0][0]}»", words[0][1], [words[0][1], words[1][1], words[2][1]]]])),
        lesson(1, 0, "A1", f"{name}: numbers (mock)", "اعداد (نمونه)",
               body(words[4:], [[f"{prefix} mock phrase two", "عبارت نمونهٔ دو"]],
                    [[f"Pick the meaning of «{words[4][0]}»", words[4][1], [words[4][1], words[5][1], words[6][1]]]])),
        lesson(2, 0, "A1", f"{name}: daily life (mock)", "زندگی روزمره (نمونه)", None),
        lesson(3, 1, "A2", f"{name}: past tense (mock)", "گذشته (نمونه)", None),
    ]
    units = [
        {"position": 0, "level": "A1", "title": "شروع (نمونه)", "lesson_count": 3},
        {"position": 1, "level": "A2", "title": "گذشته (نمونه)", "lesson_count": 1},
    ]
    story_lines = [[f"{prefix} story sentence {i}.", f"جملهٔ داستان {i}"] for i in range(1, 4)]
    return {
        "code": code,
        "name": name,
        "word_count": len(words) * 100,
        "course_key": f"mock_{code}",
        "units": units,
        "lessons": lessons,
        "banks": [
            {"key": "1", "kind": "gp", "data": [[f"Mock grammar: fill the gap in «{prefix} ___»", ["a", "b", "c"], "b"]]},
            {"key": "1.1", "kind": "M", "data": "یادداشت نمونه برای زیردرس."},
        ],
        "stories": [
            {"position": 0, "level": "A1", "title": f"{name} mock story", "title_fa": "داستان نمونه",
             "sentences": story_lines, "questions": None},
            {"position": 1, "level": "A2", "title": f"{name} story without text", "title_fa": "داستان بدون متن",
             "sentences": None, "questions": None},
        ],
        "exams": [
            {"exam": "torfl", "level": "A1", "name": f"{name} mock exam (A1)",
             "minutes": {"L": 2, "H": 1},
             "sections": {
                 "L": [{"k": "abc", "t": "Read the text and answer (mock).",
                        "q": [mc("Who is in the text?", ["Anna", "Ben", "Cara"], 1)]}],
                 "H": [{"k": "abc", "t": "Listen and answer (mock; no audio).",
                        "q": [mc("What time is it?", ["5", "6", "7"], 2)]}],
             }},
        ],
    }


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else "mock-content.json"
    data = {
        "languages": [
            language("de", "آلمانی", WORDS_DE, "Guten"),
            language("en", "انگلیسی", WORDS_EN, "Good"),
        ],
        "podcasts": [
            {"language": "de", "episode": "mock-1", "level": "A1", "title": "Mock episode",
             "title_fa": "قسمت نمونه", "data": {"hosts": [{"n": "Mock", "v": "m"}], "lines": [["Hallo!", "سلام!"]]}},
        ],
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"wrote {out}: {len(data['languages'])} languages, {len(data['podcasts'])} podcast")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
