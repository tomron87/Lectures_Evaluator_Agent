#!/usr/bin/env python3
"""
Web interface for Lecture Slides Evaluator.

A modern, conversational web UI for evaluating and improving PowerPoint presentations.
"""

import json
import logging
import os
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from queue import Queue

from flask import Flask, render_template, request, jsonify, send_file, session
from flask_cors import CORS
from werkzeug.utils import secure_filename

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.workflow import run_evaluation, apply_improvements_from_report

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key-change-in-production")
CORS(app)

# Upload folder configuration
UPLOAD_FOLDER = Path(tempfile.gettempdir()) / "lecture_evaluator_uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB max file size

# Store ongoing evaluations (in production, use Redis or database)
evaluations = {}

# Store session configurations (in production, use Redis or database)
session_configs = {}

# Store conversation states (in production, use Redis or database)
conversation_states = {}


def allowed_file(filename, allowed_extensions):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def get_session_id():
    """Get or create session ID."""
    if 'session_id' not in session:
        import uuid
        session['session_id'] = str(uuid.uuid4())
    return session['session_id']


def get_session_config():
    """Get configuration for current session."""
    session_id = get_session_id()
    if session_id not in session_configs:
        # Initialize with environment defaults
        provider = os.environ.get("LLM_PROVIDER", "openai").lower()
        session_configs[session_id] = {
            "provider": provider,
            "openai_api_key": os.environ.get("OPENAI_API_KEY", ""),
            "openai_model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "ollama_model": os.environ.get("OLLAMA_MODEL", "llama3.1:8b"),
        }
    return session_configs[session_id]


def apply_session_config():
    """Apply session configuration to environment variables."""
    config = get_session_config()
    os.environ["LLM_PROVIDER"] = config["provider"]
    if config["provider"] == "openai":
        os.environ["OPENAI_API_KEY"] = config["openai_api_key"]
        os.environ["OPENAI_MODEL"] = config["openai_model"]
    else:
        os.environ["OLLAMA_MODEL"] = config["ollama_model"]


@app.route('/')
def index():
    """Render the main chat interface."""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get current LLM configuration."""
    config = get_session_config()
    provider = config["provider"]

    if provider == "openai":
        model = config["openai_model"]
    else:
        model = config["ollama_model"]

    return jsonify({
        "provider": provider,
        "model": model,
        "deployment": "Cloud" if provider == "openai" else "Local",
        "openai_api_key_set": bool(config.get("openai_api_key")),
        "openai_model": config["openai_model"],
        "ollama_model": config["ollama_model"],
    })


@app.route('/api/config', methods=['POST'])
def update_config():
    """Update LLM configuration."""
    try:
        data = request.json
        config = get_session_config()

        # Update configuration
        if 'provider' in data:
            config['provider'] = data['provider'].lower()
        if 'openai_api_key' in data:
            config['openai_api_key'] = data['openai_api_key']
        if 'openai_model' in data:
            config['openai_model'] = data['openai_model']
        if 'ollama_model' in data:
            config['ollama_model'] = data['ollama_model']

        # Apply configuration
        apply_session_config()

        return jsonify({"success": True, "config": config})
    except Exception as e:
        logger.error(f"Failed to update config: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route('/api/models/openai', methods=['GET'])
def get_openai_models():
    """Get available OpenAI models from the API."""
    try:
        config = get_session_config()
        api_key = config.get("openai_api_key")

        if not api_key:
            # Return default models if no API key
            models = [
                {"id": "gpt-4o", "name": "GPT-4o (Latest)"},
                {"id": "gpt-4o-mini", "name": "GPT-4o Mini (Recommended)"},
                {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
                {"id": "gpt-4", "name": "GPT-4"},
                {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo"},
            ]
            return jsonify({"models": models})

        # Fetch real models from OpenAI API
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        # Get all models
        all_models = client.models.list()

        # Filter for chat models (gpt- prefix)
        chat_models = []
        for model in all_models.data:
            model_id = model.id
            if model_id.startswith('gpt-'):
                # Create friendly name
                name = model_id.replace('-', ' ').title()
                chat_models.append({"id": model_id, "name": name})

        # Sort by id (newer models typically have higher names)
        chat_models.sort(key=lambda x: x['id'], reverse=True)

        return jsonify({"models": chat_models})
    except Exception as e:
        logger.error(f"Failed to get OpenAI models: {e}", exc_info=True)
        # Return default models on error
        models = [
            {"id": "gpt-4o", "name": "GPT-4o (Latest)"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini (Recommended)"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
            {"id": "gpt-4", "name": "GPT-4"},
            {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo"},
        ]
        return jsonify({"models": models})


@app.route('/api/models/ollama', methods=['GET'])
def get_ollama_models():
    """Get available Ollama models."""
    try:
        from src.ollama_helper import OllamaHelper, is_ollama_installed

        if not is_ollama_installed():
            return jsonify({
                "models": [],
                "error": "Ollama is not installed. Please install from https://ollama.com"
            })

        helper = OllamaHelper()

        if not helper.is_ollama_running():
            return jsonify({
                "models": [],
                "error": "Ollama is not running. Please start it with: ollama serve"
            })

        models = helper.list_local_models()
        return jsonify({"models": models})
    except Exception as e:
        logger.error(f"Failed to get Ollama models: {e}", exc_info=True)
        return jsonify({"models": [], "error": str(e)})


@app.route('/api/message', methods=['POST'])
def handle_message():
    """Handle conversational messages from the user."""
    try:
        data = request.json
        message = data.get('message', '').strip().lower()
        session_id = get_session_id()

        # Get or create conversation state
        if session_id not in conversation_states:
            conversation_states[session_id] = {
                "step": "initial",
                "pptx_file": None,
                "report_file": None,
                "mode": None,
                "auto_apply": None,
                "improvement_scope": None,
                "threshold": 7.0,
            }

        state = conversation_states[session_id]
        response = {"messages": [], "buttons": None}

        # Parse message based on current step
        if state["step"] == "initial":
            # User wants to start something
            if any(word in message for word in ["evaluate", "analysis", "analyze", "check", "review"]):
                state["mode"] = "evaluate"
                state["step"] = "waiting_pptx"
                response["messages"].append({
                    "type": "assistant",
                    "content": "Great! I'll help you evaluate your presentation. **Please upload your PowerPoint (.pptx) file.**"
                })
                response["show_upload"] = "pptx"

            elif any(word in message for word in ["apply", "improve", "report", "feedback"]):
                state["mode"] = "apply_report"
                state["step"] = "waiting_pptx_report"
                response["messages"].append({
                    "type": "assistant",
                    "content": "I'll help you apply improvements from an existing report. **Please upload:**\n\n1. Your PowerPoint (.pptx) file\n2. The evaluation report (.md) file"
                })
                response["show_upload"] = "both"

            else:
                response["messages"].append({
                    "type": "assistant",
                    "content": "I can help you with two tasks:"
                })
                response["buttons"] = [
                    {"label": "📊 Evaluate Presentation", "value": "evaluate"},
                    {"label": "✨ Apply Improvements", "value": "apply"}
                ]

        elif state["step"] == "ask_apply_improvements":
            # After upload, ask if they want to apply improvements
            if any(word in message for word in ["yes", "sure", "okay", "apply", "improve"]):
                state["step"] = "ask_auto_apply"
                response["messages"].append({
                    "type": "assistant",
                    "content": "How should I handle the improvements?"
                })
                response["buttons"] = [
                    {"label": "🤖 Auto-apply All", "value": "auto"},
                    {"label": "👁️ Review Each One", "value": "manual"}
                ]
            else:
                # User just wants evaluation, no improvements
                response["action"] = "start_evaluation"
                response["params"] = {
                    "apply_feedback": False,
                    "auto_apply": False,
                    "improvement_scope": "both",
                    "threshold": state.get("threshold", 7.0),
                }
                state["step"] = "processing"

        elif state["step"] == "ask_auto_apply":
            if any(word in message for word in ["auto", "all", "automatic", "yes"]):
                state["auto_apply"] = True
            else:
                state["auto_apply"] = False

            state["step"] = "ask_scope"
            response["messages"].append({
                "type": "assistant",
                "content": "What should I improve?"
            })
            response["buttons"] = [
                {"label": "📝 Both Content & Notes", "value": "both"},
                {"label": "📄 Content Only", "value": "content"},
                {"label": "🗣️ Notes Only", "value": "notes"}
            ]

        elif state["step"] == "ask_scope":
            if "both" in message:
                state["improvement_scope"] = "both"
            elif "content" in message or "slide" in message:
                state["improvement_scope"] = "content"
            elif "note" in message:
                state["improvement_scope"] = "notes"
            else:
                state["improvement_scope"] = "both"  # Default

            # Ask about threshold
            state["step"] = "ask_threshold"
            response["messages"].append({
                "type": "assistant",
                "content": "What **KPI score threshold** should I use? Slides with scores **below this** will be improved."
            })
            response["buttons"] = [
                {"label": "6.0 - Lenient", "value": "6"},
                {"label": "7.0 - Balanced (Recommended)", "value": "7"},
                {"label": "8.0 - Strict", "value": "8"},
                {"label": "9.0 - Very Strict", "value": "9"}
            ]

        elif state["step"] == "ask_threshold":
            # Try to parse threshold from message
            import re
            numbers = re.findall(r'\d+\.?\d*', message)
            if numbers:
                try:
                    threshold = float(numbers[0])
                    if 0 <= threshold <= 10:
                        state["threshold"] = threshold
                    else:
                        state["threshold"] = 7.0  # Default if out of range
                except ValueError:
                    state["threshold"] = 7.0  # Default if parse fails
            else:
                state["threshold"] = 7.0  # Default if no number found

            # Start applying improvements based on mode
            if state["mode"] == "apply_report":
                response["action"] = "start_improvement"
                response["params"] = {
                    "auto_apply": state["auto_apply"],
                    "improvement_scope": state["improvement_scope"],
                    "threshold": state["threshold"],
                }
            else:  # evaluate mode with improvements
                response["action"] = "start_evaluation"
                response["params"] = {
                    "apply_feedback": True,
                    "auto_apply": state["auto_apply"],
                    "improvement_scope": state["improvement_scope"],
                    "threshold": state["threshold"],
                }
            state["step"] = "processing"

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error handling message: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route('/api/upload', methods=['POST'])
def handle_upload():
    """Handle file uploads in conversational mode."""
    try:
        session_id = get_session_id()

        if session_id not in conversation_states:
            return jsonify({"error": "No active conversation"}), 400

        state = conversation_states[session_id]
        response = {"messages": []}

        # Handle PPTX upload
        if 'pptx_file' in request.files:
            pptx_file = request.files['pptx_file']
            if pptx_file.filename and allowed_file(pptx_file.filename, {'pptx'}):
                # Save file
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = secure_filename(pptx_file.filename)
                unique_filename = f"{timestamp}_{filename}"
                filepath = Path(app.config['UPLOAD_FOLDER']) / unique_filename
                pptx_file.save(str(filepath))

                state["pptx_file"] = str(filepath)
                state["pptx_filename"] = filename

        # Handle report upload
        if 'report_file' in request.files:
            report_file = request.files['report_file']
            if report_file.filename and allowed_file(report_file.filename, {'md'}):
                # Save file
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = secure_filename(report_file.filename)
                unique_filename = f"{timestamp}_{filename}"
                filepath = Path(app.config['UPLOAD_FOLDER']) / unique_filename
                report_file.save(str(filepath))

                state["report_file"] = str(filepath)
                state["report_filename"] = filename

        # Check if we have what we need
        if state["mode"] == "evaluate" and state["pptx_file"]:
            response["messages"].append({
                "type": "assistant",
                "content": f"Perfect! I've received **{state['pptx_filename']}**.\n\nWhat would you like me to do?"
            })
            response["buttons"] = [
                {"label": "✨ Apply Improvements", "value": "yes"},
                {"label": "📝 Just Report", "value": "no"}
            ]
            state["step"] = "ask_apply_improvements"

        elif state["mode"] == "apply_report" and state["pptx_file"] and state["report_file"]:
            response["messages"].append({
                "type": "assistant",
                "content": f"Great! I've received:\n• **{state['pptx_filename']}**\n• **{state['report_filename']}**\n\nHow should I handle the improvements?"
            })
            response["buttons"] = [
                {"label": "🤖 Auto-apply All", "value": "auto"},
                {"label": "👁️ Review Each One", "value": "manual"}
            ]
            state["step"] = "ask_auto_apply"

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error handling upload: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route('/api/apply-from-report', methods=['POST'])
def apply_from_report():
    """
    Apply improvements from an existing report.

    Accepts:
    - pptx_file: PowerPoint file
    - report_file: Markdown report file
    - auto_apply: boolean
    - improvement_scope: string
    - threshold: float
    """
    try:
        # Validate files
        if 'pptx_file' not in request.files or 'report_file' not in request.files:
            return jsonify({"error": "Both PPTX and report files are required"}), 400

        pptx_file = request.files['pptx_file']
        report_file = request.files['report_file']

        if pptx_file.filename == '' or report_file.filename == '':
            return jsonify({"error": "No files selected"}), 400

        if not allowed_file(pptx_file.filename, {'pptx'}):
            return jsonify({"error": "PPTX file must be .pptx format"}), 400

        if not allowed_file(report_file.filename, {'md'}):
            return jsonify({"error": "Report file must be .md format"}), 400

        # Save uploaded files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        pptx_filename = secure_filename(pptx_file.filename)
        unique_pptx_filename = f"{timestamp}_{pptx_filename}"
        pptx_filepath = Path(app.config['UPLOAD_FOLDER']) / unique_pptx_filename
        pptx_file.save(str(pptx_filepath))

        report_filename = secure_filename(report_file.filename)
        unique_report_filename = f"{timestamp}_{report_filename}"
        report_filepath = Path(app.config['UPLOAD_FOLDER']) / unique_report_filename
        report_file.save(str(report_filepath))

        # Get options
        auto_apply = request.form.get('auto_apply', 'false').lower() == 'true'
        improvement_scope = request.form.get('improvement_scope', 'both')
        threshold = float(request.form.get('threshold', 7.0))

        # Create evaluation ID
        eval_id = f"apply_{timestamp}"

        # Get session configuration before starting thread
        config = get_session_config()

        # Store evaluation info
        evaluations[eval_id] = {
            "status": "running",
            "filepath": str(pptx_filepath),
            "report_filepath": str(report_filepath),
            "messages": [],
            "results": None
        }

        # Run apply-from-report in background thread
        def run_apply():
            try:
                # Apply configuration to environment (without accessing session)
                os.environ["LLM_PROVIDER"] = config["provider"]
                if config["provider"] == "openai":
                    os.environ["OPENAI_API_KEY"] = config["openai_api_key"]
                    os.environ["OPENAI_MODEL"] = config["openai_model"]
                else:
                    os.environ["OLLAMA_MODEL"] = config["ollama_model"]

                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": f"🔄 Applying improvements from **{report_filename}** to **{pptx_filename}**..."
                })

                # Create progress callback to report to frontend
                def progress_callback(msg: str):
                    evaluations[eval_id]["messages"].append({
                        "type": "assistant",
                        "content": msg
                    })

                result = apply_improvements_from_report(
                    pptx_path=str(pptx_filepath),
                    report_path=str(report_filepath),
                    threshold=threshold,
                    auto_apply=auto_apply,
                    improvement_scope=improvement_scope,
                    progress_callback=progress_callback,
                )

                # Format results
                improved_path = result.get('improved_pptx_path')
                improvements_applied = result.get('improvements_applied', 0)
                improvements_rejected = result.get('improvements_rejected', 0)
                improvements_skipped = result.get('improvements_skipped', 0)
                errors = result.get('improvement_errors', 0)

                # Token usage
                total_tokens = result.get('total_tokens', 0)
                input_tokens = result.get('total_input_tokens', 0)
                output_tokens = result.get('total_output_tokens', 0)

                evaluations[eval_id]["status"] = "completed"
                evaluations[eval_id]["results"] = {
                    "improved_path": improved_path,
                    "improvements_applied": improvements_applied,
                    "improvements_rejected": improvements_rejected,
                    "improvements_skipped": improvements_skipped,
                    "errors": errors,
                    "total_tokens": total_tokens,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                }

                # Add completion message
                msg = f"✅ **Improvements Applied!**\n\n"
                msg += f"**Applied:** {improvements_applied} slides\n\n"

                if improvements_rejected > 0:
                    msg += f"**Rejected:** {improvements_rejected} slides\n\n"
                if improvements_skipped > 0:
                    msg += f"**Skipped:** {improvements_skipped} slides\n\n"
                if errors > 0:
                    msg += f"**Errors:** {errors} slides\n\n"

                msg += f"**Token Usage:** {total_tokens:,} total ({input_tokens:,} input + {output_tokens:,} output)\n\n"

                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": msg
                })

            except Exception as e:
                logger.error(f"Apply from report failed: {e}", exc_info=True)
                evaluations[eval_id]["status"] = "failed"
                evaluations[eval_id]["error"] = str(e)
                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": f"❌ **Error:** {str(e)}"
                })

        thread = threading.Thread(target=run_apply)
        thread.daemon = True
        thread.start()

        return jsonify({
            "eval_id": eval_id,
            "message": "Apply from report started"
        })

    except Exception as e:
        logger.error(f"Error starting apply from report: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route('/api/evaluate', methods=['POST'])
def evaluate():
    """
    Evaluate a PowerPoint presentation.

    Accepts:
    - pptx_file: PowerPoint file
    - apply_feedback: boolean
    - threshold: float
    - auto_apply: boolean
    """
    try:
        # Validate file
        if 'pptx_file' not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files['pptx_file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        if not allowed_file(file.filename, {'pptx'}):
            return jsonify({"error": "Only .pptx files are allowed"}), 400

        # Save uploaded file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_filename = f"{timestamp}_{filename}"
        filepath = Path(app.config['UPLOAD_FOLDER']) / unique_filename
        file.save(str(filepath))

        # Get options
        apply_feedback = request.form.get('apply_feedback', 'false').lower() == 'true'
        threshold = float(request.form.get('threshold', 7.0))
        auto_apply = request.form.get('auto_apply', 'false').lower() == 'true'
        improvement_scope = request.form.get('improvement_scope', 'both')

        # Generate output path
        output_md = filepath.parent / f"{filepath.stem}_evaluation.md"

        # Create evaluation ID
        eval_id = f"eval_{timestamp}"

        # Get session configuration before starting thread
        config = get_session_config()

        # Store evaluation info
        evaluations[eval_id] = {
            "status": "running",
            "filepath": str(filepath),
            "output_md": str(output_md),
            "messages": [],
            "results": None
        }

        # Run evaluation in background thread
        def run_eval():
            try:
                # Apply configuration to environment (without accessing session)
                os.environ["LLM_PROVIDER"] = config["provider"]
                if config["provider"] == "openai":
                    os.environ["OPENAI_API_KEY"] = config["openai_api_key"]
                    os.environ["OPENAI_MODEL"] = config["openai_model"]
                else:
                    os.environ["OLLAMA_MODEL"] = config["ollama_model"]

                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": f"🔍 Starting evaluation of **{filename}**..."
                })

                # Create progress callback to report to frontend
                def progress_callback(msg: str):
                    evaluations[eval_id]["messages"].append({
                        "type": "assistant",
                        "content": msg
                    })

                final_state = run_evaluation(
                    pptx_path=str(filepath),
                    output_path=str(output_md),
                    apply_feedback=apply_feedback,
                    threshold=threshold,
                    auto_apply=auto_apply,
                    improvement_scope=improvement_scope,
                    progress_callback=progress_callback,
                )

                # Format results
                slides_count = len(final_state.get('slides', []))
                report_path = final_state.get('report_file_path')

                # Presentation score
                pres_eval = final_state.get('presentation_evaluation')
                pres_score = pres_eval.average_presentation_score if pres_eval else None

                # Average slide scores
                evaluations_dict = final_state.get('slide_evaluations', {})
                if evaluations_dict:
                    content_scores = [e.average_slide_score for e in evaluations_dict.values() if e.average_slide_score]
                    notes_scores = [e.average_notes_score for e in evaluations_dict.values() if e.average_notes_score]
                    avg_content = sum(content_scores) / len(content_scores) if content_scores else 0
                    avg_notes = sum(notes_scores) / len(notes_scores) if notes_scores else 0
                else:
                    avg_content = 0
                    avg_notes = 0

                # Token usage
                total_tokens = final_state.get('total_tokens', 0)
                input_tokens = final_state.get('total_input_tokens', 0)
                output_tokens = final_state.get('total_output_tokens', 0)

                # Improvement results
                improved_path = final_state.get('improved_pptx_path')
                improvements_applied = final_state.get('improvements_applied', 0)

                evaluations[eval_id]["status"] = "completed"
                evaluations[eval_id]["results"] = {
                    "slides_count": slides_count,
                    "report_path": report_path,
                    "presentation_score": pres_score,
                    "avg_content_score": avg_content,
                    "avg_notes_score": avg_notes,
                    "total_tokens": total_tokens,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "improved_path": improved_path,
                    "improvements_applied": improvements_applied,
                }

                # Add completion message
                msg = f"✅ **Evaluation Complete!**\n\n"
                msg += f"📊 **Evaluated {slides_count} slides**\n\n"

                if pres_score:
                    msg += f"**Overall Presentation Score:** {pres_score:.1f}/10\n\n"

                msg += f"**Average Slide Content:** {avg_content:.1f}/10\n\n"
                msg += f"**Average Speaker Notes:** {avg_notes:.1f}/10\n\n"

                msg += f"**Token Usage:** {total_tokens:,} total ({input_tokens:,} input + {output_tokens:,} output)\n\n"

                if improved_path:
                    msg += f"**🎉 Applied {improvements_applied} improvements!**\n\n"

                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": msg
                })

            except Exception as e:
                logger.error(f"Evaluation failed: {e}", exc_info=True)
                evaluations[eval_id]["status"] = "failed"
                evaluations[eval_id]["error"] = str(e)
                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": f"❌ **Error:** {str(e)}"
                })

        thread = threading.Thread(target=run_eval)
        thread.daemon = True
        thread.start()

        return jsonify({
            "eval_id": eval_id,
            "message": "Evaluation started"
        })

    except Exception as e:
        logger.error(f"Error starting evaluation: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route('/api/status/<eval_id>', methods=['GET'])
def get_status(eval_id):
    """Get status of an ongoing evaluation."""
    if eval_id not in evaluations:
        return jsonify({"error": "Evaluation not found"}), 404

    eval_data = evaluations[eval_id]

    return jsonify({
        "status": eval_data["status"],
        "messages": eval_data["messages"],
        "results": eval_data.get("results"),
        "error": eval_data.get("error")
    })


@app.route('/api/download/report/<eval_id>', methods=['GET'])
def download_report(eval_id):
    """Download the evaluation report."""
    if eval_id not in evaluations:
        return jsonify({"error": "Evaluation not found"}), 404

    eval_data = evaluations[eval_id]
    report_path = eval_data.get("output_md")

    if not report_path or not Path(report_path).exists():
        return jsonify({"error": "Report not found"}), 404

    return send_file(report_path, as_attachment=True, download_name=Path(report_path).name)


@app.route('/api/download/improved/<eval_id>', methods=['GET'])
def download_improved(eval_id):
    """Download the improved presentation."""
    if eval_id not in evaluations:
        return jsonify({"error": "Evaluation not found"}), 404

    eval_data = evaluations[eval_id]

    if not eval_data.get("results") or not eval_data["results"].get("improved_path"):
        return jsonify({"error": "No improved presentation available"}), 404

    improved_path = eval_data["results"]["improved_path"]

    if not Path(improved_path).exists():
        return jsonify({"error": "Improved file not found"}), 404

    return send_file(improved_path, as_attachment=True, download_name=Path(improved_path).name)


def main():
    """Run the web server."""
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    logger.info(f"Starting web server on http://localhost:{port}")
    logger.info(f"LLM Provider: {os.environ.get('LLM_PROVIDER', 'openai')}")

    app.run(host='0.0.0.0', port=port, debug=debug)


if __name__ == '__main__':
    main()
