"""
PPTX Loader Agent - Extracts slides and notes from PowerPoint files.

This agent is responsible for loading the .pptx file and populating
the state with extracted slide data.
"""

import logging
from typing import Any, Dict

from ..models import EvaluationState
from ..pptx_loader import PPTXLoader

logger = logging.getLogger(__name__)


def pptx_loader_node(state: EvaluationState) -> Dict[str, Any]:
    """
    LangGraph node for loading and extracting PowerPoint content.

    Args:
        state: Current evaluation state containing pptx_path

    Returns:
        Updated state with slides populated

    Raises:
        Exception: If file loading or parsing fails
    """
    logger.info("=" * 60)
    logger.info("PPTX Loader Agent - Starting")
    logger.info("=" * 60)

    pptx_path = state.get("pptx_path")
    if not pptx_path:
        error = "No pptx_path provided in state"
        logger.error(error)
        return {"error": error}

    try:
        # Load and extract slides
        loader = PPTXLoader(pptx_path)
        slides = loader.extract_slides()

        logger.info(f"Successfully extracted {len(slides)} slides")

        # Log summary
        for slide in slides:
            logger.debug(
                f"Slide {slide.index + 1}: "
                f"title='{slide.title}', "
                f"body={len(slide.body_text)} chars, "
                f"notes={len(slide.notes_text)} chars"
            )

        return {"slides": slides}

    except Exception as e:
        error = f"Failed to load PPTX file: {e}"
        logger.error(error, exc_info=True)
        return {"error": error}
