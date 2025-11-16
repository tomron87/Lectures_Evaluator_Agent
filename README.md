# Lecture Slides Evaluator

A multi-agent Python application that uses **LangGraph** and **OpenAI/Ollama** to automatically evaluate and improve the quality of PowerPoint lecture presentations. Features both a **web interface** and **CLI**.

## Overview

This tool performs comprehensive evaluation of PowerPoint lecture presentations at three levels:

1. **Slide Content** - Individual slide text, structure, and pedagogical effectiveness
2. **Speaker Notes** - Quality of presenter scripts and oral delivery preparation
3. **Overall Presentation** - Holistic assessment of flow, coherence, and narrative arc

The evaluation provides:

- **Quantitative scores** (1-10) across 18 specialized Key Performance Indicators (KPIs)
- **Qualitative feedback** with actionable recommendations for each slide and the presentation as a whole
- **Comprehensive markdown report** for easy review and sharing
- **AI-powered improvements** that can be applied directly to your slides
- **Interactive web interface** with conversational guidance
- **Real-time progress tracking** during evaluation and improvement

The system uses a multi-agent architecture built with LangGraph, where specialized agents handle different aspects of the evaluation and improvement process.

## Quick Start

```bash
# 1. Install dependencies
pip install -e .

# 2. Set up your API key (or use Ollama for free local LLM)
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Start the web interface
python3 web.py

# 4. Open your browser to http://localhost:5000

# Or use the CLI
python main.py --pptx-path your_presentation.pptx
```

See detailed installation instructions below.

## Features

### Core Capabilities
- **Three-Level Evaluation**: Analyzes individual slides, speaker notes, AND the presentation as a whole
- **Automated Content Analysis**: Evaluates slide text, structure, pedagogical effectiveness, and cognitive load
- **Speaker Notes Review**: Assesses oral clarity, alignment with slides, engagement, and pacing
- **Presentation-Level Assessment**: Holistic evaluation of coherence, flow, narrative arc, and learning objectives
- **Multi-Language Support**: Handles UTF-8 text including Hebrew, English, and RTL languages
- **Structured Evaluation**: Consistent scoring across 18 specialized KPIs
- **Detailed Reporting**: Generates professional markdown reports with tables and actionable feedback

### AI-Powered Improvements
- **Automatic Slide Enhancement**: AI rewrites slide titles, content, and speaker notes based on evaluation feedback
- **Configurable Threshold**: Only improve slides scoring below your chosen KPI threshold (e.g., 7.0/10)
- **Selective Improvements**: Choose to improve content only, notes only, or both
- **Manual Review Mode**: Preview and approve/reject each improvement before applying
- **Auto-Apply Mode**: Automatically apply all improvements for faster workflow
- **RTL Language Support**: Proper handling of Hebrew and other right-to-left languages in improvements

### Web Interface
- **Interactive Chat UI**: Conversational interface with button-based navigation
- **Real-time Progress**: Live updates during evaluation and improvement processes
- **Drag & Drop Upload**: Easy file uploads with visual feedback
- **Dynamic Model Selection**: Fetch and select from available OpenAI models in real-time
- **Session-Based Configuration**: Per-session LLM provider and model settings
- **Run in Background**: Service mode for continuous availability (see `RUNNING_SERVICE.md`)

### CLI Interface
- **Command-Line Access**: Full functionality available via terminal
- **Batch Processing**: Evaluate multiple presentations programmatically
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

## LLM Provider Options

This tool supports two LLM providers:

### Option 1: OpenAI (Cloud-based)
- **Pros**: High quality results, fast, no local setup required
- **Cons**: Requires API key, costs money per evaluation, sends data to OpenAI
- **Best for**: Production use, best quality evaluations, users without powerful hardware

### Option 2: Ollama (Local LLM)
- **Pros**: Free, private (data stays local), no API key needed
- **Cons**: Requires local installation, needs good hardware (8GB+ RAM recommended), slower
- **Best for**: Privacy-conscious users, free usage, experimentation with different models

Both options provide structured evaluations using the same KPI framework.

## Installation

### Prerequisites

**Required:**
- Python 3.11 or higher

**For OpenAI:**
- OpenAI API key (get one at https://platform.openai.com)

**For Ollama:**
- At least 8GB RAM (16GB+ recommended for larger models)
- Ollama installed (see Ollama Setup below)

### Setup

1. **Clone or download this repository**

2. **Install Python dependencies**:

```bash
pip install -e .
```

Or install dependencies manually:

```bash
pip install langgraph langchain langchain-openai python-pptx pydantic python-dotenv openai requests
```

3. **Choose and configure your LLM provider**

### Option A: OpenAI Setup (Cloud)

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and configure for OpenAI:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4o-mini
```

**OpenAI Configuration:**
- `LLM_PROVIDER`: Set to `openai`
- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `OPENAI_MODEL`: Model to use (default: `gpt-4o-mini`)
  - Recommended: `gpt-4o-mini` (fast and cost-effective)
  - Alternative: `gpt-4o`, `gpt-4-turbo` (more capable but slower/pricier)

### Option B: Ollama Setup (Local LLM)

**Step 1: Install Ollama**

Visit [https://ollama.com](https://ollama.com) and download Ollama for your platform:

- **macOS**: Download and run the installer
- **Linux**:
  ```bash
  curl -fsSL https://ollama.com/install.sh | sh
  ```
- **Windows**: Download from ollama.com

**Step 2: Start Ollama**

After installation, Ollama runs automatically. You can also start it manually:

```bash
ollama serve
```

**Step 3: Choose and download a model**

Browse available models at [https://ollama.com/library](https://ollama.com/library)

**Recommended models for this task:**

| Model | Size | RAM Needed | Quality | Speed |
|-------|------|------------|---------|-------|
| `llama3.1:8b` | 4.7GB | 8GB | Good | Fast |
| `llama3.1:70b` | 40GB | 64GB | Excellent | Slow |
| `qwen2.5:14b` | 9GB | 16GB | Very Good | Medium |
| `mistral:7b` | 4.1GB | 8GB | Good | Fast |
| `gemma2:9b` | 5.5GB | 8GB | Good | Fast |

Download a model:

```bash
# Recommended for most users (8GB RAM)
ollama pull llama3.1:8b

# Or for better quality (16GB+ RAM)
ollama pull qwen2.5:14b

# Or for best quality (64GB+ RAM)
ollama pull llama3.1:70b
```

**Step 4: Configure environment**

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and configure for Ollama:

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_AUTO_PULL=true
```

**Ollama Configuration:**
- `LLM_PROVIDER`: Set to `ollama`
- `OLLAMA_MODEL`: Model name to use (default: `llama3.1:8b`)
  - Use exact model names from `ollama list`
- `OLLAMA_BASE_URL`: Ollama API URL (default: `http://localhost:11434`)
- `OLLAMA_AUTO_PULL`: Auto-download models if not available (default: `true`)
  - Set to `false` if you want to manually manage models

**Step 5: Verify Ollama is working**

```bash
# Check installed models
ollama list

# Test the model
ollama run llama3.1:8b "Hello, how are you?"
```

**Note:** The first time you run the evaluator with a model, it will automatically pull (download) it if `OLLAMA_AUTO_PULL=true`. This can take several minutes depending on model size.

### General Configuration

**Optional variables (both providers):**
- `LOG_LEVEL`: Logging verbosity (default: `INFO`)
  - Options: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`

## Usage

The tool offers two interfaces: a **web interface** (recommended for most users) and a **CLI** (for automation and scripting).

### Web Interface (Recommended)

**Start the web server:**

```bash
python3 web.py
```

Or specify a custom port:

```bash
PORT=8080 python3 web.py
```

Then open your browser to:
```
http://localhost:5000
```
(or the port you specified)

**Web Interface Features:**
- 🎯 **Button-based navigation** - No need to guess what to type
- 📊 **Two main workflows:**
  - **Evaluate Presentation** - Analyze slides and optionally apply improvements
  - **Apply Improvements** - Apply changes from an existing evaluation report
- ⚙️ **Interactive configuration:**
  - Choose between auto-apply or manual review of improvements
  - Select improvement scope (content, notes, or both)
  - Set KPI threshold (6.0 - 9.0)
- 📈 **Real-time progress** - Watch as each slide is processed
- 🔄 **Live updates** - See improvements being generated and applied
- 💾 **Download results** - Get your evaluation report and improved presentation

**Running in Background:**

For continuous availability, run the service in the background. See `RUNNING_SERVICE.md` for detailed instructions:

```bash
# Quick start (port 8080, background)
PORT=8080 nohup python3 web.py > web.log 2>&1 &
echo $! > web.pid

# Stop the service later
kill $(cat web.pid)
```

See `RUNNING_SERVICE.md` for full details on running as a service, monitoring, and troubleshooting.

---

### CLI (Command Line)

The CLI provides full functionality for automation and scripting.

**Basic Evaluation:**

```bash
python main.py --pptx-path path/to/your/lecture.pptx
```

This will:
1. Extract all slides and speaker notes
2. Evaluate each slide with the configured LLM (OpenAI or Ollama)
3. Generate an overall summary
4. Create a markdown report (auto-named with timestamp)

**Evaluate and Apply Improvements:**

```bash
# Auto-apply all improvements to slides scoring below 7.0
python main.py --pptx-path lecture.pptx --apply-feedback --auto-apply --threshold 7.0

# Review each improvement before applying
python main.py --pptx-path lecture.pptx --apply-feedback --threshold 7.0

# Improve only speaker notes
python main.py --pptx-path lecture.pptx --apply-feedback --auto-apply --improvement-scope notes
```

**Apply Improvements from Existing Report:**

```bash
# Apply improvements from a previous evaluation
python main.py --pptx-path lecture.pptx --apply-from-report evaluation.md --auto-apply --threshold 7.0
```

**Other Options:**

```bash
# Specify output path
python main.py --pptx-path lecture.pptx --output my_evaluation.md

# Verbose logging
python main.py --pptx-path lecture.pptx --verbose

# View workflow structure
python main.py --show-workflow

# Get help
python main.py --help
```

**CLI Parameters:**
- `--pptx-path`: Path to PowerPoint file (required)
- `--output`: Output markdown report path (optional)
- `--apply-feedback`: Apply AI improvements based on evaluation
- `--apply-from-report`: Apply improvements from existing report file
- `--auto-apply`: Automatically apply all improvements without prompts
- `--threshold`: KPI score threshold for improvements (default: 7.0)
- `--improvement-scope`: What to improve - `both`, `content`, or `notes` (default: `both`)
- `--verbose`: Enable debug logging
- `--show-workflow`: Display the workflow graph

## Project Structure

```
Lecture_Slides_Evaluator/
├── main.py                      # CLI entry point
├── web.py                       # Web server (Flask)
├── pyproject.toml               # Project dependencies
├── .env.example                 # Environment variables template
├── README.md                    # This file
├── RUNNING_SERVICE.md           # Guide for running web service in background
├── templates/
│   └── index.html               # Web interface (conversational UI)
└── src/
    ├── models.py                # Pydantic data models (State, Slide, Evaluation)
    ├── pptx_loader.py           # PowerPoint file parser
    ├── pptx_editor.py           # PowerPoint file editor (applies improvements)
    ├── kpi_definitions.py       # Evaluation rubric and KPI definitions
    ├── llm_client.py            # LLM API wrapper (OpenAI/Ollama)
    ├── ollama_helper.py         # Ollama detection and utilities
    ├── workflow.py              # LangGraph workflow orchestration
    ├── improvement_applicator.py # Applies AI improvements to slides
    ├── report_parser.py         # Parses evaluation reports
    └── agents/                  # Individual LangGraph agent nodes
        ├── pptx_loader_agent.py        # Extracts slides from PPTX
        ├── rubric_designer_agent.py    # Defines evaluation KPIs
        ├── slide_evaluator_agent.py    # Evaluates content & notes
        ├── summary_agent.py             # Generates overall summary
        └── report_agent.py              # Creates markdown report
```

## Architecture

The system uses a **multi-agent architecture** built with LangGraph:

### Evaluation Workflow

```
┌─────────────────┐
│  PPTX Loader    │  Extract slides and notes
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Rubric Designer │  Define KPIs (18 total)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Slide Evaluator │  Evaluate each slide (content + notes)
└────────┬────────┘  Uses LLM API with structured output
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

### Improvement Workflow (Optional)

```
┌──────────────────┐
│  Report Parser   │  Extract evaluations from existing report
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Improvement      │  For each slide scoring below threshold:
│ Applicator       │  1. Generate improved content using LLM
└────────┬─────────┘  2. Apply RTL/language detection
         │           3. Update PPTX with improvements
         ▼
┌──────────────────┐
│  PPTX Editor     │  Save improved presentation
└──────────────────┘  Preserves formatting, handles RTL text
```

### Web Interface Architecture

```
┌──────────────────┐
│   Browser        │  Button-based conversational UI
└────────┬─────────┘
         │ HTTP/JSON
         ▼
┌──────────────────┐
│   Flask Server   │  Session-based conversation state
│   (web.py)       │  Handles file uploads, triggers workflows
└────────┬─────────┘
         │
         ├──────────► Evaluation Workflow
         │
         └──────────► Improvement Workflow
```

### Key Components

1. **State Management**: Shared `EvaluationState` passed between agents
2. **PPTX Extraction**: Uses `python-pptx` to parse slides and notes
3. **PPTX Editing**: Uses `python-pptx` to update slides with improvements
4. **LLM Integration**: Supports OpenAI (cloud) and Ollama (local) with structured JSON output
5. **LangGraph Orchestration**: Sequential workflow with clear agent responsibilities
6. **Report Generation**: Markdown tables and formatted feedback
7. **Improvement Engine**: AI-powered content enhancement with threshold-based filtering
8. **RTL Language Support**: Proper handling of Hebrew and other right-to-left languages
9. **Web Server**: Flask-based conversational interface with real-time progress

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

### OpenAI (Cloud)

OpenAI API costs depend on:
- Model used (`gpt-4o-mini` is most cost-effective)
- Number of slides
- Length of content and notes

**Estimated cost per presentation** (with `gpt-4o-mini`):
- Small lecture (10 slides): ~$0.05 - $0.15
- Medium lecture (30 slides): ~$0.15 - $0.40
- Large lecture (60 slides): ~$0.30 - $0.80

Costs are approximate and may vary based on content verbosity.

### Ollama (Local)

**Completely free!** No API costs, no usage limits.

Hardware requirements:
- 8GB+ RAM for small models (llama3.1:8b, mistral:7b)
- 16GB+ RAM for medium models (qwen2.5:14b)
- 64GB+ RAM for large models (llama3.1:70b)

Trade-off: Slower evaluation time compared to OpenAI, but zero cost.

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

### Ollama-Specific Issues

**"Ollama is not running"**
- Start Ollama: `ollama serve`
- Check if it's running: `curl http://localhost:11434`
- On macOS, Ollama should start automatically after installation

**"Model not found" or download issues**
- Manually pull the model: `ollama pull llama3.1:8b`
- Check available models: `ollama list`
- Ensure you have enough disk space (models are several GB)

**Slow performance**
- Use a smaller model (e.g., `mistral:7b` instead of `llama3.1:70b`)
- Ensure sufficient RAM is available
- Close other applications to free up memory
- Consider using OpenAI for faster results

**Out of memory errors**
- Switch to a smaller model
- Reduce the number of concurrent evaluations (the tool processes slides sequentially)
- Ensure no other applications are using excessive memory

**JSON parsing errors**
- Some models may struggle with structured output
- Try a different model (qwen2.5:14b is good at JSON)
- Use OpenAI for more reliable structured output

**Connection refused**
- Check Ollama base URL in `.env` (default: `http://localhost:11434`)
- Verify Ollama is running: `ollama list`
- Check firewall settings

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
- Enhancing the web interface with more features
- Adding authentication and user management for multi-user deployments
- Creating a REST API for programmatic access
- Adding support for more LLM providers (Anthropic Claude, Google Gemini, etc.)

## Acknowledgments

Built with:
- [LangGraph](https://github.com/langchain-ai/langgraph) - Multi-agent orchestration
- [LangChain](https://github.com/langchain-ai/langchain) - LLM framework
- [OpenAI](https://openai.com) - GPT models for evaluation
- [Ollama](https://ollama.com) - Local LLM inference
- [python-pptx](https://python-pptx.readthedocs.io/) - PowerPoint parsing and editing
- [Flask](https://flask.palletsprojects.com/) - Web server framework
- [Pydantic](https://pydantic.dev/) - Data validation
- [langdetect](https://github.com/Mimino666/langdetect) - Language detection for RTL support

## Support

For issues, questions, or suggestions:
1. Check the troubleshooting section above
2. Review the OpenAI API documentation
3. Ensure all dependencies are correctly installed
4. Try with `--verbose` for detailed error messages
