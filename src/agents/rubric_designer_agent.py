"""
Rubric Designer Agent - Defines evaluation KPIs.

This agent populates the state with KPI definitions that will be used
for evaluating slide content and speaker notes.
"""

import logging
from typing import Any, Dict

from ..kpi_definitions import get_kpi_definitions
from ..models import EvaluationState

logger = logging.getLogger(__name__)


def rubric_designer_node(state: EvaluationState) -> Dict[str, Any]:
    """
    LangGraph node for defining evaluation KPIs.

    Args:
        state: Current evaluation state

    Returns:
        Updated state with kpi_definitions populated
    """
    logger.info("=" * 60)
    logger.info("Rubric Designer Agent - Starting")
    logger.info("=" * 60)

    kpi_definitions = get_kpi_definitions()

    slide_kpis = kpi_definitions["slide_content"]
    notes_kpis = kpi_definitions["speaker_notes"]

    logger.info(f"Loaded {len(slide_kpis)} slide content KPIs")
    logger.info(f"Loaded {len(notes_kpis)} speaker notes KPIs")

    # Log the KPI names for reference
    logger.debug("Slide Content KPIs:")
    for kpi_name in slide_kpis.keys():
        logger.debug(f"  - {kpi_name}")

    logger.debug("Speaker Notes KPIs:")
    for kpi_name in notes_kpis.keys():
        logger.debug(f"  - {kpi_name}")

    return {"kpi_definitions": kpi_definitions}
