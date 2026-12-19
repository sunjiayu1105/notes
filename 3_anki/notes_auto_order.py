"""Anki add-on entry point. Install alongside anki_java_schedule.py as __init__.py."""
import traceback

import aqt
from aqt import gui_hooks
from aqt.utils import tooltip

from .anki_java_schedule import PRESET, TARGET, new_card_order

ACTION = "按学科、日期和题号整理 notes 新卡"


def in_notes(name):
    return name == TARGET or name.startswith(TARGET + "::")


def prepare(col):
    selected = col.decks.current()
    if selected["dyn"] or not in_notes(selected["name"]):
        return False

    decks = [deck for deck in col.decks.all_names_and_ids(include_filtered=False)
             if in_notes(deck.name)]
    root = next((deck for deck in decks if deck.name == TARGET), None)
    if not root:
        return False
    preset_id = col.decks.get(root.id)["conf"]
    if col.decks.get_config(preset_id)["name"] != PRESET:
        return False

    # New subdecks may start on Default. Respect custom presets and daily overrides.
    children = []
    for deck in decks:
        if deck.id != root.id:
            child = col.decks.get(deck.id)
            if child["conf"] == 1 and preset_id != 1:
                children.append(child)

    ids, start, ordered = new_card_order(col, decks)
    if ordered and not children:
        return False

    mark = col.add_custom_undo_entry(ACTION)
    try:
        for child in children:
            child["conf"] = preset_id
            col.decks.update_dict(child)
            if col.decks.get(child["id"])["conf"] != preset_id:
                raise RuntimeError("子牌组预设校验失败")
        if not ordered:
            col.sched.reposition_new_cards(
                ids, starting_from=start, step_size=1,
                randomize=False, shift_existing=False,
            )
            actual, _, sorted_ok = new_card_order(col, decks)
            if actual != ids or not sorted_ok:
                raise RuntimeError("新卡位置校验失败")
    except Exception:
        col.merge_undo_entries(mark)
        if col.undo_status().last_step == mark:
            col.undo()
        raise
    col.merge_undo_entries(mark)
    return True


def before_study(new_state, old_state):
    # Finish before overview counts or the reviewer request the first card.
    if new_state not in ("overview", "review") or not aqt.mw.col:
        return
    try:
        prepare(aqt.mw.col)
    except Exception:
        traceback.print_exc()
        tooltip("notes 自动排序失败，请按《复习计划与脚本执行指南》第 3 节检查排程。")


gui_hooks.state_will_change.append(before_study)
