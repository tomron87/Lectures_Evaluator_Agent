"""
Slide Evaluator Agent - Evaluates both slide content and speaker notes.

This agent processes all slides, calling the LLM to evaluate both
the visible content and speaker notes for each slide.
"""

import logging
from typing import Any, Dict

from ..llm_client import LLMClient
from ..models import EvaluationState, SlideEvaluation

logger = logging.getLogger(__name__)


def slide_evaluator_node(state: EvaluationState) -> Dict[str, Any]:
    """
    LangGraph node for evaluating all slides (content and notes).

    This node combines the functionality of SlideContentEvaluatorAgent
    and NotesEvaluatorAgent, processing each slide completely.

    Args:
        state: Current evaluation state with slides populated

    Returns:
        Updated state with slide_evaluations populated
    """
    logger.info("=" * 60)
    logger.info("Slide Evaluator Agent - Starting")
    logger.info("=" * 60)

    slides = state.get("slides", [])
    if not slides:
        error = "No slides found in state"
        logger.error(error)
        return {"error": error}

    try:
        # Initialize LLM client with state for token tracking
        llm_client = LLMClient(state=state)

        # Capture LLM configuration
        logger.info(f"Using LLM: {llm_client.provider} / {llm_client.model}")

        slide_evaluations = {}

        for i, slide in enumerate(slides, 1):
            logger.info(f"Evaluating slide {i}/{len(slides)}: {slide.title or 'Untitled'}")

            # Evaluate slide content
            logger.debug(f"  Evaluating content for slide {slide.index + 1}...")
            content_eval = llm_client.evaluate_slide_content(slide)

            # Evaluate speaker notes
            logger.debug(f"  Evaluating notes for slide {slide.index + 1}...")
            notes_eval = llm_client.evaluate_notes(slide)

            # Create combined summary
            combined_summary = _create_combined_summary(
                slide, content_eval, notes_eval
            )

            # Create SlideEvaluation object
            evaluation = SlideEvaluation(
                slide_index=slide.index,
                slide_scores=content_eval.scores,
                notes_scores=notes_eval.scores,
                slide_feedback_md=content_eval.feedback,
                notes_feedback_md=notes_eval.feedback,
                combined_summary_md=combined_summary,
            )

            slide_evaluations[slide.index] = evaluation

            logger.info(
                f"  Slide {slide.index + 1} - "
                f"Content avg: {evaluation.average_slide_score:.1f}/10, "
                f"Notes avg: {evaluation.average_notes_score:.1f}/10"
            )

        logger.info(f"Successfully evaluated {len(slide_evaluations)} slides")
        return {
            "slide_evaluations": slide_evaluations,
            "llm_provider": llm_client.provider,
            "llm_model": llm_client.model,
            "total_input_tokens": state.get("total_input_tokens", 0),
            "total_output_tokens": state.get("total_output_tokens", 0),
            "total_tokens": state.get("total_tokens", 0),
        }

    except Exception as e:
        error = f"Failed to evaluate slides: {e}"
        logger.error(error, exc_info=True)
        return {"error": error}


def _create_combined_summary(slide, content_eval, notes_eval) -> str:
    """
    Create a brief combined summary for a slide.

    Args:
        slide: The slide being evaluated
        content_eval: SlideContentEvaluation result
        notes_eval: NotesEvaluation result

    Returns:
        Markdown formatted combined summary
    """
    avg_content = sum(
        [
            content_eval.scores.clarity_conciseness,
            content_eval.scores.structure_logical_flow,
            content_eval.scores.focus_relevance,
            content_eval.scores.pedagogical_effectiveness,
            content_eval.scores.cognitive_load,
        ]
    ) / 5

    avg_notes = sum(
        [
            notes_eval.scores.oral_clarity,
            notes_eval.scores.alignment_with_slide,
            notes_eval.scores.engagement_relatability,
            notes_eval.scores.depth_accuracy,
            notes_eval.scores.pacing_timing,
        ]
    ) / 5

    summary = f"**Overall Assessment:** Content score: {avg_content:.1f}/10, Notes score: {avg_notes:.1f}/10"

    return summary
