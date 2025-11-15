"""
KPI (Key Performance Indicator) definitions for evaluating lecture slides, speaker notes,
and the overall presentation.

This module defines the evaluation rubric used to assess:
- Individual slide content (5 KPIs)
- Speaker notes (5 KPIs)
- Overall presentation quality (8 KPIs)

All evaluations use a 1-10 scale.
"""

from typing import Dict


def get_kpi_definitions() -> Dict[str, Dict[str, str]]:
    """
    Get the complete set of KPI definitions for evaluating slides, notes, and presentation.

    Returns:
        Dictionary with three categories: 'slide_content', 'speaker_notes', and 'presentation',
        each containing KPI names mapped to their descriptions.

    The KPI definitions are:
    - Slide Content (5 KPIs): Clarity, Structure, Focus, Pedagogical Effectiveness, Cognitive Load
    - Speaker Notes (5 KPIs): Oral Clarity, Alignment, Engagement, Depth, Pacing
    - Presentation (8 KPIs): Coherence, Progressive Complexity, Learning Objectives,
      Content Balance, Narrative Arc, Consistency, Completeness, Engagement Trajectory

    All scores are on a 1-10 scale where:
    - 1-3: Poor (significant issues, major improvements needed)
    - 4-6: Fair (adequate but with notable room for improvement)
    - 7-8: Good (solid quality with minor improvements possible)
    - 9-10: Excellent (exemplary, minimal to no improvements needed)
    """
    return {
        "slide_content": {
            "clarity_conciseness": (
                "Clarity & Conciseness: Is the text clear, concise, and unambiguous? "
                "Does it avoid unnecessary jargon, redundancy, or overly complex language? "
                "Can a student quickly grasp the main point?"
            ),
            "structure_logical_flow": (
                "Structure & Logical Flow: Does the slide fit logically into the lecture flow? "
                "Is there a clear internal structure (e.g., introduction, main points, conclusion)? "
                "Are ideas presented in a coherent, sequential order?"
            ),
            "focus_relevance": (
                "Focus & Relevance: Is the content on this slide focused and relevant to "
                "the lecture's learning objectives? Does it avoid tangential or off-topic information? "
                "Is every element on the slide necessary?"
            ),
            "pedagogical_effectiveness": (
                "Pedagogical Effectiveness: Does the slide support learning effectively? "
                "Does it use examples, analogies, diagrams, or step-by-step explanations? "
                "Are key concepts highlighted or signaled appropriately (e.g., bold, color, bullets)?"
            ),
            "cognitive_load": (
                "Cognitive Load: Is the amount of information appropriate? "
                "Is the slide too dense (overwhelming) or too sparse (underwhelming)? "
                "Does the visual layout help reduce unnecessary cognitive burden?"
            ),
        },
        "speaker_notes": {
            "oral_clarity": (
                "Oral Clarity: Is the text easy to speak aloud? "
                "Is it conversational and natural, or does it sound stilted and awkward when read? "
                "Would students find it easy to understand when spoken?"
            ),
            "alignment_with_slide": (
                "Alignment with Slide: Do the notes appropriately expand on the slide content "
                "rather than merely reading it verbatim? Do they add value, context, or examples "
                "that complement what's visible on the slide?"
            ),
            "engagement_relatability": (
                "Engagement & Relatability: Are the notes engaging and likely to maintain "
                "student attention? Do they use relatable language, real-world examples, "
                "questions, or storytelling elements to connect with the audience?"
            ),
            "depth_accuracy": (
                "Depth & Accuracy: Are the explanations correct and sufficiently detailed? "
                "Do they add meaningful depth and nuance to the slide content? "
                "Are technical terms explained appropriately for the target audience?"
            ),
            "pacing_timing": (
                "Pacing & Timing: Does the script seem appropriately paced for the slide content? "
                "Is there too much or too little to say for the amount of material on the slide? "
                "Would the timing feel natural in a live lecture?"
            ),
        },
        "presentation": {
            "overall_coherence_flow": (
                "Overall Coherence & Flow: Do the slides connect logically and build upon each other? "
                "Is there a clear progression of ideas throughout the presentation? "
                "Do transitions between topics feel natural and well-motivated?"
            ),
            "progressive_complexity": (
                "Progressive Complexity: Does the presentation appropriately scaffold difficulty? "
                "Are foundational concepts introduced before advanced ones? "
                "Is the learning curve appropriate for the target audience?"
            ),
            "learning_objectives_alignment": (
                "Learning Objectives Alignment: Does the presentation achieve clear learning goals? "
                "Are the objectives (stated or implied) well-addressed throughout? "
                "Does the content stay focused on these objectives?"
            ),
            "content_balance": (
                "Content Balance: Is there an appropriate mix of theory and practice? "
                "Are concepts balanced with examples and applications? "
                "Is the distribution of content across slides well-proportioned?"
            ),
            "narrative_arc": (
                "Narrative Arc: Does the presentation have a clear beginning, middle, and end? "
                "Is there an effective introduction that sets context? "
                "Does the conclusion effectively summarize or reinforce key takeaways?"
            ),
            "consistency": (
                "Consistency: Is the presentation style, formatting, and pedagogical approach uniform? "
                "Do slides follow consistent design principles? "
                "Is the level of detail and explanation consistent throughout?"
            ),
            "completeness": (
                "Completeness: Are all necessary topics and subtopics adequately covered? "
                "Are there obvious gaps or missing explanations? "
                "Does the presentation feel finished and self-contained?"
            ),
            "engagement_trajectory": (
                "Engagement Trajectory: Does the presentation maintain interest throughout? "
                "Are there engaging elements distributed across the lecture? "
                "Does the presentation avoid long stretches of monotonous or overly dense content?"
            ),
        },
    }


def get_slide_content_kpis() -> Dict[str, str]:
    """Get only the slide content KPI definitions."""
    return get_kpi_definitions()["slide_content"]


def get_speaker_notes_kpis() -> Dict[str, str]:
    """Get only the speaker notes KPI definitions."""
    return get_kpi_definitions()["speaker_notes"]


def get_presentation_kpis() -> Dict[str, str]:
    """Get only the presentation-level KPI definitions."""
    return get_kpi_definitions()["presentation"]


def format_kpis_for_prompt(kpis: Dict[str, str]) -> str:
    """
    Format KPI definitions for inclusion in LLM prompts.

    Args:
        kpis: Dictionary of KPI name -> description

    Returns:
        Formatted string suitable for prompt inclusion
    """
    formatted = []
    for i, (kpi_name, description) in enumerate(kpis.items(), 1):
        formatted.append(f"{i}. **{kpi_name}**: {description}")

    return "\n".join(formatted)


# Scoring guidelines for reference
SCORING_GUIDELINES = """
## Scoring Guidelines (1-10 scale)

**1-3 (Poor)**: Significant issues present. Major improvements needed. Content may be confusing,
                 irrelevant, overwhelming, or pedagogically unsound.

**4-6 (Fair)**: Adequate but with notable room for improvement. Content is acceptable but could
                be clearer, better structured, or more engaging.

**7-8 (Good)**: Solid quality with minor improvements possible. Content is clear, well-structured,
                and effective with only small refinements needed.

**9-10 (Excellent)**: Exemplary quality. Minimal to no improvements needed. Content demonstrates
                      best practices in educational design and delivery.
"""
