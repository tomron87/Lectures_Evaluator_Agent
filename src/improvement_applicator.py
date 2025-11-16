"""
Improvement Applicator - Applies LLM-generated improvements to slides with user approval.

This module handles:
- Filtering slides based on score thresholds
- Generating improvements using LLM
- Interactive approval workflow
- Applying approved changes to PPTX files
"""

import logging
import sys
from typing import Any, Dict, List, Optional, Tuple

from .llm_client import LLMClient
from .models import Slide, SlideEvaluation, SlideImprovement
from .pptx_editor import PPTXEditor

logger = logging.getLogger(__name__)


class ImprovementApplicator:
    """Handles the process of improving slides based on evaluation feedback."""

    def __init__(
        self,
        pptx_path: str,
        slides: List[Slide],
        evaluations: Dict[int, SlideEvaluation],
        threshold: float = 7.0,
        auto_apply: bool = False,
        improvement_scope: str = "both",
        state: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[Any] = None,
    ):
        """
        Initialize the improvement applicator.

        Args:
            pptx_path: Path to the PowerPoint file
            slides: List of slide objects
            evaluations: Dictionary of slide evaluations
            threshold: Score threshold (slides below this will be improved)
            auto_apply: If True, auto-accept all improvements. If False, ask for approval.
            improvement_scope: What to improve - 'both', 'content', or 'notes'
            state: Optional state dictionary for token tracking
            progress_callback: Optional callback function for progress reporting
        """
        self.pptx_path = pptx_path
        self.slides = slides
        self.evaluations = evaluations
        self.threshold = threshold
        self.auto_apply = auto_apply
        self.improvement_scope = improvement_scope
        self.state = state
        self.progress_callback = progress_callback

        self.llm_client = LLMClient(state=state)
        self.pptx_editor = PPTXEditor(pptx_path)

        self.improvements_applied = 0
        self.improvements_rejected = 0
        self.improvements_skipped = 0
        self.errors = 0

    def should_improve_slide(self, evaluation: SlideEvaluation) -> Tuple[bool, bool]:
        """
        Determine if a slide should be improved based on threshold and scope.

        Args:
            evaluation: Slide evaluation object

        Returns:
            Tuple of (improve_content, improve_notes)
        """
        improve_content = False
        improve_notes = False

        # Check content if scope allows
        if self.improvement_scope in ["both", "content"]:
            if evaluation.average_slide_score is not None:
                if evaluation.average_slide_score < self.threshold:
                    improve_content = True

        # Check notes if scope allows
        if self.improvement_scope in ["both", "notes"]:
            if evaluation.average_notes_score is not None:
                if evaluation.average_notes_score < self.threshold:
                    improve_notes = True

        return improve_content, improve_notes

    def preview_improvement(
        self,
        slide: Slide,
        improvement: SlideImprovement,
        improve_content: bool,
        improve_notes: bool,
    ) -> str:
        """
        Display a preview of proposed improvements.

        Args:
            slide: Original slide
            improvement: Proposed improvements
            improve_content: Whether content is being improved
            improve_notes: Whether notes are being improved

        Returns:
            User's choice: 'accept', 'reject', or 'skip'
        """
        print("\n" + "=" * 80)
        print(f"SLIDE {slide.index + 1}: {slide.title or 'Untitled'}")
        print("=" * 80)

        if improve_content:
            print("\n--- SLIDE CONTENT ---")
            print("\nCURRENT TITLE:")
            print(f"  {slide.title or '(No title)'}")

            if improvement.improved_title:
                print("\nPROPOSED TITLE:")
                print(f"  {improvement.improved_title}")
            else:
                print("\nPROPOSED TITLE: (No changes)")

            print("\nCURRENT BODY:")
            for line in (slide.body_text or "(No content)").split('\n')[:10]:
                print(f"  {line}")

            if improvement.improved_body:
                print("\nPROPOSED BODY:")
                for line in improvement.improved_body.split('\n')[:10]:
                    print(f"  {line}")
            else:
                print("\nPROPOSED BODY: (No changes)")

        if improve_notes:
            print("\n--- SPEAKER NOTES ---")
            print("\nCURRENT NOTES:")
            current_notes = slide.notes_text or "(No notes)"
            for line in current_notes.split('\n')[:5]:
                print(f"  {line}")

            if improvement.improved_notes:
                print("\nPROPOSED NOTES:")
                for line in improvement.improved_notes.split('\n')[:5]:
                    print(f"  {line}")
            else:
                print("\nPROPOSED NOTES: (No changes)")

        print("\n--- IMPROVEMENT SUMMARY ---")
        print(f"{improvement.improvement_summary}")

        print("\n" + "=" * 80)

        # Get user input
        while True:
            choice = input("\n[A]ccept / [R]eject / [S]kip this slide? ").strip().lower()
            if choice in ['a', 'accept']:
                return 'accept'
            elif choice in ['r', 'reject']:
                return 'reject'
            elif choice in ['s', 'skip']:
                return 'skip'
            else:
                print("Invalid choice. Please enter A, R, or S.")

    def apply_improvement(
        self,
        slide: Slide,
        improvement: SlideImprovement,
        improve_content: bool,
        improve_notes: bool,
    ) -> bool:
        """
        Apply approved improvements to the slide.

        Args:
            slide: Slide to improve
            improvement: Improvements to apply
            improve_content: Whether to improve content
            improve_notes: Whether to improve notes

        Returns:
            True if at least one improvement was applied successfully, False if all failed
        """
        try:
            content_success = True
            notes_success = True

            # Apply content improvements
            if improve_content:
                content_success = self.pptx_editor.update_slide_content(
                    slide_index=slide.index,
                    new_title=improvement.improved_title if improvement.improved_title else slide.title,
                    new_body=improvement.improved_body if improvement.improved_body else slide.body_text,
                )
                if not content_success:
                    logger.warning(f"Failed to update content for slide {slide.index + 1}")

            # Apply notes improvements
            if improve_notes and improvement.improved_notes:
                notes_success = self.pptx_editor.update_slide_notes(
                    slide_index=slide.index,
                    new_notes=improvement.improved_notes,
                )
                if not notes_success:
                    logger.warning(f"Failed to update notes for slide {slide.index + 1} (slide may not support notes)")

            # Determine success based on what we tried to do
            # Case 1: Both content and notes - at least one must succeed
            if improve_content and improve_notes:
                if content_success or notes_success:
                    return True  # At least one succeeded
                else:
                    return False  # Both failed

            # Case 2: Content only - content must succeed
            elif improve_content:
                return content_success

            # Case 3: Notes only
            elif improve_notes:
                # If notes failed, it's likely because the slide doesn't support notes (title slides, etc.)
                # In this case, we log a warning but don't count it as a critical error
                # The slide will be counted as "skipped" rather than "failed"
                if not notes_success:
                    logger.info(f"  Slide {slide.index + 1} does not support speaker notes - skipping")
                    if self.progress_callback:
                        self.progress_callback(f"  ⚠️ Slide {slide.index + 1} does not support speaker notes")
                return notes_success

            # Case 4: Nothing to improve (shouldn't happen)
            return True

        except Exception as e:
            logger.error(f"Error applying improvements to slide {slide.index + 1}: {e}", exc_info=True)
            return False

    def process_slides(self) -> str:
        """
        Process all slides that need improvement.

        Returns:
            Path to the improved PPTX file
        """
        logger.info(f"Starting improvement process (threshold: {self.threshold}, auto-apply: {self.auto_apply})")

        # Count slides that need improvement
        slides_to_improve = 0
        for slide in self.slides:
            evaluation = self.evaluations.get(slide.index)
            if evaluation:
                improve_content, improve_notes = self.should_improve_slide(evaluation)
                if improve_content or improve_notes:
                    slides_to_improve += 1

        if self.progress_callback:
            self.progress_callback(f"📊 Found {slides_to_improve} slides that need improvement (threshold: {self.threshold})")

        logger.info(f"Found {slides_to_improve} slides to improve out of {len(self.slides)} total slides")

        for slide in self.slides:
            evaluation = self.evaluations.get(slide.index)
            if not evaluation:
                logger.debug(f"Skipping slide {slide.index + 1} - no evaluation found")
                continue

            # Check if slide needs improvement
            improve_content, improve_notes = self.should_improve_slide(evaluation)

            if not improve_content and not improve_notes:
                logger.debug(f"Skipping slide {slide.index + 1} - scores above threshold")
                if self.progress_callback:
                    content_score = f"{evaluation.average_slide_score:.1f}" if evaluation.average_slide_score is not None else "N/A"
                    notes_score = f"{evaluation.average_notes_score:.1f}" if evaluation.average_notes_score is not None else "N/A"
                    self.progress_callback(f"⏭️ Skipping slide {slide.index + 1}: {slide.title or 'Untitled'} (scores: {content_score}/{notes_score}) - above threshold")
                continue

            logger.info(f"Processing slide {slide.index + 1}: {slide.title or 'Untitled'}")
            content_score_log = f"{evaluation.average_slide_score:.1f}" if evaluation.average_slide_score is not None else "N/A"
            notes_score_log = f"{evaluation.average_notes_score:.1f}" if evaluation.average_notes_score is not None else "N/A"
            logger.info(f"  Content score: {content_score_log}, Notes score: {notes_score_log}")

            # Report progress to web interface
            if self.progress_callback:
                content_score = f"{evaluation.average_slide_score:.1f}" if evaluation.average_slide_score is not None else "N/A"
                notes_score = f"{evaluation.average_notes_score:.1f}" if evaluation.average_notes_score is not None else "N/A"
                self.progress_callback(f"🔧 Processing slide {slide.index + 1}: {slide.title or 'Untitled'} (scores: {content_score}/{notes_score})")

            try:
                # Track tokens before this slide
                tokens_before = self.state.get('total_tokens', 0) if self.state else 0

                # Generate improvements using LLM
                logger.info(f"  Generating improvements for slide {slide.index + 1}...")
                if self.progress_callback:
                    self.progress_callback(f"  ✍️ Generating improvements...")
                improvement = self.llm_client.improve_slide(
                    slide=slide,
                    content_feedback=evaluation.slide_feedback_md,
                    notes_feedback=evaluation.notes_feedback_md,
                    content_scores=evaluation.slide_scores,
                    notes_scores=evaluation.notes_scores,
                )

                # Log tokens used for this slide
                tokens_after = self.state.get('total_tokens', 0) if self.state else 0
                tokens_used = tokens_after - tokens_before
                if tokens_used > 0:
                    logger.info(f"  Tokens used for this slide: {tokens_used:,}")

                # Get approval (or auto-approve)
                if self.auto_apply:
                    choice = 'accept'
                    logger.info(f"  Auto-accepting improvements for slide {slide.index + 1}")
                else:
                    choice = self.preview_improvement(slide, improvement, improve_content, improve_notes)

                # Apply based on choice
                if choice == 'accept':
                    if self.apply_improvement(slide, improvement, improve_content, improve_notes):
                        self.improvements_applied += 1
                        logger.info(f"  Applied improvements to slide {slide.index + 1}")
                        if self.progress_callback:
                            self.progress_callback(f"  ✅ Applied improvements to slide {slide.index + 1}")
                    else:
                        self.errors += 1
                        logger.error(f"  Failed to apply improvements to slide {slide.index + 1}")
                        if self.progress_callback:
                            self.progress_callback(f"  ❌ Failed to apply improvements to slide {slide.index + 1}")
                elif choice == 'reject':
                    self.improvements_rejected += 1
                    logger.info(f"  Rejected improvements for slide {slide.index + 1}")
                elif choice == 'skip':
                    self.improvements_skipped += 1
                    logger.info(f"  Skipped slide {slide.index + 1}")

            except Exception as e:
                self.errors += 1
                logger.error(f"Error processing slide {slide.index + 1}: {e}", exc_info=True)
                logger.info(f"  Continuing with next slide...")

        # Save the improved presentation
        output_path = self.pptx_editor.save()

        # Print summary
        logger.info("\n" + "=" * 80)
        logger.info("IMPROVEMENT SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Slides improved: {self.improvements_applied}")
        logger.info(f"Improvements rejected: {self.improvements_rejected}")
        logger.info(f"Slides skipped: {self.improvements_skipped}")
        logger.info(f"Errors: {self.errors}")
        logger.info(f"Output saved to: {output_path}")
        logger.info("=" * 80)

        return output_path
