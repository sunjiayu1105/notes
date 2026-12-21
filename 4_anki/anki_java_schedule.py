"""在 Anki 26.09.2 的牌组列表页，通过调试控制台运行。"""

import json
import re
import tempfile
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

from anki import buildinfo, deck_config_pb2 as dc
from anki.collection import Collection

TARGET = "notes"
DAILY_NEW_CARDS = 9999
PRESET = "Java 面试题 · 分阶段复习 · " + TARGET
ACTION = "配置 Java 面试题排程"

# 学习和重新学习按秒排程，正常复习按天排程。
RULE = r"""
function schedule(state, days) {
    const normal = state.normal;
    const learning = normal?.learning ?? normal?.relearning?.learning;
    if (learning) {
        learning.scheduledSecs = days * 86400;
    } else if (normal?.review) {
        normal.review.scheduledDays = days;
    }
}

// 只有正常复习按上次排定的天数分档。新卡、学习中、重新学习中共用短间隔。
const review = states.current.normal?.review;
const stages = [
    {max: 3,        hard: 2,  good: 7,  easy: 10},
    {max: 7,        hard: 3,  good: 10, easy: 14},
    {max: 10,       hard: 5,  good: 14, easy: 21},
    {max: 14,       hard: 7,  good: 21, easy: 25},
    {max: 21,       hard: 10, good: 25, easy: 30},
    {max: Infinity, hard: 14, good: 30, easy: 30}
];
const intervals = review
    ? stages.find(stage => review.scheduledDays <= stage.max)
    : {hard: 1, good: 3, easy: 7};

schedule(states.again, 1);
schedule(states.hard, intervals.hard);
schedule(states.good, intervals.good);
schedule(states.easy, intervals.easy);
"""


def customizer(previous):
    deck = json.dumps(TARGET)
    marker = f"// Java interview staged v6 {deck}\n"
    guard = f"if (ctx.deckName === {deck} || ctx.deckName.startsWith({deck} + '::')) {{\n"
    prefix = marker + guard + RULE + "\n} else {\n"
    if previous.startswith(prefix):
        return previous

    # 替换旧版目标牌组规则，保留其他牌组的原始脚本。
    for version in ("12h v1", "12h v2", "12h v3", "fixed v4", "staged v5"):
        old_marker = f"// Java interview {version} {deck}\n"
        if previous.startswith(old_marker + guard):
            _, separator, fallback = previous.partition("\n} else {\n")
            if separator and fallback.endswith("\n}"):
                return prefix + fallback
    if previous.startswith("// Java interview "):
        raise RuntimeError("已有排程的版本、目标牌组或结构已变化，请先核对自定义排程")
    return prefix + previous + "\n}"


def configure(preset, defaults):
    options = preset.config
    options.new_per_day = DAILY_NEW_CARDS
    options.reviews_per_day = 9999
    options.new_per_day_minimum = 0
    options.learn_steps[:] = [1440]
    options.relearn_steps[:] = [1440]
    options.leech_threshold = 8
    options.leech_action = "LEECH_ACTION_TAG_ONLY"
    options.new_card_insert_order = "NEW_CARD_INSERT_ORDER_DUE"
    options.new_card_gather_priority = "NEW_CARD_GATHER_PRIORITY_LOWEST_POSITION"
    options.new_card_sort_order = "NEW_CARD_SORT_ORDER_NO_SORT"
    options.new_mix = "REVIEW_MIX_AFTER_REVIEWS"
    options.interday_learning_mix = "REVIEW_MIX_AFTER_REVIEWS"
    options.review_order = "REVIEW_CARD_ORDER_DECK_THEN_DAY"
    options.maximum_review_interval = 30
    options.desired_retention = 0.88
    options.fsrs_params_4.clear()
    options.fsrs_params_5.clear()
    options.fsrs_params_6[:] = defaults.config.fsrs_params_6


def deck_order(name):
    parts = name.split("::")
    subject = re.sub(r"^\d+_", "", parts[1].casefold()) if len(parts) > 1 else ""
    priority = {"ai": 0, "java": 1}.get(subject, 2)
    for part in parts[1:]:
        full_date = re.fullmatch(r"(\d{4})[-.](\d{1,2})[-.](\d{1,2})", part)
        if full_date:
            return priority, 0, tuple(map(int, full_date.groups()))
        # 旧牌组没有年份，按月日排在完整日期之后。
        month_day = re.fullmatch(r"(\d{1,2})月(\d{1,2})日", part)
        if month_day:
            return priority, 1, tuple(map(int, month_day.groups()))
    return priority, 2, ()


def new_card_order(col, targets):
    decks = {deck.id: deck_order(deck.name) for deck in targets}
    placeholders = ",".join("?" for _ in decks)
    rows = col.db.all(f"""
        SELECT c.did, c.id, c.nid, c.ord, c.due, substr(n.flds, 1, instr(n.flds || char(31), char(31)) - 1)
        FROM cards c JOIN notes n ON n.id = c.nid
        WHERE c.type = 0 AND c.queue = 0 AND c.odid = 0
          AND c.did IN ({placeholders})
    """, *decks)
    cards = []
    for did, cid, nid, ordinal, position, question in rows:
        question = question.strip()
        number = re.match(r"\d+", question)
        # 同一笔记的多个模板共享新卡位置，按笔记分组。
        key = (decks[did], int(number[0]) if number else float("inf"),
               question, nid, ordinal)
        cards.append((key, cid, position, nid))
    cards.sort()
    ids = [card[1] for card in cards]
    ordered = all(
        left[2] < right[2] or (left[2] == right[2] and left[3] == right[3])
        for left, right in zip(cards, cards[1:])
    )
    start = min((card[2] for card in cards), default=1)
    return ids, start, ordered


def matches(col, targets, preset, script):
    for deck in targets:
        data = col._backend.get_deck_configs_for_update(deck.id)
        current = data.current_deck
        actual = next(item.config for item in data.all_config
                      if item.config.id == current.config_id)
        if actual.name != PRESET or actual.config != preset.config or current.limits.ListFields():
            return False
        if not (data.fsrs and data.new_cards_ignore_review_limit
                and data.card_state_customizer == script):
            return False
    return col.get_preferences().scheduling.learn_ahead_secs == 0


def backup_before_install(col, folder):
    backup = Path(tempfile.mkdtemp(prefix="java-anki-", dir=folder))
    try:
        if not col.create_backup(backup_folder=str(backup), force=True, wait_for_completion=True):
            # 集合没有变化时，Anki 即使收到强制备份请求也可能跳过。
            # 使用当前连接生成一致的数据库快照，再让 Anki 从快照打包。
            with tempfile.TemporaryDirectory(dir=backup) as work:
                snapshot = Path(work) / "collection.anki2"
                col.db.execute("VACUUM INTO ?", str(snapshot))
                with closing(Collection(str(snapshot))) as clone:
                    if not clone.create_backup(
                        backup_folder=str(backup), force=True, wait_for_completion=True
                    ):
                        raise RuntimeError("Anki 未能从快照创建备份，已停止配置")

        packages = list(backup.glob("*.colpkg"))
        if len(packages) != 1:
            raise RuntimeError("无法确定本次生成的备份文件，已停止配置")
        package = packages[0]
        with ZipFile(package) as archive:
            if archive.getinfo("collection.anki21b").file_size == 0 or archive.testzip():
                raise RuntimeError("集合备份校验失败，已停止配置")
        return package
    except Exception:
        if not any(backup.iterdir()):
            backup.rmdir()
        raise


def install(col, folder):
    if (buildinfo.version, buildinfo.buildhash) != ("26.09.2", "bb0dd6d1"):
        raise RuntimeError("请使用 Anki 26.09.2 (bb0dd6d1)")
    decks = col.decks.all_names_and_ids(include_filtered=False)
    targets = [d for d in decks if d.name == TARGET or d.name.startswith(TARGET + "::")]
    root = next((d for d in targets if d.name == TARGET), None)
    if not root:
        raise RuntimeError("找不到普通牌组 " + TARGET + "，请检查脚本顶部的 TARGET")

    backend = col._backend
    data = backend.get_deck_configs_for_update(root.id)
    preset = dc.DeckConfig()
    existing = next((item.config for item in data.all_config
                     if item.config.name == PRESET), None)
    if existing:
        if any(col.decks.get(d.id)["conf"] == existing.id for d in decks if d not in targets):
            raise RuntimeError("同名预设被其他牌组使用，请更换 PRESET")
        preset.CopyFrom(existing)
    else:
        source = next(item.config for item in data.all_config
                      if item.config.id == data.current_deck.config_id)
        preset.config.CopyFrom(source.config)
        preset.name = PRESET
    configure(preset, data.defaults)
    script = customizer(data.card_state_customizer)
    configure_decks = not matches(col, targets, preset, script)
    ids, start, ordered = new_card_order(col, targets)
    if not configure_decks and ordered:
        return None
    prefs = col.get_preferences()
    package = backup_before_install(col, folder)
    print("执行前集合备份", package)

    def save(deck_id, config, mode):
        backend.update_deck_configs(
            target_deck_id=deck_id, configs=[config], removed_config_ids=[],
            mode=mode, card_state_customizer=script,
            limits=dc.DeckConfigsForUpdate.CurrentDeck.Limits(),
            new_cards_ignore_review_limit=True, fsrs=True, fsrs_reschedule=False,
            apply_all_parent_limits=data.apply_all_parent_limits,
            fsrs_health_check=data.fsrs_health_check,
        )

    mark = col.add_custom_undo_entry(ACTION)
    try:
        if configure_decks:
            save(root.id, preset, dc.UPDATE_DECK_CONFIGS_MODE_APPLY_TO_CHILDREN)
            # 子牌组可能有单独的每日上限或保留率，清除这些覆盖值。
            for deck in targets:
                child = backend.get_deck_configs_for_update(deck.id)
                if child.current_deck.limits.ListFields():
                    saved = next(item.config for item in child.all_config if item.config.name == PRESET)
                    save(deck.id, saved, dc.UPDATE_DECK_CONFIGS_MODE_NORMAL)
            if prefs.scheduling.learn_ahead_secs:
                prefs.scheduling.learn_ahead_secs = 0
                col.set_preferences(prefs)
        if not ordered:
            col.sched.reposition_new_cards(
                ids, starting_from=start, step_size=1,
                randomize=False, shift_existing=False,
            )
            actual_ids, _, in_order = new_card_order(col, targets)
            if actual_ids != ids or not in_order:
                raise RuntimeError("新卡顺序回读校验失败")
        if not matches(col, targets, preset, script):
            raise RuntimeError("配置回读校验失败")
    except Exception:
        col.merge_undo_entries(mark)
        if col.undo_status().last_step == mark:
            col.undo()
        raise
    col.merge_undo_entries(mark)
    return package


def main():
    from aqt import mw
    from aqt.utils import askUser, showInfo

    if mw.state != "deckBrowser":
        raise RuntimeError("请先回到牌组列表页")
    message = (
        f"将为 {TARGET} 及全部子牌组统一预设，清除单独的上限和保留率，"
        f"使用默认 FSRS 参数。每日新卡上限 {DAILY_NEW_CARDS}，复习上限 9999。"
        "先复习到期旧卡，再处理到期的跨天学习卡，最后学新卡。"
        "新卡先学 AI，再学 Java，各学科内按日期和题号升序排列。复习按牌组和到期日排列。"
        "学习和重新学习按 1、1、3、7 天安排，正常复习分六档，最长 30 天。\n\n"
        "整个集合将启用 FSRS、新卡忽略复习上限、提前学习 0 分钟。"
        "现有自定义脚本仅在其他牌组执行。\n\n是否备份并应用？"
    )
    if askUser(message):
        try:
            package = install(mw.col, mw.pm.profileFolder())
        finally:
            mw.reset()
        if package:
            showInfo(f"配置已通过校验。请从 {TARGET} 父牌组开始学习。\n备份位置\n{package}")
        else:
            showInfo("当前配置已经符合要求。")


if __name__ == "__main__":
    main()
