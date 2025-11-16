# Web Interface Guide

The Lecture Slides Evaluator now includes a modern, conversational web interface for easy interaction!

## Starting the Web Interface

### 1. Install Dependencies

First, make sure you have all the required packages:

```bash
pip install -e .
```

Or manually install Flask:

```bash
pip install flask flask-cors
```

### 2. Start the Web Server

```bash
python web.py
```

The server will start on http://localhost:5000

### 3. Open in Browser

Navigate to http://localhost:5000 in your web browser.

## Using the Web Interface

### Conversational UI

The interface is designed like a chat conversation with an AI assistant:

1. **Upload PowerPoint File**
   - Click the upload area or drag and drop your .pptx file
   - Supports files up to 50 MB

2. **Configure Options**
   - **Apply Improvements**: Enable to apply AI-generated improvements to slides
   - **Auto-Apply All**: Automatically accept all improvements without prompts (requires Apply Improvements)
   - **Threshold**: Score threshold for improvements (1-10, default: 7.0)

3. **Start Evaluation**
   - Click "Start Evaluation" button
   - Watch real-time progress in the chat interface
   - The AI will update you as it processes your presentation

4. **Download Results**
   - Download the evaluation report (Markdown)
   - Download the improved presentation (if improvements were applied)

## Features

### Real-Time Updates
- Progress messages appear as the evaluation runs
- Typing indicator shows when the AI is "thinking"
- Automatic scroll to latest messages

### Modern Design
- Clean, gradient-based UI
- Responsive design works on all screen sizes
- Chat-bubble style messages
- Smooth animations and transitions

### Configuration Display
- Shows current LLM provider (OpenAI/Ollama)
- Displays selected model
- Deployment type badge (Cloud/Local)

## Environment Variables

The web interface respects the same environment variables as the CLI:

```bash
# LLM Configuration
LLM_PROVIDER=ollama          # or 'openai'
OLLAMA_MODEL=llama3.1:8b
# or
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Web Server Configuration (optional)
PORT=5000                     # Server port (default: 5000)
FLASK_DEBUG=false            # Debug mode (default: false)
FLASK_SECRET_KEY=your-secret # Session secret (change in production)
```

## Production Deployment

For production use:

1. **Set a secure secret key:**
   ```bash
   export FLASK_SECRET_KEY='your-very-secure-random-key'
   ```

2. **Use a production WSGI server:**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 web:app
   ```

3. **Consider adding:**
   - Reverse proxy (nginx)
   - SSL/TLS certificates
   - Rate limiting
   - Redis for session storage
   - Persistent storage for results

## File Storage

- Uploaded files are stored in the system's temporary directory
- Evaluation results are stored in memory (use Redis in production for persistence)
- Files are automatically cleaned up by the OS

## API Endpoints

If you want to integrate the web interface with other tools:

- `GET /` - Main web interface
- `GET /api/config` - Get LLM configuration
- `POST /api/evaluate` - Start evaluation (multipart/form-data)
- `GET /api/status/<eval_id>` - Get evaluation status
- `GET /api/download/report/<eval_id>` - Download report
- `GET /api/download/improved/<eval_id>` - Download improved PPTX

## Troubleshooting

**Port already in use:**
```bash
export PORT=8000
python web.py
```

**CORS issues:**
The server includes CORS headers for local development. For production, configure CORS appropriately.

**File upload fails:**
Check that the file is a valid .pptx file and under 50 MB.

## Screenshots

The interface features:
- Purple gradient header
- White chat bubbles for AI messages (left-aligned)
- Purple chat bubbles for user messages (right-aligned)
- Drag-and-drop file upload
- Real-time typing indicators
- Download buttons for results
