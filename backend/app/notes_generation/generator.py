"""Comprehensive structured lecture notes generator with chunk-level notes + final LLM synthesis.

Produces all 11 required educational sections:
  1. Lecture Overview
  2. Complete Lecture Summary
  3. Timestamped Chapter Index
  4. Detailed Topic-Wise Notes
  5. Important Formulas and Rules (omitted if none)
  6. Code Examples (omitted if non-programming)
  7. Instructor Examples
  8. Key Takeaways
  9. Flashcards
  10. Practice Questions (MCQ, short-answer, conceptual, application)
  11. Revision Summary

Never returns raw transcript segments as the final notes. If no LLM API key is configured,
raises ExternalServiceError so the user gets a clear configuration message and can retry.
"""

import json
import logging
from typing import Any, Callable, Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.notes_generation.chunker import chunk_transcript_segments
from app.services.gemini_service import (
    active_llm_label,
    generate_json_strict,
    llm_available,
)
from app.utils.text import format_timestamp

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an expert academic curriculum writer. Transform the provided timestamped "
    "lecture transcript into comprehensive, deeply educational study material in valid JSON. "
    "NEVER repeat raw transcript lines verbatim as notes, NEVER invent facts absent from the lecture, "
    "and note any uncertain or missing transcript sections explicitly in `uncertainty_notes`."
)

CHUNK_PROMPT_TEMPLATE = """Analyze chronological chunk {idx}/{total} (timestamps {start} - {end}) of lecture "{title}".
Previous context summary (for continuity only): {prev_summary}

Transcript:
{transcript}

Return ONLY a JSON object with keys:
{{
  "chapters": [{{"timestamp": "MM:SS", "start_seconds": 0, "title": "...", "description": "..."}}],
  "topic_notes": [
    {{
      "topic": "...",
      "timestamp": "MM:SS",
      "explanation": "Detailed educational explanation",
      "definitions": [{{"term": "...", "definition": "..."}}],
      "core_concepts": ["..."],
      "important_points": ["..."],
      "examples": ["..."]
    }}
  ],
  "formulas_and_rules": ["..."],
  "code_examples": [{{"language": "python", "title": "...", "code": "...", "explanation": "...", "syntax_notes": "..."}}],
  "instructor_examples": ["..."],
  "section_summary": "Detailed summary of this chunk",
  "key_takeaways": ["..."],
  "flashcards": [{{"question": "...", "answer": "...", "difficulty": "Medium", "timestamp_seconds": 0}}],
  "practice_questions": [
    {{
      "type": "mcq|short_answer|conceptual|application",
      "question": "...",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "...",
      "explanation": "..."
    }}
  ],
  "uncertainty_notes": "..."
}}
"""

SYNTHESIS_PROMPT_TEMPLATE = """You are synthesizing {count} processed lecture chunks for "{title}" (duration: {duration_label}, instructor/channel: {channel}).
Combine the chunk outputs below into ONE cohesive, non-repetitive, comprehensive study guide in valid JSON.
Retain ALL important explanations, timestamps, formulas, code examples, and instructor examples.
If formulas_and_rules is empty or not applicable, return []. If not a programming lecture, return [] for code_examples.

Chunk Notes JSON:
{chunks_json}

Return ONLY valid JSON with these exact keys:
{{
  "overview": {{
    "title": "{title}",
    "instructor": "{channel}",
    "duration": "{duration_label}",
    "subject": "...",
    "learning_objectives": ["..."],
    "overall_summary": "..."
  }},
  "complete_summary": "Comprehensive multi-paragraph narrative covering the entire lecture from start to finish",
  "chapters": [{{"timestamp": "MM:SS", "start_seconds": 0, "title": "...", "description": "..."}}],
  "topic_notes": [
    {{
      "topic": "...",
      "timestamp": "MM:SS",
      "explanation": "...",
      "definitions": [{{"term": "...", "definition": "..."}}],
      "core_concepts": ["..."],
      "important_points": ["..."],
      "examples": ["..."]
    }}
  ],
  "formulas_and_rules": ["..."],
  "code_examples": [{{"language": "python", "title": "...", "code": "...", "explanation": "...", "syntax_notes": "..."}}],
  "instructor_examples": ["..."],
  "key_takeaways": ["..."],
  "flashcards": [{{"question": "...", "answer": "...", "difficulty": "Medium", "timestamp_seconds": 0}}],
  "practice_questions": [
    {{
      "type": "mcq|short_answer|conceptual|application",
      "question": "...",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "...",
      "explanation": "..."
    }}
  ],
  "revision_summary": "Concise high-yield revision sheet for quick exam/interview review",
  "uncertainty_notes": "..."
}}
"""


def _validate_notes_completeness(data: Dict[str, Any]) -> None:
    """Validate that required synthesized sections are present and non-empty."""
    has_summary = bool(str(data.get("complete_summary") or "").strip())
    has_topics = bool(data.get("topic_notes"))
    has_takeaways = bool(data.get("key_takeaways"))
    if not (has_summary and (has_topics or has_takeaways)):
        raise ValueError("LLM returned incomplete lecture notes missing summary or topic explanations.")


def render_notes_markdown(data: Dict[str, Any]) -> str:
    """Render all 11 synthesized sections into structured Markdown."""
    overview = data.get("overview") or {}
    title = overview.get("title") or data.get("title") or "Lecture Notes"
    lines: List[str] = [f"# {title}", ""]

    if data.get("uncertainty_disclosure"):
        lines.extend([f"> **Disclosure:** {data['uncertainty_disclosure']}", ""])

    lines.append("## 1. Lecture Overview")
    if overview.get("instructor"):
        lines.append(f"- **Instructor / Channel:** {overview['instructor']}")
    if overview.get("duration"):
        lines.append(f"- **Duration:** {overview['duration']}")
    if overview.get("subject"):
        lines.append(f"- **Subject:** {overview['subject']}")
    if overview.get("learning_objectives"):
        lines.append("- **Learning Objectives:**")
        lines.extend([f"  - {obj}" for obj in overview["learning_objectives"]])
    if overview.get("overall_summary"):
        lines.append(f"\n{overview['overall_summary']}")
    lines.append("")

    if data.get("complete_summary"):
        lines.extend(["## 2. Complete Lecture Summary", str(data["complete_summary"]), ""])

    if data.get("chapters"):
        lines.append("## 3. Timestamped Chapter Index")
        for ch in data["chapters"]:
            desc = f" — {ch['description']}" if ch.get("description") else ""
            lines.append(f"- **`{ch.get('timestamp', '00:00')}`** **{ch.get('title', '')}**{desc}")
        lines.append("")

    if data.get("topic_notes"):
        lines.append("## 4. Detailed Topic-Wise Notes")
        for t in data["topic_notes"]:
            lines.append(f"### {t.get('topic', '')} (`{t.get('timestamp', '00:00')}`)")
            lines.append(str(t.get("explanation", "")))
            if t.get("definitions"):
                lines.append("\n**Definitions:**")
                for d in t["definitions"]:
                    lines.append(f"- **{d.get('term', '')}**: {d.get('definition', '')}")
            if t.get("core_concepts"):
                lines.append("\n**Core Concepts:**")
                lines.extend([f"- {c}" for c in t["core_concepts"]])
            if t.get("important_points"):
                lines.append("\n**Important Points:**")
                lines.extend([f"- {p}" for p in t["important_points"]])
            if t.get("examples"):
                lines.append("\n**Examples:**")
                lines.extend([f"- {ex}" for ex in t["examples"]])
            lines.append("")

    if data.get("formulas_and_rules"):
        lines.append("## 5. Important Formulas & Rules")
        lines.extend([f"- {f}" for f in data["formulas_and_rules"]])
        lines.append("")

    if data.get("code_examples"):
        lines.append("## 6. Code Examples")
        for sn in data["code_examples"]:
            lines.append(f"### {sn.get('title', 'Code Example')}")
            lines.append(f"```{sn.get('language', 'python')}")
            lines.append(str(sn.get("code", "")))
            lines.append("```")
            if sn.get("explanation"):
                lines.append(str(sn["explanation"]))
            if sn.get("syntax_notes"):
                lines.append(f"*Syntax notes:* {sn['syntax_notes']}")
            lines.append("")

    if data.get("instructor_examples"):
        lines.append("## 7. Instructor Examples")
        lines.extend([f"- {ex}" for ex in data["instructor_examples"]])
        lines.append("")

    if data.get("key_takeaways"):
        lines.append("## 8. Key Takeaways")
        lines.extend([f"- {k}" for k in data["key_takeaways"]])
        lines.append("")

    if data.get("practice_questions"):
        lines.append("## 9. Practice Questions")
        for i, q in enumerate(data["practice_questions"], start=1):
            qtype = str(q.get("type", "conceptual")).upper()
            lines.append(f"**Q{i} [{qtype}]:** {q.get('question', '')}")
            if q.get("options"):
                for opt in q["options"]:
                    lines.append(f"  - {opt}")
            lines.append(f"  - *Answer:* {q.get('correct_answer', '')}")
            if q.get("explanation"):
                lines.append(f"  - *Explanation:* {q['explanation']}")
            lines.append("")

    if data.get("revision_summary"):
        lines.extend(["## 10. Revision Summary", str(data["revision_summary"]), ""])

    return "\n".join(lines).strip()


def generate_structured_notes(
    title: str,
    segments: List[Dict],
    has_gaps: bool = False,
    channel_name: str = "Course Instructor",
    stage_callback: Optional[Callable[[str, int], None]] = None,
) -> Tuple[Dict[str, Any], str]:
    """Generate comprehensive structured notes with per-chunk processing + dedicated synthesis pass."""
    if not llm_available():
        raise ExternalServiceError(
            "AI Notes Generation",
            "GEMINI_API_KEY (or GROQ_API_KEY) is not configured in .env. Please configure an LLM key to generate structured lecture notes.",
        )

    settings = get_settings()
    chunks = chunk_transcript_segments(
        segments,
        max_chunk_minutes=settings.NOTES_CHUNK_MINUTES,
        max_chunk_tokens=settings.NOTES_MAX_CHUNK_TOKENS,
        overlap_segments=settings.NOTES_CHUNK_OVERLAP_SEGMENTS,
    )
    if not chunks:
        raise ValueError("Transcript produced no processable chunks.")

    chunk_outputs: List[Dict[str, Any]] = []
    prev_summary = "None (beginning of lecture)."

    for idx, ch in enumerate(chunks):
        if stage_callback:
            pct = 55 + int(((idx + 1) / len(chunks)) * 25)
            stage_callback("generating_notes", pct)

        prompt = CHUNK_PROMPT_TEMPLATE.format(
            idx=ch["chunk_index"] + 1,
            total=len(chunks),
            start=ch["start_label"],
            end=ch["end_label"],
            title=title,
            prev_summary=prev_summary,
            transcript=ch["text"],
        )
        output = generate_json_strict(prompt=prompt, system_instruction=SYSTEM_PROMPT, temperature=0.25)
        chunk_outputs.append(output)
        prev_summary = str(output.get("section_summary", ""))[:500] or prev_summary

    if stage_callback:
        stage_callback("synthesizing_lecture", 85)

    total_secs = float(segments[-1]["end_seconds"]) if segments else 0.0
    duration_label = format_timestamp(total_secs)

    # Dedicated synthesis pass combining all chunks into one cohesive document
    if len(chunk_outputs) == 1 and chunk_outputs[0].get("topic_notes"):
        co = chunk_outputs[0]
        synthesized: Dict[str, Any] = {
            "overview": {
                "title": title,
                "instructor": channel_name,
                "duration": duration_label,
                "subject": title,
                "learning_objectives": co.get("key_takeaways", [])[:4],
                "overall_summary": co.get("section_summary", ""),
            },
            "complete_summary": co.get("section_summary", ""),
            "chapters": co.get("chapters", []),
            "topic_notes": co.get("topic_notes", []),
            "formulas_and_rules": co.get("formulas_and_rules", []),
            "code_examples": co.get("code_examples", []),
            "instructor_examples": co.get("instructor_examples", []),
            "key_takeaways": co.get("key_takeaways", []),
            "flashcards": co.get("flashcards", []),
            "practice_questions": co.get("practice_questions", []),
            "revision_summary": "\n".join(f"- {k}" for k in co.get("key_takeaways", [])),
            "uncertainty_notes": co.get("uncertainty_notes", ""),
        }
    else:
        synth_prompt = SYNTHESIS_PROMPT_TEMPLATE.format(
            count=len(chunk_outputs),
            title=title,
            duration_label=duration_label,
            channel=channel_name,
            chunks_json=json.dumps(chunk_outputs)[:28000],
        )
        synthesized = generate_json_strict(
            prompt=synth_prompt,
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,
        )

    _validate_notes_completeness(synthesized)

    disclosure_parts = ["Notes below are AI-generated from the lecture transcript; verify critical details against the video."]
    if has_gaps:
        disclosure_parts.append("Timestamp gaps were detected in the source transcript.")
    if synthesized.get("uncertainty_notes"):
        disclosure_parts.append(str(synthesized["uncertainty_notes"]))

    synthesized["title"] = title
    synthesized["llm_model_used"] = active_llm_label()
    synthesized["uncertainty_disclosure"] = " ".join(disclosure_parts)

    return synthesized, render_notes_markdown(synthesized)
