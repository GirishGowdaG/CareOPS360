# Docker commands and lifecycle

Use [the guarded checks](runtime-verification.md) first. Local discovery uses `docker --version`, `docker compose version --short`, `docker context show` and a targeted context inspection. Only a verified local named pipe is permitted. The script pins server requests to that pipe and requests selected fields from `docker version` and `docker info`.

A pull downloads image layers. An image is a reusable template. The run command creates a container from the template, starts its process and returns the process exit code. The official [hello-world image](https://hub.docker.com/_/hello-world) has an explicit [linux tag](https://github.com/docker-library/official-images/blob/master/library/hello-world) checked 2026-12-26. That tag can change. No digest is claimed.

Equivalent commands after local verification, shown for learning:

```powershell
docker run --rm --network none --read-only --cap-drop ALL docker.io/library/hello-world:linux
docker compose -p careops360-smoke -f infra/compose/compose.smoke.yaml config --quiet
```

The image prints Hello from Docker! and exits. Exit zero is the expected outcome. The --rm option removes the stopped container. The image remains cached. Compose describes services in YAML and groups them by project. The wrapper creates a unique project name per run, uses one-off run with --rm and checks for remaining containers.

Networks connect containers and published ports can expose services. Volumes keep data beyond a container's lifetime. This smoke service has no network connectivity, published ports, mounts or volumes. No long-running health check is needed. Avoid global cleanup operations.
