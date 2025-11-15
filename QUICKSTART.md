# Quick Start Guide

Get started with Lecture Slides Evaluator in 3 steps:

## 1. Install Dependencies

```bash
pip install langgraph langchain langchain-openai python-pptx pydantic python-dotenv openai
```

Or use the project file:

```bash
pip install -e .
```

## 2. Set Your API Key

**Option A: Create a `.env` file**

```bash
cp .env.example .env
```

Then edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-actual-key-here
```

**Option B: Export environment variable**

```bash
export OPENAI_API_KEY=sk-your-actual-key-here
```

## 3. Run the Evaluator

```bash
python main.py --pptx-path your_lecture.pptx
```

That's it! The tool will:
1. Extract all slides and speaker notes
2. Evaluate each slide using AI
3. Generate a detailed markdown report

## Example Output

```
python main.py --pptx-path "ML_Lecture.pptx"

[INFO] Using OpenAI model: gpt-4o-mini
[INFO] Loaded presentation: ML_Lecture.pptx
[INFO] Successfully extracted 25 slides
[INFO] Evaluating slide 1/25...
[INFO] Evaluating slide 2/25...
...
[INFO] Report saved to: ML_Lecture_evaluation_20250115_143022.md

EVALUATION COMPLETE
✓ Evaluated 25 slides
✓ Report saved to: ML_Lecture_evaluation_20250115_143022.md

Average Content Score: 7.8/10
Average Notes Score: 6.9/10
```

## Next Steps

- Review the generated markdown report
- Adjust your slides based on the feedback
- Customize KPIs in `src/kpi_definitions.py`
- Try different models with `OPENAI_MODEL=gpt-4o`

See [README.md](README.md) for full documentation.
