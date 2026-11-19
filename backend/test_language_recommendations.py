"""
test_language_recommendations.py
================================
Verification test suite for strict language-based music recommendations in VibeShift.
"""

import sys
from pathlib import Path
from collections import Counter

# Ensure repo root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.database.db import get_db_connection
from backend.services.recommendation import get_recommendations, LANGUAGE_ALIASES


def test_language_distribution():
    print("\n--- 1. SONG LANGUAGE DISTRIBUTION IN CATALOGUE ---")
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT language, COUNT(*) FROM songs GROUP BY language ORDER BY COUNT(*) DESC")
    db_counts = dict(cursor.fetchall())
    conn.close()

    total_songs = sum(db_counts.values())
    print(f"Total songs in database: {total_songs}")
    for lang, count in db_counts.items():
        pct = (count / total_songs) * 100
        print(f"  • {lang:<12}: {count:>3} tracks ({pct:>5.1f}%)")
    
    assert total_songs > 0, "Database must not be empty"
    assert "Malayalam" in db_counts, "Malayalam songs must exist in catalogue"
    assert "English" in db_counts, "English songs must exist in catalogue"
    return db_counts


def test_malayalam_recommendations():
    print("\n--- 2. VERIFYING MALAYALAM SELECTION (EXCLUSIVELY MALAYALAM) ---")
    for mood in ["happy", "neutral", "calm", "energetic"]:
        recs = get_recommendations(
            current_mood=mood,
            mode="match",
            language="Malayalam",
            limit=10,
        )
        print(f"Mood '{mood}' + Language 'Malayalam': {len(recs)} tracks returned")
        assert len(recs) > 0, f"Expected tracks for mood '{mood}' in Malayalam"
        for song in recs:
            assert song["language"].lower() == "malayalam", (
                f"VIOLATION: Non-Malayalam track '{song['title']}' ({song['language']}) "
                f"was returned when Malayalam was selected!"
            )
            print(f"    - [Malayalam] {song['title']} by {song['artist']} (Moods: {song['mood_tags']})")
    print("[PASS] Selecting Malayalam returns 100% Malayalam songs. Zero English songs leaked.")


def test_english_recommendations():
    print("\n--- 3. VERIFYING ENGLISH SELECTION (EXCLUSIVELY ENGLISH) ---")
    for mood in ["happy", "sad", "angry", "energetic"]:
        recs = get_recommendations(
            current_mood=mood,
            mode="match",
            language="English",
            limit=10,
        )
        print(f"Mood '{mood}' + Language 'English': {len(recs)} tracks returned")
        assert len(recs) > 0, f"Expected tracks for mood '{mood}' in English"
        for song in recs:
            assert song["language"].lower() == "english", (
                f"VIOLATION: Non-English track '{song['title']}' ({song['language']}) "
                f"was returned when English was selected!"
            )
    print("[PASS] Selecting English returns 100% English songs. Zero other languages leaked.")


def test_insufficient_songs_behavior():
    print("\n--- 4. VERIFYING INSUFFICIENT SONGS BEHAVIOR ---")
    # In SQLite, Malayalam has only 1 track with 'angry' tag (Kuthanthram)
    recs_angry_mal = get_recommendations(
        current_mood="angry",
        mode="match",
        language="Malayalam",
        limit=10,
    )
    print(f"Requested limit=10 for Mood 'angry' + Language 'Malayalam': returned {len(recs_angry_mal)} track(s)")
    for song in recs_angry_mal:
        print(f"    - [{song['language']}] {song['title']} by {song['artist']} (Moods: {song['mood_tags']})")
        assert song["language"].lower() == "malayalam"
    
    # Must NOT backfill with 9 English/Hindi songs
    assert len(recs_angry_mal) == 1, (
        f"Expected exactly 1 matching Malayalam track, but got {len(recs_angry_mal)}. "
        f"Ensure other languages were not silently backfilled!"
    )
    print("[PASS] Insufficient songs case handled safely: returned only the genuine matching tracks without silent mixing.")


def test_language_aliases():
    print("\n--- 5. VERIFYING ALIAS & CASE NORMALIZATION ---")
    aliases_to_test = [
        ("malayalam", "malayalam"),
        ("MALAYALAM", "malayalam"),
        ("ml", "malayalam"),
        ("mal", "malayalam"),
        ("english", "english"),
        ("ENGLISH", "english"),
        ("en", "english"),
        ("eng", "english"),
    ]
    for raw_input, expected_lang in aliases_to_test:
        recs = get_recommendations(
            current_mood="happy",
            mode="match",
            language=raw_input,
            limit=5,
        )
        assert len(recs) > 0
        for song in recs:
            assert song["language"].lower() == expected_lang, (
                f"Alias '{raw_input}' failed: expected {expected_lang}, got {song['language']}"
            )
    print("[PASS] Language aliases ('ml', 'mal', 'en', 'eng') and case insensitivity work as expected.")


def test_all_supported_unfiltered():
    print("\n--- 6. VERIFYING 'ALL SUPPORTED' UNFILTERED MODE ---")
    recs = get_recommendations(
        current_mood="happy",
        mode="match",
        language="All Supported",
        limit=10,
    )
    langs_returned = {s["language"] for s in recs}
    print(f"Returned languages when 'All Supported' is chosen: {langs_returned}")
    assert len(recs) == 10
    assert len(langs_returned) > 1, "Expected multiple languages when language filter is 'All Supported'"
    print("[PASS] 'All Supported' correctly allows multi-language ranking.")


if __name__ == "__main__":
    test_language_distribution()
    test_malayalam_recommendations()
    test_english_recommendations()
    test_insufficient_songs_behavior()
    test_language_aliases()
    test_all_supported_unfiltered()
    print("\n" + "=" * 65)
    print("ALL LANGUAGE RECOMMENDATION TESTS PASSED 100%!")
    print("=" * 65)
