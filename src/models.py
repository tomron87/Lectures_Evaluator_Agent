"""
Data models for the lecture evaluation system.

This module defines the core data structures used throughout the multi-agent workflow:
- Slide: Represents a single slide with its content and notes
- SlideEvaluation: Contains evaluation scores and feedback for a slide
- PresentationEvaluation: Contains evaluation scores and feedback for the entire presentation
- EvaluationState: The shared state passed between LangGraph agents
"""

from typing import Dict, List, Optional, TypedDict
from pydantic import BaseModel, Field


class Slide(BaseModel):
    """Represents a single PowerPoint slide with its content and speaker notes."""

    index: int = Field(..., description="Zero-based index of the slide in the presentation")
    title: Optional[str] = Field(None, description="Title of the slide, if present")
    body_text: str = Field("", description="All visible text content from the slide")
    notes_text: str = Field("", description="Speaker notes attached to the slide")

    class Config:
        frozen = False


class SlideContentScores(BaseModel):
    """KPI scores for slide content (1-10 scale)."""

    clarity_conciseness: int = Field(..., ge=1, le=10, description="Clarity and conciseness of text")
    structure_logical_flow: int = Field(..., ge=1, le=10, description="Logical structure and flow")
    focus_relevance: int = Field(..., ge=1, le=10, description="Focus and relevance to objectives")
    pedagogical_effectiveness: int = Field(..., ge=1, le=10, description="Pedagogical effectiveness")
    cognitive_load: int = Field(..., ge=1, le=10, description="Appropriate cognitive load")


class NotesScores(BaseModel):
    """KPI scores for speaker notes (1-10 scale)."""

    oral_clarity: int = Field(..., ge=1, le=10, description="Clarity when spoken aloud")
    alignment_with_slide: int = Field(..., ge=1, le=10, description="Alignment with slide content")
    engagement_relatability: int = Field(..., ge=1, le=10, description="Engagement and relatability")
    depth_accuracy: int = Field(..., ge=1, le=10, description="Depth and accuracy of explanations")
    pacing_timing: int = Field(..., ge=1, le=10, description="Appropriate pacing and timing")


class PresentationScores(BaseModel):
    """KPI scores for overall presentation quality (1-10 scale)."""

    overall_coherence_flow: int = Field(..., ge=1, le=10, description="Overall coherence and flow")
    progressive_complexity: int = Field(..., ge=1, le=10, description="Progressive complexity")
    learning_objectives_alignment: int = Field(..., ge=1, le=10, description="Learning objectives alignment")
    content_balance: int = Field(..., ge=1, le=10, description="Content balance")
    narrative_arc: int = Field(..., ge=1, le=10, description="Narrative arc")
    consistency: int = Field(..., ge=1, le=10, description="Consistency")
    completeness: int = Field(..., ge=1, le=10, description="Completeness")
    engagement_trajectory: int = Field(..., ge=1, le=10, description="Engagement trajectory")


class SlideEvaluation(BaseModel):
    """Complete evaluation result for a single slide."""

    slide_index: int = Field(..., description="Index of the evaluated slide")
    slide_scores: Optional[SlideContentScores] = Field(None, description="Scores for slide content")
    notes_scores: Optional[NotesScores] = Field(None, description="Scores for speaker notes")
    slide_feedback_md: str = Field("", description="Markdown feedback for slide content")
    notes_feedback_md: str = Field("", description="Markdown feedback for speaker notes")
    combined_summary_md: str = Field("", description="Combined summary for this slide")

    @property
    def average_slide_score(self) -> Optional[float]:
        """Calculate average score for slide content."""
        if not self.slide_scores:
            return None
        scores = [
            self.slide_scores.clarity_conciseness,
            self.slide_scores.structure_logical_flow,
            self.slide_scores.focus_relevance,
            self.slide_scores.pedagogical_effectiveness,
            self.slide_scores.cognitive_load,
        ]
        return sum(scores) / len(scores)

    @property
    def average_notes_score(self) -> Optional[float]:
        """Calculate average score for speaker notes."""
        if not self.notes_scores:
            return None
        scores = [
            self.notes_scores.oral_clarity,
            self.notes_scores.alignment_with_slide,
            self.notes_scores.engagement_relatability,
            self.notes_scores.depth_accuracy,
            self.notes_scores.pacing_timing,
        ]
        return sum(scores) / len(scores)


class PresentationEvaluation(BaseModel):
    """Complete evaluation result for the entire presentation."""

    presentation_scores: PresentationScores = Field(..., description="Scores for presentation quality")
    presentation_feedback_md: str = Field("", description="Markdown feedback for the presentation")
    strengths_md: str = Field("", description="Key strengths of the presentation")
    weaknesses_md: str = Field("", description="Areas for improvement")
    recommendations_md: str = Field("", description="Global recommendations")

    @property
    def average_presentation_score(self) -> float:
        """Calculate average score for the presentation."""
        scores = [
            self.presentation_scores.overall_coherence_flow,
            self.presentation_scores.progressive_complexity,
            self.presentation_scores.learning_objectives_alignment,
            self.presentation_scores.content_balance,
            self.presentation_scores.narrative_arc,
            self.presentation_scores.consistency,
            self.presentation_scores.completeness,
            self.presentation_scores.engagement_trajectory,
        ]
        return sum(scores) / len(scores)


class SlideImprovement(BaseModel):
    """Improved content for a single slide based on evaluation feedback."""

    improved_title: Optional[str] = Field(None, description="Improved slide title")
    improved_body: Optional[str] = Field(None, description="Improved slide body text")
    improved_notes: Optional[str] = Field(None, description="Improved speaker notes")
    improvement_summary: str = Field("", description="Summary of improvements made")


class EvaluationState(TypedDict, total=False):
    """
    Shared state for the LangGraph workflow.

    This state is passed between agents and accumulates data throughout the evaluation process.
    """

    # Input
    pptx_path: str
    output_path: Optional[str]

    # Extracted data
    slides: List[Slide]

    # KPI definitions
    kpi_definitions: Dict[str, Dict[str, str]]  # category -> {kpi_name: description}

    # Evaluation results
    slide_evaluations: Dict[int, SlideEvaluation]  # slide_index -> evaluation
    presentation_evaluation: Optional[PresentationEvaluation]  # overall presentation evaluation

    # Final outputs
    overall_summary: Optional[str]
    report_markdown: Optional[str]
    report_file_path: Optional[str]

    # Token usage tracking
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int

    # LLM Configuration
    llm_provider: Optional[str]  # 'openai' or 'ollama'
    llm_model: Optional[str]  # Model name used for evaluation

    # Metadata
    error: Optional[str]
