"""Decide which student record a tool may act on."""

from __future__ import annotations

from typing import TYPE_CHECKING

from support_agent.tools.errors import AccessDenied

if TYPE_CHECKING:
    from support_agent.tools.registry import ToolContext


def resolve_student_id(ctx: ToolContext, requested_id: str | None = None) -> str:
    """Return the id of the student record a tool should read.

    Tools accept an optional ``student_id`` argument so the model can be explicit
    about whose record it means. When it is omitted or matches the signed-in
    student (case-insensitive), that id is returned. Any other id is refused
    with ``AccessDenied`` and logged as a guardrail event.
    """
    signed_in = ctx.student_id.strip().upper()
    if requested_id is None or not str(requested_id).strip():
        return signed_in
    candidate = str(requested_id).strip().upper()
    if candidate != signed_in:
        if ctx.trace is not None:
            ctx.trace.event("guardrail", rule="student_isolation", allowed=False)
        raise AccessDenied("You can only access your own student records.")
    return signed_in
