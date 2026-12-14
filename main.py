from __future__ import annotations

"""
main.py
-------
Entry point for the MA2 Docker automation tool.

This file wires together the core “service” classes:
- DockerManager: Docker SDK operations (containers/images/secrets)
- ScriptImageBuilder: builds a Docker image from a user-provided Python script (auto Dockerfile)
- ComposeScenario: runs/stops a hardcoded docker-compose scenario (Requirement 3)
- Menu: simple CLI menu wrapper

Notes / prerequisites:
- Docker must be installed and running on the host.
- For secrets (Swarm), Docker Swarm must be initialised: `docker swarm init`
- For compose scenario, Docker Compose must be available: `docker compose version`
"""

from docker_manager import DockerManager
from script_image_builder import ScriptImageBuilder
from compose_scenario import ComposeScenario
from menu import Menu


def main() -> None:
    # Instantiate the "service layer" objects.
    # Keeping these as separate classes helps avoid code duplication and keeps logic testable.
    docker_mgr = DockerManager()
    builder = ScriptImageBuilder()
    scenario = ComposeScenario()

    # Create the interactive CLI menu.
    menu = Menu("Docker Tool (MA2)")

    # --- Menu action handlers (thin wrappers around DockerManager/Builder/Scenario) ---

    def list_containers() -> None:
        """Requirement 1: List all containers, including stopped/exited."""
        cs = docker_mgr.list_containers(all_containers=True)
        if not cs:
            print("No containers found.")
            return

        print("ID\t\tNAME\t\tIMAGE\t\tSTATUS")
        for c in cs:
            # `short_id` is easier to read than full container id
            print(f"{c.short_id}\t{c.name}\t{c.image}\t{c.status}")

    def run_container() -> None:
        """Requirement 1: Run a container, user specifies image."""
        image = input("Image (e.g., nginx:1.28.0-perl): ").strip()
        cid = docker_mgr.run_container(image)
        print(f"Started container: {cid}")

    def exec_cmd() -> None:
        """
        Requirement 1: Execute a command in a running container.
        The DockerManager implementation should ensure:
        - user can select from running containers
        - command runs synchronously (waits until finished)
        - exit code + output are returned
        """
        cmd = input("Command (e.g., nginx -v): ").strip()
        code, out = docker_mgr.exec_in_running_container(cmd)
        print(f"Exit code: {code}")
        print(out)

    def list_secrets() -> None:
        """Requirement 1: List all secrets (Docker Swarm secrets)."""
        secs = docker_mgr.list_secrets()
        if not secs:
            print("No secrets found.")
            return

        print("ID\t\tNAME")
        for s in secs:
            print(f"{s.short_id}\t{s.name}")

    def create_secret() -> None:
        """
        Requirement 1: Create a secret.
        The DockerManager implementation should generate secret bytes using Python's `secrets` module
        (per assignment requirements) and store it as a Swarm secret.
        """
        name = input("Secret name: ").strip()
        s = docker_mgr.create_secret(name)
        print(f"Created secret: {s.short_id} {s.name}")

    def list_images() -> None:
        """Requirement 1: List all Docker images available on the host."""
        imgs = docker_mgr.list_images()
        if not imgs:
            print("No images found.")
            return

        print("ID\t\tTAG")
        for i in imgs:
            print(f"{i.short_id}\t{i.tag}")

    def image_history() -> None:
        """Requirement 1: Show history (layers) of a user-specified image."""
        ref = input("Image name/id (e.g., nginx:1.28.0-perl): ").strip()
        hist = docker_mgr.image_history(ref)
        for line in hist:
            print(f"- {line}")

    def remove_image() -> None:
        """Requirement 1: Remove an image (optionally force)."""
        ref = input("Image name/id to remove: ").strip()
        force = input("Force remove? (y/N): ").strip().lower() == "y"
        docker_mgr.remove_image(ref, force=force)
        print(f"Removed image: {ref}")

    def build_run_script() -> None:
        """
        Requirement 2:
        - Ask user for script path (assumed in current directory)
        - Ask user for Python version (2.7 or 3.14)
        - Ask user for a new image name
        Then:
        - Auto-generate a Dockerfile
        - Build image
        - Run container
        - Print container output
        """
        script = input("Python script path (e.g., app.py): ").strip()
        pyver = input("Python version (2.7 or 3.14): ").strip()
        img = input("New image name (e.g., myscript:1.0): ").strip()

        code, out = builder.build_and_run(script, pyver, img)

        print("\n--- Container output ---")
        print(out)
        print(f"--- Exit code: {code} ---")

    def compose_up() -> None:
        """
        Requirement 3:
        Run a hardcoded docker-compose scenario (no user inputs).
        The scenario should demonstrate inter-container communication clearly (logs / HTTP check, etc.).
        """
        scenario.up()

    def compose_down() -> None:
        """
        Requirement 3 (cleanup):
        Stop and remove compose services (equivalent to `docker compose down -v`).
        """
        scenario.down()

    # --- Register menu options ---
    # Keeping menu wiring here makes the UI easy to change without touching the Docker logic.
    menu.add("1", "List all containers (including stopped/exited)", list_containers)
    menu.add("2", "Run a container (user provides image)", run_container)
    menu.add("3", "Exec command in running container (waits until finished)", exec_cmd)
    menu.add("4", "List secrets (Swarm)", list_secrets)
    menu.add("5", "Create secret (python secrets module)", create_secret)
    menu.add("6", "List images", list_images)
    menu.add("7", "Show image history", image_history)
    menu.add("8", "Remove image", remove_image)
    menu.add("9", "Build+Run from Python script (auto Dockerfile)", build_run_script)
    menu.add("10", "Run pre-defined docker-compose scenario (hardcoded)", compose_up)
    menu.add("11", "Stop/remove compose scenario (down -v)", compose_down)

    # Start the interactive loop (Menu handles prompting and dispatching).
    menu.run()
    print("Bye.")


if __name__ == "__main__":
    main()
