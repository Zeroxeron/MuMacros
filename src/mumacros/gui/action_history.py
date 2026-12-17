"""Undo/redo snapshots and deterministic action-list reordering helpers."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Iterable


class ActionHistory:
    """Bounded snapshot history for macro-list editing operations."""

    def __init__(self, limit: int = 100):
        self.limit = max(1, int(limit))
        self._undo: list[list[dict[str, Any]]] = []
        self._redo: list[list[dict[str, Any]]] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def push(self, actions: list[dict[str, Any]]) -> None:
        self._undo.append(copy.deepcopy(actions))
        if len(self._undo) > self.limit:
            del self._undo[0]
        self._redo.clear()

    def undo(self, current: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
        if not self._undo:
            return None
        self._redo.append(copy.deepcopy(current))
        return self._undo.pop()

    def redo(self, current: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
        if not self._redo:
            return None
        self._undo.append(copy.deepcopy(current))
        return self._redo.pop()

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()


@dataclass(frozen=True)
class ReorderResult:
    actions: list[dict[str, Any]]
    selected_rows: list[int]


def reorder_action_block(
    actions: list[dict[str, Any]],
    source_rows: Iterable[int],
    insertion_index: int,
    default_time_difference: float,
) -> ReorderResult:
    """Move selected rows and assign times relative to the movement direction.

    Moving up anchors the block to the following action (``next - dtd`` per
    action); moving down anchors it to the preceding action (``previous +
    dtd``). This distinction is intentional and matches the editor's ordering
    semantics.
    """
    rows = sorted({int(row) for row in source_rows if 0 <= int(row) < len(actions)})
    if not rows:
        return ReorderResult(copy.deepcopy(actions), [])

    dtd = float(default_time_difference)
    if dtd < 0:
        dtd = 0.0

    moved_pairs = [(row, copy.deepcopy(actions[row])) for row in rows]
    remaining_pairs = [
        (index, copy.deepcopy(action))
        for index, action in enumerate(actions)
        if index not in set(rows)
    ]
    insertion_index = max(0, min(len(actions), int(insertion_index)))
    adjusted_index = insertion_index - sum(row < insertion_index for row in rows)
    adjusted_index = max(0, min(len(remaining_pairs), adjusted_index))

    final_pairs = (
        remaining_pairs[:adjusted_index]
        + moved_pairs
        + remaining_pairs[adjusted_index:]
    )
    if [original_index for original_index, _action in final_pairs] == list(range(len(actions))):
        return ReorderResult(copy.deepcopy(actions), rows)

    moving_up = adjusted_index < rows[0]
    result = [action for _original_index, action in final_pairs]
    moved = [action for _original_index, action in moved_pairs]
    following_index = adjusted_index + len(moved)

    if moving_up:
        if following_index < len(result):
            start_time = max(
                0.0,
                float(result[following_index]["time"]) - dtd * len(moved),
            )
        elif adjusted_index > 0:
            start_time = float(result[adjusted_index - 1]["time"]) + dtd
        else:
            start_time = 0.0
    else:
        if adjusted_index > 0:
            start_time = float(result[adjusted_index - 1]["time"]) + dtd
        elif following_index < len(result):
            start_time = max(
                0.0,
                float(result[following_index]["time"]) - dtd * len(moved),
            )
        else:
            start_time = 0.0

    for offset, action in enumerate(moved):
        action["time"] = start_time + dtd * offset
        result[adjusted_index + offset] = action

    selected_rows = list(range(adjusted_index, adjusted_index + len(moved)))
    return ReorderResult(result, selected_rows)
