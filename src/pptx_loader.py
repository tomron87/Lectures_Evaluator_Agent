"""
PowerPoint file loader for extracting slide content and speaker notes.

This module handles the parsing of .pptx files using python-pptx library,
extracting both visible slide text and speaker notes for each slide.
"""

import logging
from pathlib import Path
from typing import List

from pptx import Presentation
from pptx.util import Inches

from .models import Slide

logger = logging.getLogger(__name__)


class PPTXLoader:
    """Loads and parses PowerPoint files to extract slide content and notes."""

    def __init__(self, pptx_path: str):
        """
        Initialize the PPTX loader.

        Args:
            pptx_path: Path to the .pptx file to load

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file is not a valid .pptx file
        """
        self.pptx_path = Path(pptx_path)

        if not self.pptx_path.exists():
            raise FileNotFoundError(f"PPTX file not found: {pptx_path}")

        if self.pptx_path.suffix.lower() not in [".pptx", ".ppt"]:
            raise ValueError(f"File must be a PowerPoint file (.pptx): {pptx_path}")

        try:
            self.presentation = Presentation(str(self.pptx_path))
            logger.info(f"Loaded presentation: {pptx_path}")
        except Exception as e:
            raise ValueError(f"Failed to load PowerPoint file: {e}")

    def extract_slides(self) -> List[Slide]:
        """
        Extract all slides with their content and notes.

        Returns:
            List of Slide objects containing text content and speaker notes

        Note:
            - Handles UTF-8 and multilingual text (Hebrew, English, etc.)
            - Extracts text from all text boxes and shapes
            - Preserves slide order (0-indexed)
        """
        slides = []

        for index, pptx_slide in enumerate(self.presentation.slides):
            logger.debug(f"Processing slide {index + 1}/{len(self.presentation.slides)}")

            # Extract slide title
            title = self._extract_title(pptx_slide)

            # Extract all visible text from the slide
            body_text = self._extract_body_text(pptx_slide)

            # Extract speaker notes
            notes_text = self._extract_notes(pptx_slide)

            slide = Slide(
                index=index,
                title=title,
                body_text=body_text,
                notes_text=notes_text,
            )

            slides.append(slide)
            logger.debug(
                f"Slide {index}: title='{title}', "
                f"body={len(body_text)} chars, notes={len(notes_text)} chars"
            )

        logger.info(f"Extracted {len(slides)} slides from presentation")
        return slides

    def _extract_title(self, pptx_slide) -> str | None:
        """
        Extract the title from a slide.

        Args:
            pptx_slide: python-pptx Slide object

        Returns:
            Title text or None if no title exists
        """
        try:
            if pptx_slide.shapes.title and pptx_slide.shapes.title.has_text_frame:
                title = pptx_slide.shapes.title.text.strip()
                return title if title else None
        except Exception as e:
            logger.debug(f"Could not extract title: {e}")

        return None

    def _extract_body_text(self, pptx_slide) -> str:
        """
        Extract all visible text content from a slide.

        This includes text from all text boxes, bullet points, and other shapes.

        Args:
            pptx_slide: python-pptx Slide object

        Returns:
            Combined text content from all shapes on the slide
        """
        text_parts = []

        for shape in pptx_slide.shapes:
            # Skip the title since we extract it separately
            if shape == pptx_slide.shapes.title:
                continue

            # Extract text from shapes with text frames
            if hasattr(shape, "text_frame") and shape.has_text_frame:
                shape_text = self._extract_text_from_frame(shape.text_frame)
                if shape_text:
                    text_parts.append(shape_text)

            # Extract text from tables
            elif hasattr(shape, "table"):
                table_text = self._extract_text_from_table(shape.table)
                if table_text:
                    text_parts.append(table_text)

        # Join all text parts with double newlines for readability
        body_text = "\n\n".join(text_parts).strip()
        return body_text

    def _extract_text_from_frame(self, text_frame) -> str:
        """
        Extract text from a text frame, preserving paragraph structure.

        Args:
            text_frame: python-pptx TextFrame object

        Returns:
            Text content from the frame
        """
        paragraphs = []

        for paragraph in text_frame.paragraphs:
            para_text = "".join(run.text for run in paragraph.runs).strip()
            if para_text:
                paragraphs.append(para_text)

        return "\n".join(paragraphs)

    def _extract_text_from_table(self, table) -> str:
        """
        Extract text from a table shape.

        Args:
            table: python-pptx Table object

        Returns:
            Text content from table cells
        """
        rows_text = []

        for row in table.rows:
            cells_text = []
            for cell in row.cells:
                if cell.text_frame:
                    cell_text = cell.text.strip()
                    if cell_text:
                        cells_text.append(cell_text)

            if cells_text:
                rows_text.append(" | ".join(cells_text))

        return "\n".join(rows_text)

    def _extract_notes(self, pptx_slide) -> str:
        """
        Extract speaker notes from a slide.

        Args:
            pptx_slide: python-pptx Slide object

        Returns:
            Speaker notes text, or empty string if no notes exist
        """
        try:
            if pptx_slide.has_notes_slide:
                notes_slide = pptx_slide.notes_slide
                if notes_slide.notes_text_frame:
                    notes_text = notes_slide.notes_text_frame.text.strip()
                    return notes_text
        except Exception as e:
            logger.debug(f"Could not extract notes: {e}")

        return ""

    @property
    def slide_count(self) -> int:
        """Get the total number of slides in the presentation."""
        return len(self.presentation.slides)
