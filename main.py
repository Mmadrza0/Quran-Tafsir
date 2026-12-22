import sqlite3
import numpy as np
from html.parser import HTMLParser


DB_PATH = r"quran_content.db"



rng = np.random.Generator(np.random.PCG64DXSM())



class TafsirParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "h1", "h2", "h3", "br", "li"):
            self.text.append("\n")

    def handle_data(self, data):
        self.text.append(data)

    def get_text(self):
        result = "".join(self.text)
        lines = [line.strip() for line in result.splitlines()]
        return "\n".join(line for line in lines if line)



db = sqlite3.connect(DB_PATH)

try:
    cur = db.cursor()

    cur.execute("SELECT COUNT(*) FROM Verse")
    total_verses = cur.fetchone()[0]

    if total_verses == 0:
        raise ValueError("هیچ آیه‌ای در دیتابیس پیدا نشد.")


    random_number = int(rng.integers(0, total_verses))

    cur.execute("""
        SELECT Id, SurahId, VerseNumber, ArabicText
        FROM Verse
        ORDER BY Id
        LIMIT 1 OFFSET ?
    """, (random_number,))

    verse = cur.fetchone()

    verse_id, surah_id, verse_number, arabic_text = verse

    cur.execute("""
        SELECT Name
        FROM Surah
        WHERE Id = ?
    """, (surah_id,))

    surah_name = cur.fetchone()[0]

    cur.execute("""
        SELECT Text
        FROM VerseTranslation
        WHERE VerseId = ?
        AND LanguageId = 0
    """, (verse_id,))

    translation = cur.fetchone()

    cur.execute("""
        SELECT DISTINCT tc.Text
        FROM TafsirVerse tv
        JOIN TafsirContent tc
            ON tc.Id = tv.TafsirId
        WHERE tv.VerseId = ?
        AND tc.SourceId = 1
        AND tc.LanguageId = 0
        ORDER BY tc.Id
    """, (verse_id,))

    tafsir_rows = cur.fetchall()

    print("=" * 60)
    print(f"سوره: {surah_name}")
    print(f"شماره آیه: {verse_number}")
    print("=" * 60)

    print("\nمتن عربی:")
    print(arabic_text)

    print("\nترجمه فارسی:")
    print(translation[0] if translation else "ترجمه‌ای یافت نشد.")

    print("\nتفسیر نمونه:")
    print("-" * 60)

    if tafsir_rows:
        for row in tafsir_rows:
            parser = TafsirParser()
            parser.feed(row[0])
            print(parser.get_text())
    else:
        print("تفسیری برای این آیه یافت نشد.")

finally:
    db.close()