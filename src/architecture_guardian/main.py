"""ASGI entry point for Uvicorn."""

from architecture_guardian.bootstrap import create_application

app = create_application()
