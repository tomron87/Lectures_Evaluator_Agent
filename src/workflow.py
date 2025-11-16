"""
LangGraph workflow for lecture evaluation.

This module defines the multi-agent workflow using LangGraph's StateGraph.
The workflow coordinates the execution of all agents in the correct order.
"""

import logging
from typing import Any, Callable, Dict, Optional

from langgraph.graph import StateGraph, END

from .agents import (
    pptx_loader_node,
    rubric_designer_node,
    slide_evaluator_node,
    summary_node,
    report_node,
)
from .models import EvaluationState

logger = logging.getLogger(__name__)


def create_evaluation_workflow() -> StateGraph:
    """
    Create the LangGraph workflow for lecture evaluation.

    The workflow follows this sequence:
    1. PPTXLoaderAgent - Extract slides and notes from PPTX
    2. RubricDesignerAgent - Define evaluation KPIs
    3. SlideEvaluatorAgent - Evaluate each slide's content and notes
    4. SummaryAgent - Generate overall lecture summary
    5. ReportAgent - Create final markdown report

    Returns:
        Compiled StateGraph ready for execution
    """
    # Create the state graph
    workflow = StateGraph(EvaluationState)

    # Add nodes (agents)
    workflow.add_node("pptx_loader", pptx_loader_node)
    workflow.add_node("rubric_designer", rubric_designer_node)
    workflow.add_node("slide_evaluator", slide_evaluator_node)
    workflow.add_node("summary", summary_node)
    workflow.add_node("report", report_node)

    # Define the workflow edges (execution flow)
    workflow.set_entry_point("pptx_loader")

    workflow.add_edge("pptx_loader", "rubric_designer")
    workflow.add_edge("rubric_designer", "slide_evaluator")
    workflow.add_edge("slide_evaluator", "summary")
    workflow.add_edge("summary", "report")
    workflow.add_edge("report", END)

    # Compile the workflow
    app = workflow.compile()

    logger.debug("LangGraph workflow created and compiled")
    return app


def run_evaluation(
    pptx_path: str,
    output_path: str | None = None,
    apply_feedback: bool = False,
    threshold: float = 7.0,
    auto_apply: bool = False,
    improvement_scope: str = "both",
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """
    Run the complete lecture evaluation workflow.

    Args:
        pptx_path: Path to the PowerPoint file to evaluate
        output_path: Optional path for the output markdown report
        apply_feedback: If True, apply improvements to slides based on feedback
        threshold: Score threshold for improvements (default: 7.0)
        auto_apply: If True, automatically apply all improvements without approval
        improvement_scope: What to improve - 'both', 'content', or 'notes' (default: 'both')
        progress_callback: Optional callback function to report progress messages

    Returns:
        Final state dictionary containing all evaluation results

    Raises:
        Exception: If any step in the workflow fails
    """
    def report_progress(msg: str):
        """Helper to report progress via callback and logger."""
        logger.info(msg)
        if progress_callback:
            progress_callback(msg)

    report_progress("=" * 80)
    report_progress("LECTURE EVALUATION WORKFLOW - STARTING")
    report_progress("=" * 80)
    report_progress(f"Input file: {pptx_path}")
    if output_path:
        report_progress(f"Output file: {output_path}")
    logger.info("")

    # Create initial state
    initial_state: EvaluationState = {
        "pptx_path": pptx_path,
        "output_path": output_path,
        "slides": [],
        "kpi_definitions": {},
        "slide_evaluations": {},
        "presentation_evaluation": None,
        "overall_summary": None,
        "report_markdown": None,
        "report_file_path": None,
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "total_tokens": 0,
        "llm_provider": None,
        "llm_model": None,
        "error": None,
    }

    # Create and run the workflow
    app = create_evaluation_workflow()

    try:
        # Execute the workflow
        final_state = app.invoke(initial_state)

        # Check for errors
        if final_state.get("error"):
            raise Exception(f"Workflow error: {final_state['error']}")

        logger.info("")
        report_progress("=" * 80)
        report_progress("LECTURE EVALUATION WORKFLOW - COMPLETED")
        report_progress("=" * 80)
        report_progress(f"✅ Evaluated {len(final_state.get('slides', []))} slides")
        report_progress(f"📝 Report saved to: {final_state.get('report_file_path')}")
        logger.info("")
        logger.info("Token Usage Summary:")
        logger.info(f"  Input tokens:  {final_state.get('total_input_tokens', 0):,}")
        logger.info(f"  Output tokens: {final_state.get('total_output_tokens', 0):,}")
        logger.info(f"  Total tokens:  {final_state.get('total_tokens', 0):,}")
        logger.info("")

        # Apply improvements if requested
        if apply_feedback:
            logger.info("")
            report_progress("=" * 80)
            report_progress("APPLYING IMPROVEMENTS TO SLIDES")
            report_progress("=" * 80)

            from .improvement_applicator import ImprovementApplicator

            applicator = ImprovementApplicator(
                pptx_path=pptx_path,
                slides=final_state.get('slides', []),
                evaluations=final_state.get('slide_evaluations', {}),
                threshold=threshold,
                auto_apply=auto_apply,
                improvement_scope=improvement_scope,
                state=final_state,
                progress_callback=progress_callback,
            )

            try:
                improved_pptx_path = applicator.process_slides()

                # Update final state with improvement results
                final_state['improved_pptx_path'] = improved_pptx_path
                final_state['improvements_applied'] = applicator.improvements_applied
                final_state['improvements_rejected'] = applicator.improvements_rejected
                final_state['improvements_skipped'] = applicator.improvements_skipped
                final_state['improvement_errors'] = applicator.errors

            except Exception as e:
                logger.error(f"Failed to apply improvements: {e}", exc_info=True)
                logger.warning("Continuing without improvements...")

        return final_state

    except Exception as e:
        logger.error("=" * 80)
        logger.error("LECTURE EVALUATION WORKFLOW - FAILED")
        logger.error("=" * 80)
        logger.error(f"Error: {e}", exc_info=True)
        raise


def apply_improvements_from_report(
    pptx_path: str,
    report_path: str,
    threshold: float = 7.0,
    auto_apply: bool = False,
    improvement_scope: str = "both",
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """
    Apply improvements to a presentation using an existing evaluation report.

    Args:
        pptx_path: Path to the PowerPoint file
        report_path: Path to the markdown evaluation report
        threshold: Score threshold for improvements (default: 7.0)
        auto_apply: If True, automatically apply all improvements without approval
        improvement_scope: What to improve - 'both', 'content', or 'notes' (default: 'both')
        progress_callback: Optional callback function to report progress messages

    Returns:
        Dictionary with improvement results

    Raises:
        Exception: If loading or applying improvements fails
    """
    def report_progress(msg: str):
        """Helper to report progress via callback and logger."""
        logger.info(msg)
        if progress_callback:
            progress_callback(msg)

    report_progress("=" * 80)
    report_progress("APPLYING IMPROVEMENTS FROM REPORT")
    report_progress("=" * 80)
    report_progress(f"PPTX file: {pptx_path}")
    report_progress(f"Report file: {report_path}")
    report_progress(f"Threshold: {threshold}")
    report_progress(f"Auto-apply: {auto_apply}")
    logger.info("")

    try:
        # Parse the report to extract evaluations
        from .report_parser import ReportParser

        parser = ReportParser(report_path)
        evaluations = parser.parse_slide_evaluations()

        if not evaluations:
            raise Exception("No slide evaluations found in report")

        report_progress(f"📄 Loaded {len(evaluations)} slide evaluations from report")

        # Load slides from PPTX
        from .pptx_loader import PPTXLoader

        pptx_loader = PPTXLoader(pptx_path)
        slides = pptx_loader.extract_slides()

        report_progress(f"📊 Loaded {len(slides)} slides from PPTX")

        # Create state for token tracking
        state = {
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_tokens": 0,
        }

        # Apply improvements
        from .improvement_applicator import ImprovementApplicator

        report_progress("🔧 Starting improvement process...")

        applicator = ImprovementApplicator(
            pptx_path=pptx_path,
            slides=slides,
            evaluations=evaluations,
            threshold=threshold,
            auto_apply=auto_apply,
            improvement_scope=improvement_scope,
            state=state,
            progress_callback=progress_callback,
        )

        improved_pptx_path = applicator.process_slides()

        # Return results
        result = {
            "improved_pptx_path": improved_pptx_path,
            "improvements_applied": applicator.improvements_applied,
            "improvements_rejected": applicator.improvements_rejected,
            "improvements_skipped": applicator.improvements_skipped,
            "improvement_errors": applicator.errors,
            "total_input_tokens": state.get("total_input_tokens", 0),
            "total_output_tokens": state.get("total_output_tokens", 0),
            "total_tokens": state.get("total_tokens", 0),
        }

        logger.info("")
        logger.info("=" * 80)
        logger.info("IMPROVEMENTS APPLIED SUCCESSFULLY")
        logger.info("=" * 80)
        logger.info(f"Improved file: {improved_pptx_path}")
        logger.info(f"Slides improved: {applicator.improvements_applied}")
        logger.info(f"Improvements rejected: {applicator.improvements_rejected}")
        logger.info(f"Slides skipped: {applicator.improvements_skipped}")
        logger.info(f"Errors: {applicator.errors}")
        logger.info("")
        logger.info("Token Usage:")
        logger.info(f"  Input tokens:  {state.get('total_input_tokens', 0):,}")
        logger.info(f"  Output tokens: {state.get('total_output_tokens', 0):,}")
        logger.info(f"  Total tokens:  {state.get('total_tokens', 0):,}")
        logger.info("")

        return result

    except Exception as e:
        logger.error("=" * 80)
        logger.error("FAILED TO APPLY IMPROVEMENTS FROM REPORT")
        logger.error("=" * 80)
        logger.error(f"Error: {e}", exc_info=True)
        raise


def visualize_workflow() -> str:
    """
    Generate a visual representation of the workflow (if supported).

    Returns:
        String representation of the workflow graph
    """
    app = create_evaluation_workflow()

    try:
        # Try to get the graph representation
        graph_repr = app.get_graph().draw_ascii()
        return graph_repr
    except Exception as e:
        logger.debug(f"Could not generate visual graph: {e}")
        return "Workflow: pptx_loader → rubric_designer → slide_evaluator → summary → report"
