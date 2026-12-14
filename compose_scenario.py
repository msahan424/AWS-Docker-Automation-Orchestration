from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Optional, Sequence

from utils import get_compose_cmd, http_get


class ComposeScenario:
    """
    Hardcoded compose scenario (NOT voting app).
    Services:
      - redis
      - redis-commander (connects to redis)
      - nginx reverse proxy (publishes :8080)
    Prints logs + performs local HTTP GET as proof of communication.
    """

    def __init__(self, scenario_dir: Optional[str] = None):
        self.scenario_dir = Path(scenario_dir) if scenario_dir else (Path.cwd() / "compose_scenario")
        self.compose_cmd: Optional[Sequence[str]] = get_compose_cmd()

    def ensure_available(self) -> None:
        if not self.compose_cmd:
            raise RuntimeError(
                "Compose not found. Install docker compose plugin or docker-compose."
            )

    def _write_files(self) -> None:
        self.scenario_dir.mkdir(parents=True, exist_ok=True)

        nginx_conf = """server {
  listen 80;
  location / {
    proxy_pass http://redis-commander:8081;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
  }
}
"""
        (self.scenario_dir / "default.conf").write_text(nginx_conf, encoding="utf-8")

        compose_yml = """version: "3.8"
services:
  redis:
    image: redis:alpine
    networks: [appnet]

  redis-commander:
    image: rediscommander/redis-commander:latest
    environment:
      - REDIS_HOSTS=local:redis:6379
    depends_on: [redis]
    networks: [appnet]

  nginx:
    image: nginx:alpine
    depends_on: [redis-commander]
    ports:
      - "8080:80"
    volumes:
      - ./default.conf:/etc/nginx/conf.d/default.conf:ro
    networks: [appnet]

networks:
  appnet:
"""
        (self.scenario_dir / "docker-compose.yml").write_text(compose_yml, encoding="utf-8")

    def up(self) -> None:
        self.ensure_available()
        self._write_files()

        subprocess.run(
            list(self.compose_cmd) + ["-f", "docker-compose.yml", "up", "-d"],
            cwd=str(self.scenario_dir),
            check=True,
        )

        time.sleep(3)

        subprocess.run(
            list(self.compose_cmd) + ["-f", "docker-compose.yml", "ps"],
            cwd=str(self.scenario_dir),
            check=False,
        )

        print("\n--- redis-commander logs (tail 40) ---")
        subprocess.run(
            list(self.compose_cmd) + ["-f", "docker-compose.yml", "logs", "--tail", "40", "redis-commander"],
            cwd=str(self.scenario_dir),
            check=False,
        )

        code, body = http_get("http://127.0.0.1:8080/", timeout_sec=5)
        print("\n--- Proof (nginx -> redis-commander) ---")
        print(f"GET http://127.0.0.1:8080/ => status={code}")
        print(body[:400])

    def down(self) -> None:
        self.ensure_available()
        if not (self.scenario_dir / "docker-compose.yml").exists():
            print("No compose_scenario found. Nothing to stop.")
            return

        subprocess.run(
            list(self.compose_cmd) + ["-f", "docker-compose.yml", "down", "-v"],
            cwd=str(self.scenario_dir),
            check=False,
        )
        print("Compose scenario stopped and removed.")
