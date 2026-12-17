from __future__ import annotations

from mumacros.gui.action_history import ActionHistory, reorder_action_block


def _actions(*times):
    return [
        {"type": "wait", "time": float(value), "data": {"duration": 0.0, "name": name}}
        for name, value in zip("ABCDE", times)
    ]


def test_history_undo_redo_restores_independent_snapshots():
    history = ActionHistory(limit=2)
    before = _actions(0, 1, 2)
    history.push(before)
    current = _actions(0, 1, 3)

    restored = history.undo(current)
    assert restored == before
    assert history.can_redo
    restored[0]["data"]["name"] = "changed"
    redone = history.redo(current)
    assert redone == current


def test_history_respects_its_limit():
    history = ActionHistory(limit=2)
    for value in (1, 2, 3):
        history.push(_actions(0, value))
    assert history.undo(_actions(0, 4)) == _actions(0, 3)
    assert history.undo(_actions(0, 4)) == _actions(0, 2)
    assert history.undo(_actions(0, 4)) is None


def test_dragging_action_up_uses_following_time_minus_dtd():
    actions = _actions(0, 1, 2, 3, 4)
    result = reorder_action_block(actions, [2], insertion_index=1, default_time_difference=0.1)
    assert [item["data"]["name"] for item in result.actions] == list("ACBDE")
    assert result.actions[1]["time"] == 0.9
    assert result.selected_rows == [1]


def test_dragging_action_down_uses_previous_time_plus_dtd_not_next_minus_dtd():
    actions = _actions(0, 1, 2, 3, 4)
    result = reorder_action_block(actions, [2], insertion_index=4, default_time_difference=0.1)
    assert [item["data"]["name"] for item in result.actions] == list("ABDCE")
    assert result.actions[3]["time"] == 3.1
    assert result.selected_rows == [3]


def test_dragging_multiple_actions_preserves_block_order_and_spacing():
    actions = _actions(0, 1, 2, 3, 4)
    result = reorder_action_block(actions, [2, 3], insertion_index=1, default_time_difference=0.1)
    assert [item["data"]["name"] for item in result.actions] == list("ACDBE")
    assert result.actions[1]["time"] == 0.8
    assert result.actions[2]["time"] == 0.9


def test_noop_reorder_does_not_change_action_timestamps():
    actions = _actions(0, 1, 2)
    result = reorder_action_block(actions, [1], insertion_index=2, default_time_difference=0.1)
    assert result.actions == actions
