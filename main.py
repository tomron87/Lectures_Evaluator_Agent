#!/usr/bin/env python3
"""
Lecture Slides Evaluator - Main CLI entry point.

This script provides a command-line interface for evaluating PowerPoint lectures
using a multi-agent system with LangGraph and OpenAI.

Usage:
    python main.py --pptx-path lecture.pptx
    python main.py --pptx-path lecture.pptx --output report.md
    python main.py --pptx-path lecture.pptx --verbose
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Optional: Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional

from src.workflow import run_evaluation, visualize_workflow, apply_improvements_from_report


def setup_logging(verbose: bool = False):
    """
    Configure logging for the application.

    Args:
        verbose: If True, set log level to DEBUG, otherwise use LOG_LEVEL env var or INFO
    """
    # Determine log level
    if verbose:
        log_level = logging.DEBUG
    else:
        log_level_name = os.environ.get("LOG_LEVEL", "INFO").upper()
        log_level = getattr(logging, log_level_name, logging.INFO)

    # Configure logging format
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Reduce noise from some third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def validate_environment():
    """
    Validate that required environment variables are set based on provider.

    Raises:
        SystemExit: If validation fails
    """
    provider = os.environ.get("LLM_PROVIDER", "openai").lower()

    if provider == "openai":
        # Validate OpenAI configuration
        api_key = os.environ.get("OPENAI_API_KEY")

        if not api_key:
            print("ERROR: OPENAI_API_KEY environment variable is not set.", file=sys.stderr)
            print("", file=sys.stderr)
            print("Please set your OpenAI API key:", file=sys.stderr)
            print("  export OPENAI_API_KEY='your-api-key-here'", file=sys.stderr)
            print("", file=sys.stderr)
            print("Or create a .env file with:", file=sys.stderr)
            print("  OPENAI_API_KEY=your-api-key-here", file=sys.stderr)
            print("", file=sys.stderr)
            sys.exit(1)

    elif provider == "ollama":
        # Validate Ollama is installed
        from src.ollama_helper import is_ollama_installed, get_ollama_version

        if not is_ollama_installed():
            print("ERROR: Ollama is not installed.", file=sys.stderr)
            print("", file=sys.stderr)
            print("Please install Ollama:", file=sys.stderr)
            print("  Visit: https://ollama.com", file=sys.stderr)
            print("", file=sys.stderr)
            print("Or switch to OpenAI:", file=sys.stderr)
            print("  export LLM_PROVIDER=openai", file=sys.stderr)
            print("  export OPENAI_API_KEY='your-api-key-here'", file=sys.stderr)
            print("", file=sys.stderr)
            sys.exit(1)

        version = get_ollama_version()
        if version:
            print(f"Ollama version: {version}")

    else:
        print(f"ERROR: Invalid LLM_PROVIDER: {provider}", file=sys.stderr)
        print("Valid options: 'openai' or 'ollama'", file=sys.stderr)
        sys.exit(1)


def validate_pptx_file(pptx_path: str) -> Path:
    """
    Validate that the PPTX file exists and is readable.

    Args:
        pptx_path: Path to the PPTX file

    Returns:
        Validated Path object

    Raises:
        SystemExit: If validation fails
    """
    path = Path(pptx_path)

    if not path.exists():
        print(f"ERROR: File not found: {pptx_path}", file=sys.stderr)
        sys.exit(1)

    if not path.is_file():
        print(f"ERROR: Not a file: {pptx_path}", file=sys.stderr)
        sys.exit(1)

    if path.suffix.lower() not in [".pptx", ".ppt"]:
        print(f"ERROR: File must be a PowerPoint file (.pptx or .ppt): {pptx_path}", file=sys.stderr)
        sys.exit(1)

    return path


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Evaluate PowerPoint lecture slides using multi-agent AI analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Evaluate a presentation with default output
  python main.py --pptx-path my_lecture.pptx

  # Specify custom output path
  python main.py --pptx-path my_lecture.pptx --output evaluation.md

  # Run with verbose logging
  python main.py --pptx-path my_lecture.pptx --verbose

  # Evaluate and apply improvements with approval prompts
  python main.py --pptx-path my_lecture.pptx --apply-feedback --threshold 7

  # Auto-apply all improvements (no prompts)
  python main.py --pptx-path my_lecture.pptx --apply-feedback --auto-apply

  # Apply improvements from existing report
  python main.py --pptx-path my_lecture.pptx --apply-from-report evaluation.md --threshold 6

Environment Variables:
  LLM_PROVIDER      LLM provider: 'openai' or 'ollama' (default: openai)

  OpenAI (cloud):
    OPENAI_API_KEY  OpenAI API key (required for OpenAI)
    OPENAI_MODEL    Model to use (default: gpt-4o-mini)

  Ollama (local):
    OLLAMA_MODEL    Model to use (default: llama3.1:8b)
    OLLAMA_BASE_URL Base URL (default: http://localhost:11434)
    OLLAMA_AUTO_PULL Auto-pull models (default: true)

  General:
    LOG_LEVEL       Logging level (default: INFO)

For more information, see README.md
        """,
    )

    parser.add_argument(
        "--pptx-path",
        type=str,
        required=True,
        help="Path to the PowerPoint (.pptx) file to evaluate",
    )

    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Path for the output markdown report (default: auto-generated)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging (DEBUG level)",
    )

    parser.add_argument(
        "--show-workflow",
        action="store_true",
        help="Display the workflow graph and exit (no evaluation)",
    )

    parser.add_argument(
        "--apply-feedback",
        action="store_true",
        help="Apply improvements to slides based on evaluation feedback (creates improved PPTX)",
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=7.0,
        help="Score threshold for improvements (slides below this will be improved, default: 7.0)",
    )

    parser.add_argument(
        "--auto-apply",
        action="store_true",
        help="Automatically apply all improvements without asking for approval (requires --apply-feedback)",
    )

    parser.add_argument(
        "--apply-from-report",
        type=str,
        default=None,
        help="Apply improvements from existing markdown report (requires --pptx-path)",
    )

    parser.add_argument(
        "--improvement-scope",
        type=str,
        choices=["both", "content", "notes"],
        default="both",
        help="What to improve: 'both' (default), 'content' only, or 'notes' only",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(verbose=args.verbose)
    logger = logging.getLogger(__name__)

    # Show workflow if requested
    if args.show_workflow:
        print("\nLecture Evaluation Workflow:")
        print("=" * 60)
        print(visualize_workflow())
        print("=" * 60)
        print()
        sys.exit(0)

    # Validate environment
    try:
        validate_environment()
    except SystemExit:
        raise
    except Exception as e:
        logger.error(f"Environment validation failed: {e}")
        sys.exit(1)

    # Validate input file
    try:
        pptx_path = validate_pptx_file(args.pptx_path)
    except SystemExit:
        raise
    except Exception as e:
        logger.error(f"File validation failed: {e}")
        sys.exit(1)

    # Display configuration
    provider = os.environ.get("LLM_PROVIDER", "openai").lower()
    if provider == "openai":
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        logger.info(f"Using OpenAI (cloud) with model: {model}")
    else:
        model = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
        logger.info(f"Using Ollama (local) with model: {model}")

    # Validate argument combinations
    if args.auto_apply and not args.apply_feedback and not args.apply_from_report:
        logger.error("--auto-apply requires either --apply-feedback or --apply-from-report")
        sys.exit(1)

    if args.apply_from_report and args.apply_feedback:
        logger.error("Cannot use both --apply-from-report and --apply-feedback")
        sys.exit(1)

    # Handle apply-from-report mode
    if args.apply_from_report:
        # Validate report file exists
        report_path = Path(args.apply_from_report)
        if not report_path.exists():
            logger.error(f"Report file not found: {args.apply_from_report}")
            sys.exit(1)

        try:
            result = apply_improvements_from_report(
                pptx_path=str(pptx_path),
                report_path=str(report_path),
                threshold=args.threshold,
                auto_apply=args.auto_apply,
                improvement_scope=args.improvement_scope,
            )

            # Display summary
            print()
            print("=" * 80)
            print("IMPROVEMENTS APPLIED FROM REPORT")
            print("=" * 80)
            print(f"✓ Improved presentation saved to: {result.get('improved_pptx_path')}")
            print(f"  - Slides improved: {result.get('improvements_applied', 0)}")
            print(f"  - Improvements rejected: {result.get('improvements_rejected', 0)}")
            print(f"  - Slides skipped: {result.get('improvements_skipped', 0)}")
            print(f"  - Errors: {result.get('improvement_errors', 0)}")
            print()
            print(f"Token Usage:")
            print(f"  - Input:  {result.get('total_input_tokens', 0):,}")
            print(f"  - Output: {result.get('total_output_tokens', 0):,}")
            print(f"  - Total:  {result.get('total_tokens', 0):,}")
            print()

            sys.exit(0)

        except Exception as e:
            logger.error(f"Failed to apply improvements from report: {e}", exc_info=args.verbose)
            print(f"\nERROR: {e}", file=sys.stderr)
            sys.exit(1)

    # Run the evaluation workflow
    try:
        final_state = run_evaluation(
            pptx_path=str(pptx_path),
            output_path=args.output,
            apply_feedback=args.apply_feedback,
            threshold=args.threshold,
            auto_apply=args.auto_apply,
            improvement_scope=args.improvement_scope,
        )

        # Display summary
        print()
        print("=" * 80)
        print("EVALUATION COMPLETE")
        print("=" * 80)
        print(f"✓ Evaluated {len(final_state.get('slides', []))} slides")
        print(f"✓ Report saved to: {final_state.get('report_file_path')}")

        # Show improvement summary if improvements were applied
        if final_state.get('improved_pptx_path'):
            print(f"✓ Improved presentation saved to: {final_state.get('improved_pptx_path')}")
            print(f"  - Slides improved: {final_state.get('improvements_applied', 0)}")
            print(f"  - Improvements rejected: {final_state.get('improvements_rejected', 0)}")
            print(f"  - Slides skipped: {final_state.get('improvements_skipped', 0)}")

        print()

        # Show a quick summary of scores
        print("Score Summary:")
        print("-" * 40)

        # Presentation-level score
        presentation_eval = final_state.get("presentation_evaluation")
        if presentation_eval:
            print(f"Overall Presentation: {presentation_eval.average_presentation_score:.1f}/10")

        # Per-slide averages
        evaluations = final_state.get("slide_evaluations", {})
        if evaluations:
            content_scores = [e.average_slide_score for e in evaluations.values() if e.average_slide_score]
            notes_scores = [e.average_notes_score for e in evaluations.values() if e.average_notes_score]

            if content_scores:
                avg_content = sum(content_scores) / len(content_scores)
                print(f"Average Slide Content: {avg_content:.1f}/10")

            if notes_scores:
                avg_notes = sum(notes_scores) / len(notes_scores)
                print(f"Average Speaker Notes: {avg_notes:.1f}/10")

        print()

        sys.exit(0)

    except KeyboardInterrupt:
        print("\n\nEvaluation interrupted by user.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=args.verbose)
        print(f"\nERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
