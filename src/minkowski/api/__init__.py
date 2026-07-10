"""FastAPI routers, one per resource."""

from minkowski.api import batches, uploads, videos

__all__ = ["batches", "uploads", "videos"]
