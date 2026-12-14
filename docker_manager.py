from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

import docker
import secrets as py_secrets
from docker.errors import APIError, ImageNotFound

from utils import safe_decode, short_tag, pick_from_list


@dataclass
class ContainerInfo:
    short_id: str
    name: str
    image: str
    status: str


@dataclass
class ImageInfo:
    short_id: str
    tag: str


@dataclass
class SecretInfo:
    short_id: str
    name: str


class DockerManager:
    """
    Docker operations using Docker Python SDK (docker-py).
    Menu logic is separated for best practice and less duplication.
    """

    def __init__(self):
        self.client = docker.from_env()

    # -------- Containers --------

    def list_containers(self, all_containers: bool = True) -> List[ContainerInfo]:
        cs = self.client.containers.list(all=all_containers)
        result: List[ContainerInfo] = []
        for c in cs:
            tags = c.image.tags if c.image else []
            result.append(ContainerInfo(c.short_id, c.name, short_tag(tags), c.status))
        return result

    def run_container(self, image: str) -> str:
        if not image:
            raise ValueError("Image cannot be empty.")
        c = self.client.containers.run(image, detach=True)
        return c.short_id

    def exec_in_running_container(self, cmd: str) -> Tuple[int, str]:
        """
        Choose a running container and execute a command.
        Waits for command completion (assignment requirement).
        """
        if not cmd:
            raise ValueError("Command cannot be empty.")

        running = self.client.containers.list()
        if not running:
            raise RuntimeError("No running containers.")

        for i, c in enumerate(running, start=1):
            tags = c.image.tags if c.image else []
            print(f"{i}) {c.name} [{c.short_id}] {short_tag(tags)}")

        idx = pick_from_list(running, "Choose container #: ")
        if idx is None:
            raise ValueError("Invalid selection.")

        container = running[idx]
        res = container.exec_run(cmd, stdout=True, stderr=True)
        return res.exit_code, safe_decode(res.output)

    # -------- Secrets (Swarm) --------

    def list_secrets(self) -> List[SecretInfo]:
        try:
            secs = self.client.secrets.list()
            return [SecretInfo(s.id[:12], s.name) for s in secs]
        except APIError as e:
            raise RuntimeError(
                "Could not list secrets. Is Swarm enabled? Try: docker swarm init"
            ) from e

    def create_secret(self, name: str, nbytes: int = 32) -> SecretInfo:
        if not name:
            raise ValueError("Secret name cannot be empty.")
        data = py_secrets.token_urlsafe(nbytes).encode("utf-8")
        try:
            sec = self.client.secrets.create(name=name, data=data)
            return SecretInfo(sec.id[:12], name)
        except APIError as e:
            raise RuntimeError(
                "Could not create secret. Is Swarm enabled? Try: docker swarm init"
            ) from e

    # -------- Images --------

    def list_images(self) -> List[ImageInfo]:
        imgs = self.client.images.list()
        return [ImageInfo(img.short_id, short_tag(img.tags)) for img in imgs]

    def image_history(self, ref: str) -> List[str]:
        if not ref:
            raise ValueError("Image reference cannot be empty.")
        try:
            img = self.client.images.get(ref)
            hist = []
            for h in img.history():
                created_by = (h.get("CreatedBy") or "").strip()
                size = h.get("Size", 0)
                hist.append(f"{size} bytes | {created_by[:140]}")
            return hist
        except ImageNotFound as e:
            raise ValueError("Image not found.") from e
        except APIError as e:
            raise RuntimeError("Failed to read image history.") from e

    def remove_image(self, ref: str, force: bool = False) -> None:
        if not ref:
            raise ValueError("Image reference cannot be empty.")
        try:
            self.client.images.remove(image=ref, force=force, noprune=False)
        except ImageNotFound as e:
            raise ValueError("Image not found.") from e
        except APIError as e:
            raise RuntimeError(f"Failed to remove image: {ref}") from e
