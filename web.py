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


def allowed_file(filename, allowed_extensions):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


@app.route('/')
def index():
    """Render the main chat interface."""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get current LLM configuration."""
    provider = os.environ.get("LLM_PROVIDER", "openai").lower()

    if provider == "openai":
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    else:
        model = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")

    return jsonify({
        "provider": provider,
        "model": model,
        "deployment": "Cloud" if provider == "openai" else "Local"
    })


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
                evaluations[eval_id]["messages"].append({
                    "type": "assistant",
                    "content": f"🔍 Starting evaluation of **{filename}**..."
                })

                final_state = run_evaluation(
                    pptx_path=str(filepath),
                    output_path=str(output_md),
                    apply_feedback=apply_feedback,
                    threshold=threshold,
                    auto_apply=auto_apply,
                    improvement_scope=improvement_scope,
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
