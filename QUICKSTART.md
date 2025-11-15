# Quick Start Guide

Get started with Lecture Slides Evaluator in 3 steps:

## 1. Install Dependencies

```bash
pip install -e .
```

## 2. Choose Your LLM Provider

### Option A: OpenAI (Cloud - Paid)

Create a `.env` file:

```bash
cp .env.example .env
```

Then edit `.env`:

```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-actual-key-here
```

### Option B: Ollama (Local - Free)

1. Install Ollama from [https://ollama.com](https://ollama.com)

2. Pull a model:
   ```bash
   ollama pull llama3.1:8b
   ```

3. Create `.env`:
   ```bash
   cp .env.example .env
   ```

4. Edit `.env`:
   ```
   LLM_PROVIDER=ollama
   OLLAMA_MODEL=llama3.1:8b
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
- Try different models:
  - OpenAI: Set `OPENAI_MODEL=gpt-4o` for better quality
  - Ollama: Try `OLLAMA_MODEL=qwen2.5:14b` for better results

See [README.md](README.md) for full documentation including:
- Complete Ollama setup guide
- Model recommendations
- Troubleshooting tips
- Cost comparisons
