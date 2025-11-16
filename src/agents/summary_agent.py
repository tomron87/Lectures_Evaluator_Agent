"""
Summary Agent - Generates overall lecture summary and presentation evaluation.

This agent analyzes all slide evaluations and produces:
1. A comprehensive summary of the entire lecture
2. Presentation-level KPI scores and evaluation
"""

import logging
from typing import Any, Dict

from ..llm_client import LLMClient
from ..models import EvaluationState, PresentationEvaluation

logger = logging.getLogger(__name__)


def summary_node(state: EvaluationState) -> Dict[str, Any]:
    """
    LangGraph node for generating overall lecture summary and presentation evaluation.

    Args:
        state: Current evaluation state with slide_evaluations populated

    Returns:
        Updated state with overall_summary and presentation_evaluation populated
    """
    logger.info("=" * 60)
    logger.info("Summary Agent - Starting")
    logger.info("=" * 60)

    slides = state.get("slides", [])
    slide_evaluations = state.get("slide_evaluations", {})

    if not slides or not slide_evaluations:
        error = "Missing slides or evaluations in state"
        logger.error(error)
        return {"error": error}

    try:
        # Initialize LLM client with state for token tracking
        llm_client = LLMClient(state=state)

        logger.info(f"Evaluating presentation as a whole ({len(slides)} slides)...")

        # Evaluate the presentation holistically
        presentation_eval = llm_client.evaluate_presentation(slides, slide_evaluations)

        # Create PresentationEvaluation object
        presentation_evaluation = PresentationEvaluation(
            presentation_scores=presentation_eval.scores,
            presentation_feedback_md=presentation_eval.feedback,
            strengths_md=presentation_eval.strengths,
            weaknesses_md=presentation_eval.weaknesses,
            recommendations_md=presentation_eval.recommendations,
        )

        logger.info(
            f"Presentation evaluation complete - "
            f"Avg score: {presentation_evaluation.average_presentation_score:.1f}/10"
        )

        # Generate overall summary (kept for backwards compatibility)
        logger.info("Generating lecture summary...")
        summary_obj = llm_client.generate_lecture_summary(slides, slide_evaluations)

        # Format the summary as markdown
        overall_summary = f"""## Overall Lecture Assessment

{summary_obj.summary}

### Strengths

{summary_obj.strengths}

### Areas for Improvement

{summary_obj.weaknesses}

### Recommendations

{summary_obj.recommendations}
"""

        logger.info("Successfully generated lecture summary and presentation evaluation")
        return {
            "overall_summary": overall_summary,
            "presentation_evaluation": presentation_evaluation,
            "total_input_tokens": state.get("total_input_tokens", 0),
            "total_output_tokens": state.get("total_output_tokens", 0),
            "total_tokens": state.get("total_tokens", 0),
        }

    except Exception as e:
        error = f"Failed to generate summary: {e}"
        logger.error(error, exc_info=True)
        return {"error": error}
