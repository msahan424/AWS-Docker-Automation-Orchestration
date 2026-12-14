# AWS Docker Automation & Orchestration

A menu-driven Python CLI developed on AWS EC2 (Amazon Linux 2023) to automate Docker container, image and Swarm secret management and demonstrate multi-container communication using Docker Compose.

## Architecture

```mermaid
flowchart LR
    User[Python CLI] --> SDK[Docker Python SDK]
    SDK --> Engine[Docker Engine]
    User --> Compose[Docker Compose]
    Browser[HTTP client] -->|8080| Nginx[NGINX reverse proxy]
    Nginx -->|8081| Commander[Redis Commander]
    Commander -->|6379| Redis[Redis]
    Compose --> Nginx
    Compose --> Commander
    Compose --> Redis
```

## Features

- List running and stopped containers, launch containers and execute commands synchronously.
- List and create Docker Swarm secrets using randomly generated values.
- List images, inspect image history and remove images.
- Generate a Dockerfile from a Python script, build an image, run it and capture output and exit status.
- Generate and launch a three-service Compose scenario, inspect logs and perform an HTTP connectivity check.
- Tear down the Compose scenario and associated resources.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | CLI entry point and menu actions |
| `docker_manager.py` | Docker SDK operations |
| `script_image_builder.py` | Temporary Dockerfile and image build workflow |
| `compose_scenario.py` | Compose generation, startup, validation and cleanup |
| `menu.py` | Menu controller and exception handling |
| `utils.py` | Compose discovery, HTTP checks and helper functions |
| `app.py` | Example script for container builds |
| `compose_scenario/` | Compose YAML and NGINX configuration |

## Getting started

Prerequisites: Python 3, Docker Engine running, Docker Compose, and permission to access the Docker daemon. Run in an isolated lab environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
docker info
docker compose version
python3 main.py
```

For Swarm secret operations only, initialize a lab Swarm manager if one is not already available: `docker swarm init`.

## Menu options

| Option | Operation |
|---|---|
| 1 | List all containers |
| 2 | Run a container |
| 3 | Execute a command inside a running container |
| 4–5 | List and create Swarm secrets |
| 6–8 | List images, inspect history and remove images |
| 9 | Build and run a Python script |
| 10 | Launch Compose scenario and inspect connectivity |
| 11 | Stop and remove Compose scenario |
| 0 | Exit |

## Validation and scope

The original lab report records successful container operations, secret creation, a Python script container build, Compose startup and an HTTP 200 response through NGINX. The uploaded Python source files were syntax-checked during packaging, but the live Docker environment was not rerun. Kubernetes automation is outside this repository's scope.

## Security and limitations

- The original Compose configuration publishes port 8080 on all host interfaces without application authentication. Restrict access to a trusted lab network using the host firewall and AWS security group; do not expose Redis Commander publicly.
- The CLI has Docker daemon access, which is highly privileged. Only run trusted images and scripts.
- Option 11 uses `down -v`, which can delete Compose volumes. Use only in a disposable lab.
- Python 2.7 support is retained from the original assignment for historical compatibility; it is end-of-life and should not be used for new deployments.
- Image tags and the Docker SDK dependency are not pinned to immutable tested versions. A short fixed startup delay may not be sufficient for every environment.

## Skills demonstrated

AWS EC2, Linux, Python, Docker SDK, Docker Compose, Docker Swarm, NGINX, Redis, container networking, troubleshooting and infrastructure automation.
