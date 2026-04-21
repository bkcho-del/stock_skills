"""Tests for unified lesson conflict engine (KIK-570)."""

import pytest


class TestTokenize:
    def test_english(self):
        from src.data.lesson_conflict import tokenize
        assert tokenize("hello world") == ["hello", "world"]

    def test_japanese(self):
        from src.data.lesson_conflict import tokenize
        tokens = tokenize("고점매수RSI확인")
        assert "고점매수" in tokens
        assert "rsi" in tokens
        assert "확인" in tokens

    def test_mixed(self):
        from src.data.lesson_conflict import tokenize
        tokens = tokenize("VIX상승 → 관망")
        assert "vix" in tokens
        assert "상승" in tokens
        assert "관망" in tokens

    def test_empty(self):
        from src.data.lesson_conflict import tokenize
        assert tokenize("") == []


class TestKeywordSimilarityCJK:
    def test_japanese_identical(self):
        from src.data.lesson_conflict import keyword_similarity
        assert keyword_similarity("고점매수", "고점매수") == pytest.approx(1.0)

    def test_japanese_partial(self):
        from src.data.lesson_conflict import keyword_similarity
        sim = keyword_similarity("고점매수RSI높음", "고점매수RSI확인")
        assert sim > 0.3  # Shared: 고점매수, RSI

    def test_japanese_disjoint(self):
        from src.data.lesson_conflict import keyword_similarity
        sim = keyword_similarity("금리상승", "반도체수요")
        assert sim == 0.0

    def test_old_split_would_fail(self):
        """Old .split() would return 0.0 for Korean/Japanese without spaces."""
        from src.data.lesson_conflict import keyword_similarity
        # Without CJK tokenization, "고점매수" and "고점매수RSI" are single tokens
        sim = keyword_similarity("고점매수", "고점매수RSI")
        assert sim > 0  # CJK tokenizer should find overlap


class TestExtractTriggerAction:
    def test_structured_fields(self):
        from src.data.lesson_conflict import extract_trigger, extract_action
        les = {"trigger": "VIX상승", "expected_action": "관망"}
        assert extract_trigger(les) == "VIX상승"
        assert extract_action(les) == "관망"

    def test_content_fallback(self):
        from src.data.lesson_conflict import extract_trigger, extract_action
        les = {
            "content": "■trigger: 고점매수\n■expected_action: RSI 확인 후 매수",
            "trigger": "",
            "expected_action": "",
        }
        assert extract_trigger(les) == "고점매수"
        assert extract_action(les) == "RSI 확인 후 매수"

    def test_content_with_japanese_labels(self):
        from src.data.lesson_conflict import extract_trigger, extract_action
        les = {
            "content": "트리거: 패닉 매도\n다음 액션: 냉정히 기다린다",
            "trigger": "",
            "expected_action": "",
        }
        assert extract_trigger(les) == "패닉 매도"
        assert extract_action(les) == "냉정히 기다린다"

    def test_no_trigger(self):
        from src.data.lesson_conflict import extract_trigger
        les = {"content": "일반적인 학습"}
        assert extract_trigger(les) == ""


class TestFindConflicts:
    def test_contradicting_action(self):
        from src.data.lesson_conflict import find_conflicts

        new = {"id": "new", "trigger": "고점매수RSI높음", "expected_action": "매수", "content": ""}
        existing = [
            {"id": "old", "trigger": "고점매수RSI높음", "expected_action": "매수하지 않음", "content": ""},
        ]
        conflicts = find_conflicts(new, existing, similarity_threshold=0.3)
        assert len(conflicts) >= 1
        assert conflicts[0]["conflict_type"] == "contradicting_action"

    def test_no_conflict_same_action(self):
        from src.data.lesson_conflict import find_conflicts

        new = {"id": "new", "trigger": "VIX상승", "expected_action": "관망", "content": ""}
        existing = [
            {"id": "old", "trigger": "VIX상승", "expected_action": "관망", "content": ""},
        ]
        conflicts = find_conflicts(new, existing, similarity_threshold=0.3)
        for c in conflicts:
            assert c["conflict_type"] != "contradicting_action"

    def test_content_only_lessons(self):
        """Legacy lessons with trigger in content should be detected."""
        from src.data.lesson_conflict import find_conflicts

        new = {"id": "new", "trigger": "고점매수", "expected_action": "RSI확인", "content": ""}
        existing = [
            {"id": "old", "trigger": "", "expected_action": "",
             "content": "■trigger: 고점매수\n■expected_action: 매수하지 않음"},
        ]
        conflicts = find_conflicts(new, existing, similarity_threshold=0.3)
        assert len(conflicts) >= 1

    def test_skips_self(self):
        from src.data.lesson_conflict import find_conflicts

        les = {"id": "same", "trigger": "x", "expected_action": "y", "content": "z"}
        conflicts = find_conflicts(les, [les], similarity_threshold=0.0)
        assert len(conflicts) == 0

    def test_empty_existing(self):
        from src.data.lesson_conflict import find_conflicts
        assert find_conflicts({"trigger": "x"}, []) == []


class TestFindConflictPairs:
    def test_returns_map_with_details(self):
        from src.data.lesson_conflict import find_conflict_pairs

        lessons = [
            {"id": "a", "trigger": "고점잡음RSI", "expected_action": "매수금지"},
            {"id": "b", "trigger": "고점잡음RSI", "expected_action": "매수"},
        ]
        result = find_conflict_pairs(lessons)
        assert "a" in result
        assert "b" in result
        assert "매수" in result["a"]  # detail shows the other lesson's action

    def test_no_conflict(self):
        from src.data.lesson_conflict import find_conflict_pairs

        lessons = [
            {"id": "a", "trigger": "VIX", "expected_action": "관망"},
            {"id": "b", "trigger": "금리", "expected_action": "채권매도"},
        ]
        result = find_conflict_pairs(lessons)
        assert len(result) == 0
