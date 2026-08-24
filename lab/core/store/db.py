"""Standard MACHINE ledger for the student runtime — schema SHARED by every mission.

L1 refactor (12/7): class Trace is COMPOSED from 6 mixins (sessions/comments/templates/query/feedback/
grades) + TraceBase (store/base.py: connection, _migrate, event, module symbols). The `Trace` API is
UNCHANGED — every caller `trace.method(...)` stays the same. See the corresponding module for each table.

norm_tool_name is re-exported from store.base to keep the old import `from store.db import Trace, norm_tool_name`.
"""
from __future__ import annotations

from store.base import TraceBase, norm_tool_name  # noqa: F401 (re-export norm_tool_name)
from store.comments import CommentsMixin
from store.feedback import FeedbackMixin
from store.grades import GradesMixin
from store.query import QueryMixin
from store.round_notes import RoundNotesMixin
from store.sessions import SessionsMixin
from store.templates import TemplatesMixin


class Trace(SessionsMixin, CommentsMixin, TemplatesMixin, QueryMixin,
            FeedbackMixin, GradesMixin, RoundNotesMixin, TraceBase):
    """Machine ledger — composes every mixin on top of TraceBase. Don't add methods here; to change
    a method, edit it in the corresponding table module."""
