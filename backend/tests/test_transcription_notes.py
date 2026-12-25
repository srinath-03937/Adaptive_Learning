"""Tests for two-tier transcript extraction, chronological chunking, and RAG ingestion."""

from pathlib import Path
from unittest.mock import patch

from app.notes_generation.chunker import chunk_transcript_segments
from app.notes_generation.generator import generate_structured_notes
from app.rag.ingestion import chunk_document_pages, extract_document_pages
from app.transcription.pipeline import extract_transcript_two_tier
from app.utils.text import extract_youtube_video_id, format_timestamp


def test_youtube_video_id_extraction_and_timestamp():
    assert extract_youtube_video_id("https://www.youtube.com/watch?v=rfscVS0vtbw") == "rfscVS0vtbw"
    assert extract_youtube_video_id("https://youtu.be/rfscVS0vtbw?t=45") == "rfscVS0vtbw"
    assert extract_youtube_video_id("rfscVS0vtbw") == "rfscVS0vtbw"
    assert extract_youtube_video_id("not-a-valid-url") is None
    assert format_timestamp(125) == "02:05"
    assert format_timestamp(3725) == "01:02:05"


def test_two_tier_prefers_captions_without_audio_download():
    mock_segs = [
        {"segment_index": 0, "start_seconds": 0.0, "end_seconds": 10.0, "text": "Welcome to Python loops."},
        {"segment_index": 1, "start_seconds": 10.0, "end_seconds": 25.0, "text": "Let us learn for loops."},
    ]
    with (
        patch("app.transcription.pipeline.extract_youtube_captions", return_value=(mock_segs, "en")),
        patch("app.transcription.pipeline.transcribe_audio_fallback") as mock_fallback,
    ):
        segs, method, lang, has_gaps = extract_transcript_two_tier("rfscVS0vtbw", "https://youtu.be/rfscVS0vtbw")
        assert method == "youtube_captions"
        assert lang == "en"
        assert has_gaps is False
        assert len(segs) == 2
        mock_fallback.assert_not_called()


def test_two_tier_falls_back_when_captions_missing():
    fallback_segs = [{"segment_index": 0, "start_seconds": 0.0, "end_seconds": 15.0, "text": "Transcribed audio."}]
    with (
        patch("app.transcription.pipeline.extract_youtube_captions", return_value=(None, None)),
        patch("app.transcription.pipeline.transcribe_audio_fallback", return_value=fallback_segs) as mock_fb,
    ):
        segs, method, _, _ = extract_transcript_two_tier("rfscVS0vtbw", "https://youtu.be/rfscVS0vtbw")
        assert method == "groq_whisper_fallback"
        assert len(segs) == 1
        mock_fb.assert_called_once()


def test_chronological_chunking_and_synthesized_notes():
    segments = [
        {"segment_index": i, "start_seconds": float(i * 600), "end_seconds": float(i * 600 + 580), "text": f"Concept block {i} explanation " * 20}
        for i in range(10)
    ]
    chunks = chunk_transcript_segments(segments, max_chunk_minutes=40, max_chunk_tokens=7000, overlap_segments=1)
    assert len(chunks) >= 2
    assert chunks[0]["start_label"] == "00:00"

    mock_chunk = {
        "chapters": [{"timestamp": "00:00", "start_seconds": 0, "title": "Intro", "description": "Basics"}],
        "topic_notes": [{"topic": "Gradient Descent", "timestamp": "00:00", "explanation": "Optimization method.", "definitions": [], "core_concepts": ["Loss minimization"], "important_points": [], "examples": []}],
        "formulas_and_rules": ["theta := theta - alpha * grad"],
        "code_examples": [],
        "instructor_examples": ["Ball rolling down hill"],
        "section_summary": "Explained optimization.",
        "key_takeaways": ["Learning rate controls step size"],
        "flashcards": [{"question": "What does learning rate control?", "answer": "Step size", "difficulty": "Medium", "timestamp_seconds": 0}],
        "practice_questions": [{"type": "conceptual", "question": "Why normalize features?", "options": [], "correct_answer": "Faster convergence", "explanation": "Balances gradients."}],
        "uncertainty_notes": "",
    }
    mock_synth = {
        "overview": {"title": "ML Lecture", "instructor": "Dr. A", "duration": "01:40:00", "subject": "ML", "learning_objectives": ["Understand GD"], "overall_summary": "Full optimization lecture."},
        "complete_summary": "Comprehensive narrative covering gradient descent across all chunks.",
        "chapters": mock_chunk["chapters"],
        "topic_notes": mock_chunk["topic_notes"],
        "formulas_and_rules": mock_chunk["formulas_and_rules"],
        "code_examples": [],
        "instructor_examples": mock_chunk["instructor_examples"],
        "key_takeaways": mock_chunk["key_takeaways"],
        "flashcards": mock_chunk["flashcards"],
        "practice_questions": mock_chunk["practice_questions"],
        "revision_summary": "Review learning rate and feature scaling.",
        "uncertainty_notes": "",
    }

    def _fake_llm(prompt: str, **_kwargs):
        return mock_synth if "synthesizing" in prompt.lower() else mock_chunk

    with (
        patch("app.notes_generation.generator.llm_available", return_value=True),
        patch("app.notes_generation.generator.generate_json_strict", side_effect=_fake_llm),
    ):
        structured, markdown = generate_structured_notes("ML Lecture", segments, has_gaps=True)
        assert "1. Lecture Overview" in markdown
        assert "2. Complete Lecture Summary" in markdown
        assert "Comprehensive narrative" in markdown
        assert len(structured["flashcards"]) >= 1

    # Test F: Missing API key raises ExternalServiceError rather than returning raw transcript
    import pytest

    from app.core.exceptions import ExternalServiceError

    with patch("app.notes_generation.generator.llm_available", return_value=False):
        with pytest.raises(ExternalServiceError):
            generate_structured_notes("ML Lecture", segments[:2])


def test_rag_text_ingestion_and_chunking(tmp_path: Path):
    sample = tmp_path / "ncert_sample.txt"
    sample.write_text(
        "Chapter 13 Photosynthesis\n\nLight reactions occur in thylakoid membranes and produce ATP and NADPH.\n\n"
        "The Calvin cycle occurs in the stroma and fixes CO2 via RuBisCO.",
        encoding="utf-8",
    )
    pages = extract_document_pages(sample, "txt")
    assert len(pages) == 3
    chunks = chunk_document_pages(pages, default_chapter="Chapter 13")
    assert len(chunks) == 3
    assert chunks[0]["chapter"] is not None
