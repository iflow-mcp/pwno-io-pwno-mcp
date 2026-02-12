"""
Python execution tools for Pwno MCP

Provides tools for running Python scripts with a shared virtual environment
preconfigured with common security research packages.
"""

import logging
import os
import subprocess
import tempfile
import json
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class PythonTools:
    """Tools for Python script execution with a shared preconfigured venv"""

    # Common packages for security research
    DEFAULT_PACKAGES = [
        "requests",
        "numpy",
        "ipython",
        "hexdump",
        "pwntools",
    ]

    def __init__(self):
        """
        Initialize Python tools with a single shared venv.
        """
        self.workspace_dir = os.path.join(
            tempfile.gettempdir(), "pwno_python_workspace"
        )
        os.makedirs(self.workspace_dir, exist_ok=True)
        self.venv_path = os.path.join(self.workspace_dir, "shared_venv")
        logger.info(f"Python workspace initialized at: {self.workspace_dir}")

        # Check for TEST_MODE to skip venv initialization
        test_mode = os.getenv("TEST_MODE", "").lower() == "true"

        if test_mode:
            logger.info("TEST_MODE enabled: skipping Python venv initialization")
            self.venv_path = None
        else:
            # Initialize the shared venv
            self._initialize_venv()

    def _initialize_venv(self):
        """
        Initialize the shared venv and install default packages.
        * This will avoid initalizing if the venv already exists (Dockerfile)
        """
        if not os.path.exists(self.venv_path):
            logger.info("Creating shared Python environment...")

            # Create venv using UV
            cmd = ["uv", "venv", self.venv_path]
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                logger.info("Installing default packages...")
                # Install default packages
                install_cmd = [
                    "uv",
                    "pip",
                    "install",
                    "--python",
                    self.venv_path,
                ] + self.DEFAULT_PACKAGES
                install_result = subprocess.run(
                    install_cmd, capture_output=True, text=True
                )

                if install_result.returncode == 0:
                    logger.info("Default packages installed successfully")
                else:
                    logger.warning(
                        f"Some packages failed to install: {install_result.stderr}"
                    )
            else:
                logger.error(f"Failed to create venv: {result.stderr}")
        else:
            logger.info("Using existing shared Python environment")

    def execute_script(
        self,
        script_path: str,
        args: Optional[List[str]] = None,
        cwd: Optional[str] = None,
        timeout: float = 300.0,
    ) -> Dict[str, Any]:
        """
        Execute a Python script with the shared venv.

        Args:
            script_path: Path to the Python script.
            args: List of arguments to pass to the script.
            cwd: Working directory for execution.
            timeout: Maximum execution time in seconds.

        Returns:
            Dict with execution result, stdout, stderr, and exit code.
        """
        if self.venv_path is None:
            return {
                "success": False,
                "error": "Python venv not available (TEST_MODE enabled)",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

        if not os.path.exists(script_path):
            return {
                "success": False,
                "error": f"Script not found: {script_path}",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

        python_exe = os.path.join(self.venv_path, "bin", "python")
        if not os.path.exists(python_exe):
            python_exe = os.path.join(self.venv_path, "Scripts", "python.exe")

        cmd = [python_exe, script_path]
        if args:
            cmd.extend(args)

        try:
            result = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Script execution timed out after {timeout} seconds",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

    def execute_code(
        self,
        code: str,
        cwd: Optional[str] = None,
        timeout: float = 300.0,
    ) -> Dict[str, Any]:
        """
        Execute Python code dynamically.

        Args:
            code: Python source code to run.
            cwd: Working directory for execution.
            timeout: Maximum execution time in seconds.

        Returns:
            Dict with execution result, stdout, stderr, and exit code.
        """
        if self.venv_path is None:
            return {
                "success": False,
                "error": "Python venv not available (TEST_MODE enabled)",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

        python_exe = os.path.join(self.venv_path, "bin", "python")
        if not os.path.exists(python_exe):
            python_exe = os.path.join(self.venv_path, "Scripts", "python.exe")

        try:
            result = subprocess.run(
                [python_exe, "-c", code],
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Code execution timed out after {timeout} seconds",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

    def install_packages(
        self, packages: List[str], upgrade: bool = False
    ) -> Dict[str, Any]:
        """
        Install additional Python packages in the shared venv.

        Args:
            packages: List of package names to install.
            upgrade: Whether to upgrade existing packages.

        Returns:
            Dict with installation result.
        """
        if self.venv_path is None:
            return {
                "success": False,
                "error": "Python venv not available (TEST_MODE enabled)",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

        python_exe = os.path.join(self.venv_path, "bin", "python")
        if not os.path.exists(python_exe):
            python_exe = os.path.join(self.venv_path, "Scripts", "python.exe")

        pip_exe = os.path.join(self.venv_path, "bin", "pip")
        if not os.path.exists(pip_exe):
            pip_exe = os.path.join(self.venv_path, "Scripts", "pip.exe")

        cmd = ["uv", "pip", "install", "--python", self.venv_path]
        if upgrade:
            cmd.append("--upgrade")
        cmd.extend(packages)

        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

    def get_installed_packages(self) -> Dict[str, Any]:
        """
        List all packages installed in the shared venv.

        Returns:
            Dict with list of installed packages.
        """
        if self.venv_path is None:
            return {
                "success": False,
                "error": "Python venv not available (TEST_MODE enabled)",
                "packages": [],
            }

        python_exe = os.path.join(self.venv_path, "bin", "python")
        if not os.path.exists(python_exe):
            python_exe = os.path.join(self.venv_path, "Scripts", "python.exe")

        pip_exe = os.path.join(self.venv_path, "bin", "pip")
        if not os.path.exists(pip_exe):
            pip_exe = os.path.join(self.venv_path, "Scripts", "pip.exe")

        try:
            result = subprocess.run(
                [pip_exe, "list", "--format=json"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                packages = json.loads(result.stdout)
                return {
                    "success": True,
                    "packages": packages,
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr,
                    "packages": [],
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "packages": [],
            }