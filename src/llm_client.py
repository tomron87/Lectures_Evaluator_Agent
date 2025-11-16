"""
LLM client for evaluation tasks supporting both OpenAI and Ollama.

This module provides a unified wrapper for:
- OpenAI API (cloud-based)
- Ollama API (local LLM)

Both providers use structured JSON responses via Pydantic models.
"""

import json
import logging
import os
import time
from typing import Any, Dict, Optional

from openai import OpenAI
from pydantic import BaseModel

from .kpi_definitions import (
    SCORING_GUIDELINES,
    format_kpis_for_prompt,
    get_slide_content_kpis,
    get_speaker_notes_kpis,
    get_presentation_kpis,
)
from .models import NotesScores, Slide, SlideContentScores, PresentationScores, SlideImprovement
from .ollama_helper import OllamaHelper

logger = logging.getLogger(__name__)


class SlideContentEvaluation(BaseModel):
    """Structured response for slide content evaluation."""

    scores: SlideContentScores
    feedback: str  # Markdown formatted feedback


class NotesEvaluation(BaseModel):
    """Structured response for speaker notes evaluation."""

    scores: NotesScores
    feedback: str  # Markdown formatted feedback


class PresentationEvaluationResponse(BaseModel):
    """Structured response for overall presentation evaluation."""

    scores: PresentationScores
    feedback: str  # Markdown formatted overall feedback
    strengths: str  # Markdown formatted strengths
    weaknesses: str  # Markdown formatted weaknesses
    recommendations: str  # Markdown formatted global recommendations


class LectureSummary(BaseModel):
    """Structured response for overall lecture summary."""

    summary: str  # Markdown formatted overall summary
    strengths: str  # Markdown formatted strengths
    weaknesses: str  # Markdown formatted weaknesses
    recommendations: str  # Markdown formatted global recommendations


class LLMClient:
    """Client for interacting with LLM APIs (OpenAI or Ollama) for lecture evaluation tasks."""

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        state: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the LLM client.

        Args:
            provider: LLM provider ('openai' or 'ollama', defaults to LLM_PROVIDER env var or 'openai')
            api_key: API key for OpenAI (defaults to OPENAI_API_KEY env var, not needed for Ollama)
            model: Model name (defaults to OPENAI_MODEL or OLLAMA_MODEL env var based on provider)
            max_retries: Maximum number of retry attempts on failure
            retry_delay: Delay in seconds between retries
            state: Optional EvaluationState dictionary for tracking token usage

        Raises:
            ValueError: If configuration is invalid
            Exception: If Ollama setup fails
        """
        # Store state reference for token tracking
        self.state = state

        # Determine provider
        self.provider = (provider or os.environ.get("LLM_PROVIDER", "openai")).lower()

        if self.provider not in ["openai", "ollama"]:
            raise ValueError(
                f"Invalid LLM provider: {self.provider}. Must be 'openai' or 'ollama'."
            )

        self.max_retries = max_retries
        self.retry_delay = retry_delay

        # Initialize based on provider
        if self.provider == "openai":
            self._init_openai(api_key, model)
        else:  # ollama
            self._init_ollama(model)

        logger.info(f"Initialized LLM client: provider={self.provider}, model={self.model}")

    def _init_openai(self, api_key: Optional[str], model: Optional[str]):
        """Initialize OpenAI client."""
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not found. Set OPENAI_API_KEY environment variable "
                "or pass api_key parameter."
            )

        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        self.client = OpenAI(api_key=self.api_key)
        logger.info(f"Using OpenAI with model: {self.model}")

    def _init_ollama(self, model: Optional[str]):
        """Initialize Ollama client."""
        # Initialize Ollama helper
        self.ollama_helper = OllamaHelper(model=model)
        self.model = self.ollama_helper.model

        # Validate Ollama setup
        logger.info("Validating Ollama setup...")
        is_valid, error_msg = self.ollama_helper.validate_setup()

        if not is_valid:
            raise Exception(f"Ollama setup failed:\n{error_msg}")

        # Create OpenAI client pointing to Ollama's OpenAI-compatible API
        base_url = self.ollama_helper.get_api_base_url()
        self.client = OpenAI(
            base_url=base_url,
            api_key="ollama",  # Ollama doesn't need a real API key, but OpenAI client requires one
        )
        logger.info(f"Using Ollama with model: {self.model} at {base_url}")

    def evaluate_slide_content(self, slide: Slide) -> SlideContentEvaluation:
        """
        Evaluate the content of a slide using the OpenAI API.

        Args:
            slide: Slide object containing title and body text

        Returns:
            SlideContentEvaluation with scores and feedback

        Raises:
            Exception: If evaluation fails after all retries
        """
        kpis = get_slide_content_kpis()
        kpi_text = format_kpis_for_prompt(kpis)

        system_prompt = f"""You are an expert in educational content evaluation, specializing in assessing lecture slides for clarity, pedagogical effectiveness, and learning impact.

Your task is to evaluate slide content based on the following KPIs (Key Performance Indicators), each rated on a 1-10 scale:

{kpi_text}

{SCORING_GUIDELINES}

Provide your evaluation as a JSON object with:
1. "scores": An object with integer scores (1-10) for each KPI
2. "feedback": A markdown-formatted string with specific, actionable feedback

Be critical but constructive. Focus on specific improvements rather than general praise."""

        slide_content = self._format_slide_for_evaluation(slide)

        user_prompt = f"""Please evaluate the following slide content:

**Slide {slide.index + 1}**
{slide_content}

Provide scores for all KPIs and specific feedback on how to improve this slide."""

        response = self._call_api_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=SlideContentEvaluation,
        )

        logger.info(f"Evaluated slide {slide.index} content")
        return response

    def evaluate_notes(self, slide: Slide) -> NotesEvaluation:
        """
        Evaluate the speaker notes of a slide using the OpenAI API.

        Args:
            slide: Slide object containing notes and slide context

        Returns:
            NotesEvaluation with scores and feedback

        Raises:
            Exception: If evaluation fails after all retries
        """
        kpis = get_speaker_notes_kpis()
        kpi_text = format_kpis_for_prompt(kpis)

        system_prompt = f"""You are an expert in educational delivery and presentation skills, specializing in evaluating speaker notes and oral presentation scripts.

Your task is to evaluate speaker notes based on the following KPIs, each rated on a 1-10 scale:

{kpi_text}

{SCORING_GUIDELINES}

Provide your evaluation as a JSON object with:
1. "scores": An object with integer scores (1-10) for each KPI
2. "feedback": A markdown-formatted string with specific, actionable feedback

Consider how the notes work in conjunction with the slide content. Be critical but constructive."""

        slide_content = self._format_slide_for_evaluation(slide)

        user_prompt = f"""Please evaluate the speaker notes for the following slide:

**Slide {slide.index + 1}**
{slide_content}

**Speaker Notes:**
{slide.notes_text if slide.notes_text else "(No speaker notes provided)"}

Provide scores for all KPIs and specific feedback on how to improve these speaker notes."""

        response = self._call_api_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=NotesEvaluation,
        )

        logger.info(f"Evaluated slide {slide.index} notes")
        return response

    def evaluate_presentation(
        self, slides: list[Slide], evaluations: Dict[int, Any]
    ) -> PresentationEvaluationResponse:
        """
        Evaluate the overall presentation quality using the OpenAI API.

        Args:
            slides: List of all slides in the presentation
            evaluations: Dictionary of slide index to SlideEvaluation objects

        Returns:
            PresentationEvaluationResponse with scores and comprehensive feedback
        """
        kpis = get_presentation_kpis()
        kpi_text = format_kpis_for_prompt(kpis)

        system_prompt = f"""You are an expert educational consultant specializing in evaluating lecture presentations holistically.

Your task is to evaluate the ENTIRE PRESENTATION as a cohesive whole based on the following KPIs, each rated on a 1-10 scale:

{kpi_text}

{SCORING_GUIDELINES}

Consider how the presentation works as a unified learning experience. Evaluate the flow between slides, the overall pedagogical approach, and the presentation's effectiveness in achieving its educational goals.

Provide your evaluation as a JSON object with:
1. "scores": An object with integer scores (1-10) for each KPI
2. "feedback": A markdown-formatted string with overall assessment
3. "strengths": A markdown-formatted string highlighting what works well across the presentation
4. "weaknesses": A markdown-formatted string identifying areas for improvement
5. "recommendations": A markdown-formatted string with specific, actionable global recommendations

Be thorough, critical, and constructive. Focus on the big picture and cross-slide patterns."""

        # Format evaluation data for the prompt
        eval_summary = self._format_evaluations_for_summary(slides, evaluations)

        # Get a high-level overview of the presentation
        presentation_overview = self._format_presentation_overview(slides)

        user_prompt = f"""Please evaluate this presentation as a whole:

## Presentation Overview
{presentation_overview}

## Per-Slide Evaluation Summary
{eval_summary}

Total slides: {len(slides)}

Provide comprehensive scores for all presentation-level KPIs, overall feedback, strengths, weaknesses, and global recommendations for improving the entire presentation."""

        response = self._call_api_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=PresentationEvaluationResponse,
        )

        logger.info("Evaluated overall presentation")
        return response

    def generate_lecture_summary(
        self, slides: list[Slide], evaluations: Dict[int, Any]
    ) -> LectureSummary:
        """
        Generate an overall summary of the lecture based on all slide evaluations.

        Args:
            slides: List of all slides in the presentation
            evaluations: Dictionary of slide index to SlideEvaluation objects

        Returns:
            LectureSummary with overall assessment and recommendations
        """
        system_prompt = """You are an expert educational consultant specializing in lecture design and delivery.

Your task is to provide an overall summary of a lecture based on individual slide evaluations. Consider:
- Overall trends and patterns across slides
- Strengths that appear consistently
- Weaknesses that need addressing
- Global recommendations that apply to the entire lecture

Provide your summary as a JSON object with:
1. "summary": Overall assessment in markdown
2. "strengths": Key strengths in markdown (bullet points)
3. "weaknesses": Key weaknesses in markdown (bullet points)
4. "recommendations": Global recommendations in markdown (bullet points)

Be specific, actionable, and prioritize the most impactful improvements."""

        # Format evaluation data for the prompt
        eval_summary = self._format_evaluations_for_summary(slides, evaluations)

        user_prompt = f"""Based on the following slide-by-slide evaluations, provide an overall summary of this lecture:

{eval_summary}

Total slides: {len(slides)}

Provide a comprehensive overall assessment with strengths, weaknesses, and global recommendations."""

        response = self._call_api_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LectureSummary,
        )

        logger.info("Generated lecture summary")
        return response

    def _format_slide_for_evaluation(self, slide: Slide) -> str:
        """Format a slide's content for inclusion in prompts."""
        parts = []

        if slide.title:
            parts.append(f"**Title:** {slide.title}")

        if slide.body_text:
            parts.append(f"**Content:**\n{slide.body_text}")
        else:
            parts.append("**Content:** (No visible text)")

        return "\n\n".join(parts)

    def _format_evaluations_for_summary(
        self, slides: list[Slide], evaluations: Dict[int, Any]
    ) -> str:
        """Format evaluation data for the summary prompt."""
        summary_parts = []

        for slide in slides:
            eval_data = evaluations.get(slide.index)
            if not eval_data:
                continue

            avg_slide = eval_data.average_slide_score
            avg_notes = eval_data.average_notes_score

            summary_parts.append(f"**Slide {slide.index + 1}:** {slide.title or 'Untitled'}")
            summary_parts.append(f"  - Avg Content Score: {avg_slide:.1f}/10")
            summary_parts.append(f"  - Avg Notes Score: {avg_notes:.1f}/10")

        return "\n".join(summary_parts)

    def _format_presentation_overview(self, slides: list[Slide]) -> str:
        """Format a high-level overview of the presentation for evaluation."""
        overview_parts = []

        # Add slide titles as an outline
        overview_parts.append("**Slide Outline:**")
        for slide in slides:
            title = slide.title or "Untitled"
            overview_parts.append(f"{slide.index + 1}. {title}")

        overview_parts.append("")
        overview_parts.append(f"**Total Slides:** {len(slides)}")

        # Add a few sample slides for context (first, middle, last)
        if len(slides) > 0:
            overview_parts.append("")
            overview_parts.append("**Sample Slide Content:**")

            # First slide
            overview_parts.append(f"\n**Slide 1:** {slides[0].title or 'Untitled'}")
            if slides[0].body_text:
                preview = slides[0].body_text[:200] + "..." if len(slides[0].body_text) > 200 else slides[0].body_text
                overview_parts.append(preview)

            # Middle slide
            if len(slides) >= 3:
                mid_idx = len(slides) // 2
                overview_parts.append(f"\n**Slide {mid_idx + 1}:** {slides[mid_idx].title or 'Untitled'}")
                if slides[mid_idx].body_text:
                    preview = slides[mid_idx].body_text[:200] + "..." if len(slides[mid_idx].body_text) > 200 else slides[mid_idx].body_text
                    overview_parts.append(preview)

            # Last slide
            if len(slides) > 1:
                last_idx = len(slides) - 1
                overview_parts.append(f"\n**Slide {last_idx + 1}:** {slides[last_idx].title or 'Untitled'}")
                if slides[last_idx].body_text:
                    preview = slides[last_idx].body_text[:200] + "..." if len(slides[last_idx].body_text) > 200 else slides[last_idx].body_text
                    overview_parts.append(preview)

        return "\n".join(overview_parts)

    def _track_token_usage(self, completion: Any) -> None:
        """
        Track and log token usage from an API completion response.

        Args:
            completion: The API completion response object
        """
        if not hasattr(completion, "usage") or not completion.usage:
            logger.debug("No token usage information available in response")
            return

        usage = completion.usage
        input_tokens = getattr(usage, "prompt_tokens", 0)
        output_tokens = getattr(usage, "completion_tokens", 0)
        total_tokens = getattr(usage, "total_tokens", input_tokens + output_tokens)

        # Log token usage
        logger.info(
            f"Token usage - Input: {input_tokens}, Output: {output_tokens}, Total: {total_tokens}"
        )

        # Update state if available
        if self.state is not None:
            self.state["total_input_tokens"] = self.state.get("total_input_tokens", 0) + input_tokens
            self.state["total_output_tokens"] = self.state.get("total_output_tokens", 0) + output_tokens
            self.state["total_tokens"] = self.state.get("total_tokens", 0) + total_tokens

    def _call_api_with_retry(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        """
        Call LLM API with retry logic and structured output.

        Supports both OpenAI's structured output API and JSON mode for Ollama.

        Args:
            system_prompt: System message for the LLM
            user_prompt: User message for the LLM
            response_model: Pydantic model for structured response

        Returns:
            Parsed response matching response_model

        Raises:
            Exception: If all retries fail
        """
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"API call attempt {attempt + 1}/{self.max_retries}")

                if self.provider == "openai":
                    # OpenAI: Use structured output API
                    completion = self.client.beta.chat.completions.parse(
                        model=self.model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        response_format=response_model,
                        temperature=0.3,  # Lower temperature for more consistent evaluations
                    )
                    response = completion.choices[0].message.parsed

                else:  # ollama
                    # Ollama: Use JSON mode with manual parsing
                    # Add JSON schema to the prompt
                    schema = response_model.model_json_schema()
                    enhanced_prompt = (
                        f"{user_prompt}\n\n"
                        f"IMPORTANT: Respond ONLY with valid JSON matching this schema:\n"
                        f"{json.dumps(schema, indent=2)}\n\n"
                        f"Do not include any text before or after the JSON."
                    )

                    completion = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": enhanced_prompt},
                        ],
                        temperature=0.3,
                        response_format={"type": "json_object"},  # JSON mode for Ollama
                    )

                    # Parse the JSON response manually
                    json_str = completion.choices[0].message.content
                    response_data = json.loads(json_str)
                    response = response_model.model_validate(response_data)

                # Track token usage
                self._track_token_usage(completion)

                return response

            except Exception as e:
                logger.warning(f"API call failed (attempt {attempt + 1}): {e}")

                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
                else:
                    logger.error("All API retry attempts failed")
                    raise

    def improve_slide(
        self,
        slide: Slide,
        content_feedback: str,
        notes_feedback: str,
        content_scores: Optional[Any] = None,
        notes_scores: Optional[Any] = None,
    ) -> SlideImprovement:
        """
        Generate improved content for a slide based on evaluation feedback.

        Args:
            slide: Original slide object
            content_feedback: Feedback on slide content
            notes_feedback: Feedback on speaker notes
            content_scores: Optional SlideContentScores object
            notes_scores: Optional NotesScores object

        Returns:
            SlideImprovement with improved title, body, and notes

        Raises:
            Exception: If improvement generation fails after all retries
        """
        system_prompt = """You are an expert educational content editor specializing in improving lecture slides.

Your task is to improve slide content and speaker notes based on specific feedback while:
1. Preserving the ORIGINAL LANGUAGE (do not translate)
2. Maintaining the slide's core message and purpose
3. Addressing the specific feedback points
4. Keeping improvements targeted and specific (do not rewrite everything unless feedback explicitly suggests it)

Provide your improvements as a JSON object with:
- "improved_title": The improved title (or null if title doesn't need improvement)
- "improved_body": The improved body text with bullet points
- "improved_notes": The improved speaker notes
- "improvement_summary": Brief summary of what was changed and why

IMPORTANT: Preserve the original language. If the input is in Hebrew, output in Hebrew. If English, output in English."""

        slide_content = self._format_slide_for_evaluation(slide)

        # Format scores if available
        scores_info = ""
        if content_scores:
            scores_info += f"\n**Content Scores:**\n"
            scores_info += f"- Clarity & Conciseness: {content_scores.clarity_conciseness}/10\n"
            scores_info += f"- Structure & Logical Flow: {content_scores.structure_logical_flow}/10\n"
            scores_info += f"- Focus & Relevance: {content_scores.focus_relevance}/10\n"
            scores_info += f"- Pedagogical Effectiveness: {content_scores.pedagogical_effectiveness}/10\n"
            scores_info += f"- Cognitive Load: {content_scores.cognitive_load}/10\n"

        if notes_scores:
            scores_info += f"\n**Notes Scores:**\n"
            scores_info += f"- Oral Clarity: {notes_scores.oral_clarity}/10\n"
            scores_info += f"- Alignment with Slide: {notes_scores.alignment_with_slide}/10\n"
            scores_info += f"- Engagement & Relatability: {notes_scores.engagement_relatability}/10\n"
            scores_info += f"- Depth & Accuracy: {notes_scores.depth_accuracy}/10\n"
            scores_info += f"- Pacing & Timing: {notes_scores.pacing_timing}/10\n"

        user_prompt = f"""Please improve the following slide based on the feedback provided:

**Slide {slide.index + 1}**
{slide_content}

**Speaker Notes:**
{slide.notes_text if slide.notes_text else "(No speaker notes provided)"}

{scores_info}

**Feedback on Slide Content:**
{content_feedback}

**Feedback on Speaker Notes:**
{notes_feedback}

Generate improved content that addresses the feedback while preserving the original language.
If a component doesn't need improvement, you can return null for that field."""

        response = self._call_api_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=SlideImprovement,
        )

        logger.info(f"Generated improvements for slide {slide.index}")
        return response
