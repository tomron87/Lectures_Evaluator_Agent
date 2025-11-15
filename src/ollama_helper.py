"""
Ollama helper module for managing local LLM operations.

This module provides utilities for:
- Checking if Ollama is running
- Listing available models
- Pulling models automatically
- Validating Ollama configuration
"""

import logging
import os
import subprocess
import time
from typing import List, Optional

import requests

logger = logging.getLogger(__name__)


class OllamaHelper:
    """Helper class for managing Ollama local LLM operations."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        auto_pull: bool = True,
    ):
        """
        Initialize Ollama helper.

        Args:
            base_url: Ollama API base URL (defaults to OLLAMA_BASE_URL env var or http://localhost:11434)
            model: Model name to use (defaults to OLLAMA_MODEL env var)
            auto_pull: Whether to auto-pull models if not available (defaults to OLLAMA_AUTO_PULL env var)
        """
        self.base_url = base_url or os.environ.get(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )
        self.model = model or os.environ.get("OLLAMA_MODEL", "llama3.1:8b")

        auto_pull_env = os.environ.get("OLLAMA_AUTO_PULL", "true").lower()
        self.auto_pull = auto_pull if auto_pull is not None else auto_pull_env in ("true", "1", "yes")

        logger.info(f"Ollama helper initialized: {self.base_url}, model: {self.model}")

    def is_ollama_running(self) -> bool:
        """
        Check if Ollama is running and accessible.

        Returns:
            True if Ollama is running, False otherwise
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.debug(f"Ollama not accessible: {e}")
            return False

    def list_local_models(self) -> List[str]:
        """
        Get list of locally available Ollama models.

        Returns:
            List of model names

        Raises:
            Exception: If Ollama is not running or request fails
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            response.raise_for_status()

            data = response.json()
            models = [model["name"] for model in data.get("models", [])]

            logger.debug(f"Found {len(models)} local models: {models}")
            return models
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to list Ollama models: {e}")

    def is_model_available(self, model_name: Optional[str] = None) -> bool:
        """
        Check if a specific model is available locally.

        Args:
            model_name: Model name to check (defaults to self.model)

        Returns:
            True if model is available, False otherwise
        """
        model_name = model_name or self.model

        try:
            local_models = self.list_local_models()
            return model_name in local_models
        except Exception as e:
            logger.error(f"Failed to check model availability: {e}")
            return False

    def pull_model(self, model_name: Optional[str] = None) -> bool:
        """
        Pull (download) a model from Ollama library.

        Args:
            model_name: Model name to pull (defaults to self.model)

        Returns:
            True if pull succeeded, False otherwise

        Note:
            This can take several minutes for large models.
            Progress is logged as the download proceeds.
        """
        model_name = model_name or self.model

        logger.info(f"Pulling Ollama model: {model_name}")
        logger.info("This may take several minutes for large models...")

        try:
            # Use streaming to show progress
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name},
                stream=True,
                timeout=3600,  # 1 hour timeout for large models
            )
            response.raise_for_status()

            # Process streaming response
            for line in response.iter_lines():
                if line:
                    import json
                    try:
                        status = json.loads(line)

                        # Log progress
                        if "status" in status:
                            if "total" in status and "completed" in status:
                                total = status["total"]
                                completed = status["completed"]
                                percent = (completed / total * 100) if total > 0 else 0
                                logger.info(f"  {status['status']}: {percent:.1f}%")
                            else:
                                logger.info(f"  {status['status']}")
                    except json.JSONDecodeError:
                        pass

            logger.info(f"Successfully pulled model: {model_name}")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to pull model: {e}")
            return False

    def ensure_model_available(self, model_name: Optional[str] = None) -> bool:
        """
        Ensure a model is available, pulling it if necessary.

        Args:
            model_name: Model name to ensure (defaults to self.model)

        Returns:
            True if model is available (or was successfully pulled), False otherwise
        """
        model_name = model_name or self.model

        # Check if model is already available
        if self.is_model_available(model_name):
            logger.info(f"Model already available: {model_name}")
            return True

        # If auto-pull is disabled, return False
        if not self.auto_pull:
            logger.error(
                f"Model '{model_name}' not found and auto-pull is disabled. "
                f"Please run: ollama pull {model_name}"
            )
            return False

        # Pull the model
        logger.warning(f"Model '{model_name}' not found locally. Pulling now...")
        return self.pull_model(model_name)

    def validate_setup(self) -> tuple[bool, str]:
        """
        Validate complete Ollama setup.

        Returns:
            Tuple of (is_valid, error_message)
            If is_valid is True, error_message is empty
            If is_valid is False, error_message contains the issue
        """
        # Check if Ollama is running
        if not self.is_ollama_running():
            return False, (
                "Ollama is not running. Please install and start Ollama.\n"
                "Install from: https://ollama.com\n"
                "Then run: ollama serve"
            )

        # Ensure model is available
        if not self.ensure_model_available():
            return False, (
                f"Model '{self.model}' is not available and could not be pulled.\n"
                f"Please manually pull it: ollama pull {self.model}"
            )

        return True, ""

    def get_api_base_url(self) -> str:
        """
        Get the base URL for Ollama's OpenAI-compatible API.

        Returns:
            OpenAI-compatible API base URL
        """
        # Ollama provides OpenAI-compatible API at /v1
        return f"{self.base_url}/v1"

    def get_model_info(self, model_name: Optional[str] = None) -> dict:
        """
        Get information about a model.

        Args:
            model_name: Model name (defaults to self.model)

        Returns:
            Dictionary with model information

        Raises:
            Exception: If request fails
        """
        model_name = model_name or self.model

        try:
            response = requests.post(
                f"{self.base_url}/api/show",
                json={"name": model_name},
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to get model info: {e}")


def is_ollama_installed() -> bool:
    """
    Check if Ollama is installed on the system.

    Returns:
        True if Ollama is installed, False otherwise
    """
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.returncode == 0
    except (subprocess.SubprocessError, FileNotFoundError):
        return False


def get_ollama_version() -> Optional[str]:
    """
    Get the installed Ollama version.

    Returns:
        Version string or None if not installed
    """
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return None
    except (subprocess.SubprocessError, FileNotFoundError):
        return None
