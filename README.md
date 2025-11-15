# Lecture Slides Evaluator

A multi-agent Python application that uses **LangGraph** and **OpenAI API** to automatically evaluate the quality of PowerPoint lecture presentations.

## Overview

This tool performs a comprehensive evaluation of PowerPoint lecture presentations at three levels:

1. **Slide Content** - Individual slide text, structure, and pedagogical effectiveness
2. **Speaker Notes** - Quality of presenter scripts and oral delivery preparation
3. **Overall Presentation** - Holistic assessment of flow, coherence, and narrative arc

The evaluation provides:

- **Quantitative scores** (1-10) across 18 specialized Key Performance Indicators (KPIs)
- **Qualitative feedback** with actionable recommendations for each slide and the presentation as a whole
- **Comprehensive markdown report** for easy review and sharing

The system uses a multi-agent architecture built with LangGraph, where specialized agents handle different aspects of the evaluation process.

## Features

- **Three-Level Evaluation**: Analyzes individual slides, speaker notes, AND the presentation as a whole
- **Automated Content Analysis**: Evaluates slide text, structure, pedagogical effectiveness, and cognitive load
- **Speaker Notes Review**: Assesses oral clarity, alignment with slides, engagement, and pacing
- **Presentation-Level Assessment**: Holistic evaluation of coherence, flow, narrative arc, and learning objectives
- **Multi-Language Support**: Handles UTF-8 text including Hebrew, English, and other languages
- **Structured Evaluation**: Consistent scoring across 18 specialized KPIs
- **Detailed Reporting**: Generates professional markdown reports with tables and actionable feedback
- **Extensible Architecture**: Easy to add new KPIs or customize evaluation criteria

## KPI Framework

### Slide Content KPIs (5 metrics)

1. **Clarity & Conciseness**: Text clarity and brevity
2. **Structure & Logical Flow**: Organization and coherence
3. **Focus & Relevance**: Alignment with learning objectives
4. **Pedagogical Effectiveness**: Use of examples, explanations, and visual aids
5. **Cognitive Load**: Appropriate information density

### Speaker Notes KPIs (5 metrics)

1. **Oral Clarity**: How well the text reads when spoken aloud
2. **Alignment with Slide**: Complementarity with visual content
3. **Engagement & Relatability**: Use of engaging language and examples
4. **Depth & Accuracy**: Correctness and added value of explanations
5. **Pacing & Timing**: Appropriate amount of content for the slide

### Presentation-Level KPIs (8 metrics)

1. **Overall Coherence & Flow**: How slides connect and build upon each other
2. **Progressive Complexity**: Appropriate scaffolding of difficulty
3. **Learning Objectives Alignment**: Achievement of educational goals
4. **Content Balance**: Mix of theory, practice, examples, and concepts
5. **Narrative Arc**: Clear introduction, development, and conclusion
6. **Consistency**: Uniform style, formatting, and pedagogical approach
7. **Completeness**: Adequate coverage of necessary topics
8. **Engagement Trajectory**: Sustained interest throughout the presentation

All KPIs use a **1-10 scale**:
- 1-3: Poor (major improvements needed)
- 4-6: Fair (notable room for improvement)
- 7-8: Good (solid quality)
- 9-10: Excellent (exemplary)

## Installation

### Prerequisites

- Python 3.11 or higher
- OpenAI API key

### Setup

1. **Clone or download this repository**

2. **Install dependencies**:

```bash
pip install -e .
```

Or install dependencies manually:

```bash
pip install langgraph langchain langchain-openai python-pptx pydantic python-dotenv openai
```

3. **Configure environment variables**:

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```env
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4o-mini
LOG_LEVEL=INFO
```

**Required variables:**
- `OPENAI_API_KEY`: Your OpenAI API key (get one at https://platform.openai.com)

**Optional variables:**
- `OPENAI_MODEL`: Model to use (default: `gpt-4o-mini`)
  - Recommended: `gpt-4o-mini` (fast and cost-effective)
  - Alternative: `gpt-4o`, `gpt-4-turbo` (more capable but slower/pricier)
- `LOG_LEVEL`: Logging verbosity (default: `INFO`)
  - Options: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`

## Usage

### Basic Usage

Evaluate a PowerPoint presentation:

```bash
python main.py --pptx-path path/to/your/lecture.pptx
```

This will:
1. Extract all slides and speaker notes
2. Evaluate each slide with the LLM
3. Generate an overall summary
4. Create a markdown report (auto-named with timestamp)

### Specify Output Path

```bash
python main.py --pptx-path lecture.pptx --output my_evaluation.md
```

### Verbose Logging

```bash
python main.py --pptx-path lecture.pptx --verbose
```

### View Workflow

Display the multi-agent workflow structure:

```bash
python main.py --show-workflow
```

### CLI Help

```bash
python main.py --help
```

## Project Structure

```
Lecture_Slides_Evaluator/
├── main.py                 # CLI entry point
├── pyproject.toml          # Project dependencies
├── .env.example            # Environment variables template
├── README.md               # This file
└── src/
    ├── models.py           # Pydantic data models (State, Slide, Evaluation)
    ├── pptx_loader.py      # PowerPoint file parser
    ├── kpi_definitions.py  # Evaluation rubric and KPI definitions
    ├── llm_client.py       # OpenAI API wrapper with structured output
    ├── workflow.py         # LangGraph workflow orchestration
    └── agents/             # Individual LangGraph agent nodes
        ├── pptx_loader_agent.py       # Extracts slides from PPTX
        ├── rubric_designer_agent.py   # Defines evaluation KPIs
        ├── slide_evaluator_agent.py   # Evaluates content & notes
        ├── summary_agent.py            # Generates overall summary
        └── report_agent.py             # Creates markdown report
```

## Architecture

The system uses a **multi-agent architecture** built with LangGraph:

```
┌─────────────────┐
│  PPTX Loader    │  Extract slides and notes
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Rubric Designer │  Define KPIs
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Slide Evaluator │  Evaluate each slide (content + notes)
└────────┬────────┘  Uses OpenAI API with structured output
         │
         ▼
┌─────────────────┐
│  Summary Agent  │  Evaluate presentation & generate overall assessment
└────────┬────────┘  Includes presentation-level KPI scoring
         │
         ▼
┌─────────────────┐
│  Report Agent   │  Create markdown report
└─────────────────┘  With presentation & per-slide evaluations
```

### Key Components

1. **State Management**: Shared `EvaluationState` passed between agents
2. **PPTX Extraction**: Uses `python-pptx` to parse slides and notes
3. **LLM Evaluation**: OpenAI API with structured JSON responses (Pydantic models)
4. **LangGraph Orchestration**: Sequential workflow with clear agent responsibilities
5. **Report Generation**: Markdown tables and formatted feedback

## Output Format

The generated markdown report includes:

### Presentation-Level Evaluation
- **Overall Presentation Score**: Average of all 8 presentation KPIs
- **Presentation Quality Metrics Table**: Scores for coherence, flow, narrative arc, consistency, etc.
- **Overall Assessment**: Comprehensive feedback on the presentation as a whole
- **Key Strengths**: What works well across the entire presentation
- **Areas for Improvement**: Presentation-wide weaknesses
- **Recommendations**: Global suggestions for improving the lecture

### Overall Summary Section
- High-level assessment of the entire lecture
- Aggregate insights from all slide evaluations
- Cross-cutting themes and patterns

### Per-Slide Evaluation
For each slide:
- **KPI Scores Table**: Numeric scores (1-10) for all content KPIs
- **Content Feedback**: Specific, actionable recommendations
- **KPI Scores Table**: Numeric scores (1-10) for all notes KPIs
- **Notes Feedback**: Specific suggestions for speaker notes

Example output:

```markdown
### Slide 1: Introduction to Python

**Overall Assessment:** Content score: 7.4/10, Notes score: 6.8/10

#### Slide Content Evaluation

| KPI | Score |
|-----|-------|
| Clarity & Conciseness | 8/10 |
| Structure & Logical Flow | 7/10 |
| Focus & Relevance | 8/10 |
| Pedagogical Effectiveness | 6/10 |
| Cognitive Load | 8/10 |
| **Average** | **7.4/10** |

**Feedback on Slide Content:**

- Consider adding a concrete code example...
- The bullet points are clear but could be more concise...
```

## Customization

### Modifying KPIs

Edit `src/kpi_definitions.py` to:
- Add new KPIs for slides, notes, or presentation
- Modify KPI descriptions
- Adjust scoring guidelines

You'll also need to update:
- `src/models.py`: Add fields to `SlideContentScores`, `NotesScores`, or `PresentationScores`
- `src/agents/report_agent.py`: Update table formatting for the relevant section

### Changing the LLM Model

Set the `OPENAI_MODEL` environment variable:

```bash
export OPENAI_MODEL=gpt-4o
```

Or edit your `.env` file.

### Adjusting Prompts

Edit `src/llm_client.py` to customize:
- System prompts for evaluation
- Temperature and other API parameters
- Retry logic

## Cost Considerations

OpenAI API costs depend on:
- Model used (`gpt-4o-mini` is most cost-effective)
- Number of slides
- Length of content and notes

**Estimated cost per presentation** (with `gpt-4o-mini`):
- Small lecture (10 slides): ~$0.05 - $0.15
- Medium lecture (30 slides): ~$0.15 - $0.40
- Large lecture (60 slides): ~$0.30 - $0.80

Costs are approximate and may vary based on content verbosity.

## Troubleshooting

### Common Issues

**"OPENAI_API_KEY environment variable is not set"**
- Make sure you've created a `.env` file with your API key
- Or export the variable: `export OPENAI_API_KEY=your-key`

**"Failed to load PPTX file"**
- Ensure the file is a valid `.pptx` file (not `.ppt`)
- Check file permissions
- Try opening the file in PowerPoint to verify it's not corrupted

**API Rate Limits**
- The system includes automatic retry with exponential backoff
- For very large presentations, consider using `gpt-4o-mini`
- Check your OpenAI account rate limits

**Empty Speaker Notes**
- The tool handles slides without notes gracefully
- Evaluation will note "No speaker notes provided"

### Debug Mode

Run with `--verbose` for detailed logging:

```bash
python main.py --pptx-path lecture.pptx --verbose
```

## Development

### Running Tests

(Tests not yet implemented)

```bash
pytest tests/
```

### Code Quality

Format code:

```bash
black src/ main.py
```

Lint code:

```bash
ruff check src/ main.py
```

## License

This project is provided as-is for educational and evaluation purposes.

## Contributing

Suggestions and improvements are welcome! Consider:

- Adding more KPIs or evaluation dimensions
- Supporting additional file formats (Google Slides, Keynote)
- Implementing parallel slide evaluation for faster processing
- Adding visualization of scores over slides
- Creating a web interface

## Acknowledgments

Built with:
- [LangGraph](https://github.com/langchain-ai/langgraph) - Multi-agent orchestration
- [LangChain](https://github.com/langchain-ai/langchain) - LLM framework
- [OpenAI](https://openai.com) - GPT models for evaluation
- [python-pptx](https://python-pptx.readthedocs.io/) - PowerPoint parsing
- [Pydantic](https://pydantic.dev/) - Data validation

## Support

For issues, questions, or suggestions:
1. Check the troubleshooting section above
2. Review the OpenAI API documentation
3. Ensure all dependencies are correctly installed
4. Try with `--verbose` for detailed error messages
