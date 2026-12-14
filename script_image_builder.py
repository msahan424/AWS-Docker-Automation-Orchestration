from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple

import docker
from docker.errors import APIError, BuildError


class ScriptImageBuilder:
    """
    Builds an image from a user python script by generating a Dockerfile,
    then runs the container and prints output.
    Uses a temporary build context to avoid hardcoding paths.
    """

    def __init__(self):
        self.client = docker.from_env()

    def _base_candidates(self, py_ver: str) -> List[str]:
        if py_ver == "2.7":
            return ["python:2.7-slim", "python:2.7"]
        if py_ver == "3.14":
            return ["python:3.14-slim", "python:3.14", "python:3.14-rc-slim", "python:3.14-rc"]
        raise ValueError("Python version must be 2.7 or 3.14")

    def build_and_run(
        self,
        script_path: str,
        py_ver: str,
        image_name: str,
        install_boto3_for_314: bool = True,
    ) -> Tuple[int, str]:
        if not script_path or not image_name:
            raise ValueError("Script path and image name are required.")

        script = Path(script_path)
        if not script.exists() or not script.is_file():
            raise ValueError(f"Script not found: {script_path}")

        tmpdir = Path(tempfile.mkdtemp(prefix="ma2_build_"))
        try:
            shutil.copyfile(script, tmpdir / "app.py")

            def write_dockerfile(base_img: str) -> None:
                install_lines = ""
                if py_ver == "3.14" and install_boto3_for_314:
                    install_lines = "RUN pip install --no-cache-dir boto3\n"

                dockerfile = (
                    f"FROM {base_img}\n"
                    "WORKDIR /app\n"
                    "COPY app.py /app/app.py\n"
                    f"{install_lines}"
                    'CMD ["python", "/app/app.py"]\n'
                )
                (tmpdir / "Dockerfile").write_text(dockerfile, encoding="utf-8")

            last_err: Optional[Exception] = None
            built = False

            for base in self._base_candidates(py_ver):
                write_dockerfile(base)
                try:
                    self.client.images.build(path=str(tmpdir), tag=image_name, rm=True, pull=True)
                    built = True
                    break
                except (BuildError, APIError) as e:
                    last_err = e

            if not built:
                raise RuntimeError(f"Build failed for all base candidates. Last error: {last_err}")

            container = self.client.containers.run(image_name, detach=True)
            try:
                res = container.wait()
                logs = container.logs(stdout=True, stderr=True)
                code = int(res.get("StatusCode", 1))
                return code, logs.decode("utf-8", errors="replace")
            finally:
                try:
                    container.remove(force=True)
                except Exception:
                    pass
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
