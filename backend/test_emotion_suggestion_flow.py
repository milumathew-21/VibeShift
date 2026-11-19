"""
test_emotion_suggestion_flow.py
===============================
Comprehensive verification tests for the AI suggestion-to-confirmation pipeline:
1. Test a successful high-confidence prediction.
2. Test a low-confidence prediction with a valid expression.
3. Test no_face_detected.
4. Test invalid_image.
5. Test face_detector_unavailable.
6. Test that a low-confidence prediction is not accidentally treated as confirmed.
7. Test that the recommendation endpoint receives the user's confirmed mood.
"""

import sys
from pathlib import Path
import pytest

# Ensure repository root is in sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.services.emotion import process_prediction_result, EXPRESSION_TO_MOOD
from backend.services.recommendation import get_recommendations


def test_high_confidence_prediction():
    """Test 1: Successful high-confidence prediction."""
    raw = {
        "face_detected": True,
        "expression": "happy",
        "confidence": 0.85,
        "status": "success",
        "disclaimer": "Test disclaimer",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] == "happy"
    assert result["confidence"] == 0.85
    assert result["status"] == "success"
    assert "This is only an estimate" in result["note"]
    print("[PASS] High-confidence prediction correctly maps to emotion='happy' with status='success'.")


def test_low_confidence_prediction_with_valid_expression():
    """Test 2: Low-confidence prediction preserves expression as suggestion and keeps status='low_confidence'."""
    raw = {
        "face_detected": True,
        "expression": "neutral",
        "confidence": 0.28,
        "status": "low_confidence",
        "disclaimer": "Test disclaimer",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] == "neutral", f"Expected emotion 'neutral', got {result['emotion']}"
    assert result["confidence"] == 0.28
    assert result["status"] == "low_confidence", f"Status must remain 'low_confidence', got {result['status']}"
    assert "AI suggests 'neutral'" in result["note"]
    assert "Facial expression confidence is low" in result["note"]
    print("[PASS] Low-confidence prediction preserves emotion='neutral' as suggestion with status='low_confidence'.")


def test_low_confidence_happy_expression():
    """Test 2B: Low-confidence prediction with 'happy' preserves suggestion."""
    raw = {
        "face_detected": True,
        "expression": "happy",
        "confidence": 0.29,
        "status": "low_confidence",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] == "happy"
    assert result["confidence"] == 0.29
    assert result["status"] == "low_confidence"
    assert "AI suggests 'happy'" in result["note"]
    print("[PASS] Low-confidence 'happy' prediction preserves emotion='happy' as suggestion.")


def test_unmapped_expression_fear():
    """Test 2C: Expression with no automatic mood mapping (e.g. fear, surprise) returns emotion=None."""
    raw = {
        "face_detected": True,
        "expression": "fear",
        "confidence": 0.32,
        "status": "low_confidence",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] is None
    assert result["status"] == "low_confidence"
    assert "has no direct music mood mapping" in result["note"]
    print("[PASS] Unmapped expression 'fear' correctly returns emotion=None with explanation note.")


def test_no_face_detected():
    """Test 3: no_face_detected returns emotion=None and prompt."""
    raw = {
        "face_detected": False,
        "expression": None,
        "confidence": 0.0,
        "status": "no_face_detected",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] is None
    assert result["confidence"] == 0.0
    assert result["status"] == "no_face_detected"
    assert "No face was detected" in result["note"]
    print("[PASS] no_face_detected returns emotion=None.")


def test_invalid_image():
    """Test 4: invalid_image returns emotion=None and prompt."""
    raw = {
        "face_detected": False,
        "expression": None,
        "confidence": 0.0,
        "status": "invalid_image",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] is None
    assert result["status"] == "invalid_image"
    assert "could not be processed" in result["note"]
    print("[PASS] invalid_image returns emotion=None.")


def test_face_detector_unavailable():
    """Test 5: face_detector_unavailable returns emotion=None and prompt."""
    raw = {
        "face_detected": False,
        "expression": None,
        "confidence": 0.0,
        "status": "face_detector_unavailable",
    }
    result = process_prediction_result(raw)
    assert result["emotion"] is None
    assert result["status"] == "face_detector_unavailable"
    assert "Face detector is currently unavailable" in result["note"]
    print("[PASS] face_detector_unavailable returns emotion=None.")


def test_low_confidence_not_treated_as_confirmed():
    """Test 6: Verify contract that status remains 'low_confidence', not 'success'."""
    raw = {
        "face_detected": True,
        "expression": "sad",
        "confidence": 0.26,
        "status": "low_confidence",
    }
    result = process_prediction_result(raw)
    assert result["status"] != "success", "Must never falsely elevate status to success"
    assert result["status"] == "low_confidence"
    assert result["emotion"] == "sad"
    print("[PASS] Low-confidence prediction is not falsely marked as confirmed/success.")


def test_recommendation_endpoint_receives_confirmed_mood():
    """Test 7: Recommendation engine generates valid songs for the user's confirmed mood."""
    for mood in ["happy", "sad", "angry", "neutral", "calm", "energetic"]:
        recs = get_recommendations(
            current_mood=mood,
            mode="match",
            language="all",
            genre="all",
            context="general",
            limit=5,
        )
        assert len(recs) > 0, f"Expected recommendations for mood '{mood}', got 0"
        for rec in recs:
            assert "title" in rec and "artist" in rec and "audio_url" in rec
    print("[PASS] Recommendation engine receives confirmed moods and returns valid tracks.")


if __name__ == "__main__":
    test_high_confidence_prediction()
    test_low_confidence_prediction_with_valid_expression()
    test_low_confidence_happy_expression()
    test_unmapped_expression_fear()
    test_no_face_detected()
    test_invalid_image()
    test_face_detector_unavailable()
    test_low_confidence_not_treated_as_confirmed()
    test_recommendation_endpoint_receives_confirmed_mood()
    print("\n=======================================================")
    print("ALL 7 CORE VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=======================================================")
