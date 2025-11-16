"""
PPTX Editor - Applies improvements to PowerPoint slides with RTL/Hebrew support.

This module handles the actual editing of PowerPoint files, including:
- Updating slide titles and content
- Updating speaker notes
- RTL (Right-to-Left) text direction support for Hebrew and other RTL languages
- Language detection per slide
"""

import logging
from pathlib import Path
from typing import Optional

from langdetect import detect, LangDetectException
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE

logger = logging.getLogger(__name__)

# RTL Unicode control characters
RLM = '\u200F'  # Right-to-left mark
LRM = '\u200E'  # Left-to-right mark


class PPTXEditor:
    """Editor for PowerPoint files with RTL/Hebrew language support."""

    def __init__(self, pptx_path: str):
        """
        Initialize the PPTX editor.

        Args:
            pptx_path: Path to the PowerPoint file to edit
        """
        self.pptx_path = pptx_path
        self.presentation = Presentation(pptx_path)
        logger.info(f"Loaded presentation: {pptx_path}")

    def detect_language(self, text: str) -> Optional[str]:
        """
        Detect the language of text.

        Args:
            text: Text to analyze

        Returns:
            ISO 639-1 language code (e.g., 'en', 'he', 'ar') or None if detection fails
        """
        if not text or not text.strip():
            return None

        try:
            lang = detect(text)
            return lang
        except LangDetectException:
            logger.debug(f"Could not detect language for text: {text[:50]}...")
            return None

    def is_rtl_language(self, lang_code: Optional[str]) -> bool:
        """
        Check if a language uses RTL (right-to-left) text direction.

        Args:
            lang_code: ISO 639-1 language code

        Returns:
            True if language is RTL, False otherwise
        """
        rtl_languages = ['he', 'ar', 'fa', 'ur', 'yi']  # Hebrew, Arabic, Farsi, Urdu, Yiddish
        return lang_code in rtl_languages if lang_code else False

    def add_rtl_markers(self, text: str, is_rtl: bool) -> str:
        """
        Add RTL or LTR markers to text for proper rendering.

        Args:
            text: Original text
            is_rtl: Whether text is in RTL language

        Returns:
            Text with appropriate directional markers
        """
        if not text:
            return text

        marker = RLM if is_rtl else LRM
        # Add marker at the beginning to set overall direction
        return marker + text

    def update_slide_content(
        self,
        slide_index: int,
        new_title: Optional[str] = None,
        new_body: Optional[str] = None,
    ) -> bool:
        """
        Update slide content (title and body text).

        Args:
            slide_index: Index of the slide to update
            new_title: New title text (None to keep existing)
            new_body: New body text (None to keep existing)

        Returns:
            True if update succeeded, False otherwise
        """
        try:
            slide = self.presentation.slides[slide_index]

            # Detect language from the new content
            sample_text = new_title or new_body or ""
            lang = self.detect_language(sample_text)
            is_rtl = self.is_rtl_language(lang)

            logger.debug(f"Slide {slide_index} language: {lang}, RTL: {is_rtl}")

            # Update title if provided
            if new_title is not None and slide.shapes.title:
                title_frame = slide.shapes.title.text_frame
                title_frame.clear()
                p = title_frame.paragraphs[0]

                # Add text with RTL markers
                text_with_markers = self.add_rtl_markers(new_title, is_rtl)
                p.text = text_with_markers

                # Set text direction
                if is_rtl:
                    p.alignment = PP_ALIGN.RIGHT
                    # Set RTL property if available
                    try:
                        p.runs[0].font.rtl = True
                    except (AttributeError, IndexError):
                        pass

            # Update body text if provided
            if new_body is not None:
                # Find the body text placeholder
                body_shape = None
                for shape in slide.shapes:
                    if shape.has_text_frame and shape != slide.shapes.title:
                        body_shape = shape
                        break

                if body_shape:
                    text_frame = body_shape.text_frame
                    text_frame.clear()

                    # Split body into lines/bullets
                    lines = new_body.strip().split('\n')

                    for i, line in enumerate(lines):
                        if not line.strip():
                            continue

                        # Add paragraph
                        if i == 0:
                            p = text_frame.paragraphs[0]
                        else:
                            p = text_frame.add_paragraph()

                        # Clean bullet markers from line if present
                        clean_line = line.strip()
                        for marker in ['- ', '• ', '* ', '○ ']:
                            if clean_line.startswith(marker):
                                clean_line = clean_line[len(marker):]
                                break

                        # Add text with RTL markers
                        text_with_markers = self.add_rtl_markers(clean_line, is_rtl)
                        p.text = text_with_markers

                        # Set bullet and alignment
                        p.level = 0
                        if is_rtl:
                            p.alignment = PP_ALIGN.RIGHT
                            try:
                                if p.runs:
                                    p.runs[0].font.rtl = True
                            except (AttributeError, IndexError):
                                pass

            logger.info(f"Updated slide {slide_index} content")
            return True

        except Exception as e:
            logger.error(f"Failed to update slide {slide_index} content: {e}", exc_info=True)
            return False

    def update_slide_notes(self, slide_index: int, new_notes: str) -> bool:
        """
        Update speaker notes for a slide.

        Args:
            slide_index: Index of the slide to update
            new_notes: New speaker notes text

        Returns:
            True if update succeeded, False otherwise
        """
        try:
            slide = self.presentation.slides[slide_index]

            # Detect language
            lang = self.detect_language(new_notes)
            is_rtl = self.is_rtl_language(lang)

            # Get or create notes slide
            if not slide.has_notes_slide:
                notes_slide = slide.notes_slide
            else:
                notes_slide = slide.notes_slide

            notes_text_frame = notes_slide.notes_text_frame
            notes_text_frame.clear()

            # Add text with RTL markers
            text_with_markers = self.add_rtl_markers(new_notes, is_rtl)
            p = notes_text_frame.paragraphs[0]
            p.text = text_with_markers

            # Set text direction for RTL
            if is_rtl:
                p.alignment = PP_ALIGN.RIGHT
                try:
                    if p.runs:
                        p.runs[0].font.rtl = True
                except (AttributeError, IndexError):
                    pass

            logger.info(f"Updated slide {slide_index} notes")
            return True

        except Exception as e:
            logger.error(f"Failed to update slide {slide_index} notes: {e}", exc_info=True)
            return False

    def save(self, output_path: Optional[str] = None) -> str:
        """
        Save the modified presentation.

        Args:
            output_path: Path to save the file (None to auto-generate)

        Returns:
            Path where file was saved
        """
        if not output_path:
            # Generate output path: original_name_improved.pptx
            input_path = Path(self.pptx_path)
            output_path = str(input_path.parent / f"{input_path.stem}_improved{input_path.suffix}")

        self.presentation.save(output_path)
        logger.info(f"Saved improved presentation to: {output_path}")
        return output_path
