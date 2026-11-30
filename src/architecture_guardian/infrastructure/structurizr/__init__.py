"""Structurizr adapter and JSON mapper."""

from architecture_guardian.infrastructure.structurizr.loader import StructurizrArchitectureLoader
from architecture_guardian.infrastructure.structurizr.mapper import JsonWorkspaceMapper

__all__ = ["JsonWorkspaceMapper", "StructurizrArchitectureLoader"]
