"""interview_coach package.

`InterviewService` is imported lazily: it pulls in chromadb / pypdf / google-genai, which
are slow to import. Steering Mode (flow_12-14) never needs them, so it starts instantly.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from interview_coach.flow_10_service import InterviewService

__all__ = ["InterviewService"]


def __getattr__(name: str) -> Any:
    if name == "InterviewService":
        from interview_coach.flow_10_service import InterviewService

        return InterviewService
    raise AttributeError(f"module 'interview_coach' has no attribute {name!r}")
