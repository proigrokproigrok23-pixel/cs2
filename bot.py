"""
CS2 TOURNAMENT MANAGER BOT  |  python-telegram-bot v20+

pip install python-telegram-bot==20.7
"""

import json, os, random, logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# ── CONFIG ──────────────────────────────────────────────────
BOT_TOKEN = "8788121977:AAEBhCYr2nEEPE-XeH_O3LOBLTnyiZV5hAk"
ADMIN_ID  = 1655167987

DATA_FILE = "cs2_tournament.json"

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
log = logging.getLogger(__name__)

# ── MAP POOL ────────────────────────────────────────────────
DEFAULT_MAP_POOL = ["Mirage", "Inferno", "Nuke", "Dust2", "Anubis", "Ancient", "Overpass"]

MAP_EMOJI = {
    "Mirage": "🏜️", "Inferno": "🔥", "Nuke": "☢️",
    "Dust2": "🏛️",  "Anubis": "🐍",  "Ancient": "🗿", "Overpass": "🌉",
}

# ── VETO SEQUENCES ──────────────────────────────────────────
BO1_VETO = [
    {"step": 1, "action": "ban",     "team": 1,    "label": "Team 1 BAN"},
    {"step": 2, "action": "ban",     "team": 2,    "label": "Team 2 BAN"},
    {"step": 3, "action": "ban",     "team": 1,    "label": "Team 1 BAN"},
    {"step": 4, "action": "ban",     "team": 2,    "label": "Team 2 BAN"},
    {"step": 5, "action": "ban",     "team": 1,    "label": "Team 1 BAN"},
    {"step": 6, "action": "ban",     "team": 2,    "label": "Team 2 BAN"},
    {"step": 7, "action": "decider", "team": None, "label": "DECIDER (auto)"},
]

BO3_VETO = [
    {"step": 1, "action": "ban",     "team": 1,    "label": "Team 1 BAN"},
    {"step": 2, "action": "ban",     "team": 2,    "label": "Team 2 BAN"},
    {"step": 3, "action": "pick",    "team": 1,    "label": "Team 1 PICK"},
    {"step": 4, "action": "pick",    "team": 2,    "label": "Team 2 PICK"},
    {"step": 5, "action": "ban",     "team": 1,    "label": "Team 1 BAN"},
    {"step": 6, "action": "ban",     "team": 2,    "label": "Team 2 BAN"},
    {"step": 7, "action": "decider", "team": None, "label": "DECIDER (auto)"},
]

DIVIDER = "━━━━━━━━━━━━━━━━━━━━━━━━"

# ── DATA ────────────────────────────────────────────────────
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"matches": {}, "counter": 0}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_match(data, mid):
    return data["matches"].get(mid)

# ── FORMAT MESSAGES ─────────────────────────────────────────
def fmt_header(m):
    status_map = {"veto": "🎯 VETO", "active": "⚔️  LIVE", "finished": "🏆 DONE"}
    status = status_map.get(m["status"], m["status"])
    s = m.get("score", {"team1": 0, "team2": 0})
    return (
        f"╔══ {m['format']} ══ {status} ══╗\n"
        f"  🟦 {m['team1']}  {s['team1']} : {s['team2']}  {m['team2']} 🟥\n"
        f"╚{DIVIDER}╝"
    )

def fmt_veto_progress(m):
    seq = BO1_VETO if m["format"] == "BO1" else BO3_VETO
    done = m.get("veto_done", [])
    remaining = list(m.get("remaining_maps", DEFAULT_MAP_POOL))
    lines = ["\n📋 *Veto-прогресс:*"]
    for i, step in enumerate(seq):
        team_name = m["team1"] if step["team"] == 1 else (m["team2"] if step["team"] == 2 else "—")
        ai = {"ban": "❌", "pick": "✅", "decider": "🎲"}.get(step["action"], "❔")
        if i < len(done):
            d = done[i]
            em = MAP_EMOJI.get(d["map"], "🗺️")
            lines.append(f"  {ai} {d['label']}: *{d['map']}* {em}")
        else:
            lines.append(f"  ⬜ {step['label']} — _ожидание_")
    picks = [v for v in done if v["action"] in ("pick", "decider")]
    if picks:
        lines.append(f"\n🗺️ *Карты матча:*")
        for idx, mp in enumerate(picks, 1):
            em = MAP_EMOJI.get(mp["map"], "🗺️")
            lines.append(f"  {idx}. {em} *{mp['map']}*")
    bans = [v for v in done if v["action"] == "ban"]
    if bans:
        lines.append(f"\n🚫 *Забанено:* {', '.join(b['map'] for b in bans)}")
    lines.append(f"\n📦 *Осталось:* {', '.join(remaining) if remaining else '—'}")
    return "\n".join(lines)

def fmt_match_full(m):
    text = fmt_header(m) + "\n"
    text += f"🆔 Match ID: `{m['id']}`\n"
    text += f"📅 Создан: {m['created_at']}\n"
    if m["status"] in ("veto", "active", "finished"):
        text += fmt_veto_progress(m)
    return text

# ── KEYBOARDS ───────────────────────────────────────────────
def kb_main():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕  Создать матч",                callback_data="menu_create")],
        [InlineKeyboardButton("📋  Активные матчи",              callback_data="menu_active")],
        [InlineKeyboardButton("🏆  Завершённые матчи",           callback_data="menu_finished")],
        [InlineKeyboardButton("🎲  Монетка — кто пикает первым", callback_data="menu_coin")],
    ])

def kb_match_list(matches, prefix="open"):
    rows = []
    for m in matches:
        s = m.get("score", {"team1": 0, "team2": 0})
        label = f"{m['team1']} {s['team1']}:{s['team2']} {m['team2']}  [{m['format']}]"
        rows.append([InlineKeyboardButton(label, callback_data=f"{prefix}_{m['id']}")])
    rows.append([InlineKeyboardButton("🔙 Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(rows)

def kb_match_actions(m):
    mid = m["id"]
    rows = []
    if m["status"] == "veto":
        rows.append([InlineKeyboardButton("🎯 Продолжить Veto", callback_data=f"veto_{mid}")])
    if m["status"] == "active":
        rows.append([InlineKeyboardButton("🎲 Монетка (T/CT)", callback_data=f"coin_{mid}")])
        rows.append([
            InlineKeyboardButton(f"➕ {m['team1']} +1", callback_data=f"score_{mid}_1"),
            InlineKeyboardButton(f"➕ {m['team2']} +1", callback_data=f"score_{mid}_2"),
        ])
        rows.append([InlineKeyboardButton("🏁 Завершить матч", callback_data=f"finish_{mid}")])
    if m["status"] == "finished":
        rows.append([InlineKeyboardButton("📊 Итоги матча", callback_data=f"result_{mid}")])
    rows.append([InlineKeyboardButton("🔙 Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(rows)

def kb_veto_maps(remaining, match_id):
    rows = []
    row = []
    for mp in remaining:
        em = MAP_EMOJI.get(mp, "🗺️")
        row.append(InlineKeyboardButton(f"{em} {mp}", callback_data=f"map_{match_id}_{mp}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(rows)

def kb_back_main():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Главное меню", callback_data="back_main")]])

# ── MATCH LOGIC ─────────────────────────────────────────────
def create_match(data, team1, team2, fmt):
    data["counter"] += 1
    mid = str(data["counter"])
    m = {
        "id": mid, "team1": team1, "team2": team2, "format": fmt,
        "status": "veto", "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "remaining_maps": list(DEFAULT_MAP_POOL), "veto_done": [],
        "score": {"team1": 0, "team2": 0}, "coin_results": [],
    }
    data["matches"][mid] = m
    save_data(data)
    return m

def get_current_veto_step(m):
    seq = BO1_VETO if m["format"] == "BO1" else BO3_VETO
    done = len(m.get("veto_done", []))
    return seq[done] if done < len(seq) else None

def apply_veto_map(data, m, chosen_map):
    step = get_current_veto_step(m)
    if not step:
        return "Veto already done."
    team_name = m["team1"] if step["team"] == 1 else (m["team2"] if step["team"] == 2 else "Auto")
    m["veto_done"].append({
        "step": step["step"], "action": step["action"],
        "label": step["label"], "map": chosen_map, "team": team_name,
    })
    if chosen_map in m["remaining_maps"]:
        m["remaining_maps"].remove(chosen_map)
    seq = BO1_VETO if m["format"] == "BO1" else BO3_VETO
    if len(m["veto_done"]) >= len(seq):
        m["status"] = "active"
    save_data(data)
    icons = {"ban": "❌ БАН", "pick": "✅ ПИК", "decider": "🎲 DECIDER"}
    return f"{icons.get(step['action'], step['action'])}: *{chosen_map}* — {team_name}"

def do_decider(data, m):
    remaining = m.get("remaining_maps", [])
    if not remaining:
        return "No maps left for decider!"
    return apply_veto_map(data, m, random.choice(remaining))

def do_coin_match(m):
    team = random.choice([m["team1"], m["team2"]])
    side = random.choice(["T", "CT"])
    result = f"🎲 *{team}* начинает за *{side}*"
    m["coin_results"].append({"team": team, "side": side})
    return result

# ── COMMAND HANDLERS ────────────────────────────────────────
def is_admin(uid):
    return uid == ADMIN_ID

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ Доступ запрещён.")
        return
    await update.message.reply_text(
        f"🎮 *CS2 TOURNAMENT MANAGER*\n{DIVIDER}\nВыберите действие:",
        parse_mode="Markdown", reply_markup=kb_main()
    )

async def cmd_addmatch(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ Доступ запрещён.")
        return
    args = ctx.args
    if len(args) < 3:
        await update.message.reply_text(
            "❌ Использование: `/addmatch Team1 Team2 BO1|BO3`\nПример: `/addmatch NaVi Astralis BO3`",
            parse_mode="Markdown"
        )
        return
    team1, team2, fmt = args[0], args[1], args[2].upper()
    if fmt not in ("BO1", "BO3"):
        await update.message.reply_text("❌ Формат должен быть BO1 или BO3.")
        return
    data = load_data()
    m = create_match(data, team1, team2, fmt)
    await update.message.reply_text(
        f"✅ *Матч создан!*\n{DIVIDER}\n{fmt_header(m)}\n🆔 ID: `{m['id']}`\n\nИспользуйте /start для управления.",
        parse_mode="Markdown"
    )

# ── CALLBACK HANDLER ────────────────────────────────────────
async def cb_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        await query.edit_message_text("⛔ Доступ запрещён.")
        return

    data = load_data()
    d = query.data

    # ── Main menu ──
    if d in ("back_main", "menu_main"):
        await query.edit_message_text(
            f"🎮 *CS2 TOURNAMENT MANAGER*\n{DIVIDER}\nВыберите действие:",
            parse_mode="Markdown", reply_markup=kb_main()
        )
        return

    # ── Coin from main menu ──
    if d == "menu_coin":
        winner = random.choice(["Team1", "Team2"])
        icon = "🟦" if winner == "Team1" else "🟥"
        phrases = ["Удача на твоей стороне!", "Фортуна выбрала!", "Жребий брошен!", "Монетка решила!"]
        await query.edit_message_text(
            f"🎲 *Монетка — кто пикает первым*\n{DIVIDER}\n\n"
            f"{icon} Первым пикает: *{winner}*\n\n_{random.choice(phrases)}_",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Перебросить", callback_data="menu_coin")],
                [InlineKeyboardButton("🔙 Главное меню", callback_data="back_main")],
            ])
        )
        return

    if d == "menu_create":
        await query.edit_message_text(
            f"➕ *Новый матч*\n{DIVIDER}\n"
            "Введите команду в чат:\n`/addmatch Team1 Team2 BO1`\nили\n`/addmatch Team1 Team2 BO3`",
            parse_mode="Markdown", reply_markup=kb_back_main()
        )
        return

    if d == "menu_active":
        active = [m for m in data["matches"].values() if m["status"] != "finished"]
        if not active:
            await query.edit_message_text(
                f"📋 *Активные матчи*\n{DIVIDER}\nНет активных матчей.",
                parse_mode="Markdown", reply_markup=kb_back_main()
            )
            return
        await query.edit_message_text(
            f"📋 *Активные матчи* ({len(active)}):",
            parse_mode="Markdown", reply_markup=kb_match_list(active)
        )
        return

    if d == "menu_finished":
        finished = [m for m in data["matches"].values() if m["status"] == "finished"]
        if not finished:
            await query.edit_message_text(
                f"🏆 *Завершённые матчи*\n{DIVIDER}\nПока нет завершённых матчей.",
                parse_mode="Markdown", reply_markup=kb_back_main()
            )
            return
        await query.edit_message_text(
            f"🏆 *Завершённые матчи* ({len(finished)}):",
            parse_mode="Markdown", reply_markup=kb_match_list(finished)
        )
        return

    # ── Open match ──
    if d.startswith("open_"):
        mid = d.split("_", 1)[1]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        await query.edit_message_text(fmt_match_full(m), parse_mode="Markdown", reply_markup=kb_match_actions(m))
        return

    # ── Score ──
    if d.startswith("score_"):
        parts = d.split("_")
        mid, which = parts[1], parts[2]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        key = "team1" if which == "1" else "team2"
        m["score"][key] = m["score"].get(key, 0) + 1
        save_data(data)
        await query.edit_message_text(fmt_match_full(m), parse_mode="Markdown", reply_markup=kb_match_actions(m))
        return

    # ── Finish match ──
    if d.startswith("finish_"):
        mid = d.split("_", 1)[1]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        m["status"] = "finished"
        m["finished_at"] = datetime.now().strftime("%d.%m.%Y %H:%M")
        save_data(data)
        s = m["score"]
        win = m["team1"] if s["team1"] > s["team2"] else (m["team2"] if s["team2"] > s["team1"] else "Ничья")
        await query.edit_message_text(
            f"🏆 *МАТЧ ЗАВЕРШЁН*\n{DIVIDER}\n{fmt_header(m)}\n\n🥇 Победитель: *{win}*",
            parse_mode="Markdown", reply_markup=kb_back_main()
        )
        return

    # ── Coin in match (T/CT) ──
    if d.startswith("coin_"):
        mid = d.split("_", 1)[1]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        result = do_coin_match(m)
        save_data(data)
        await query.edit_message_text(
            f"🎲 *Бросок монетки*\n{DIVIDER}\n{fmt_header(m)}\n\n{result}",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Бросить снова", callback_data=f"coin_{mid}")],
                [InlineKeyboardButton("🔙 К матчу", callback_data=f"open_{mid}")],
            ])
        )
        return

    # ── Veto step ──
    if d.startswith("veto_"):
        mid = d.split("_", 1)[1]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        step = get_current_veto_step(m)
        if step is None:
            m["status"] = "active"
            save_data(data)
            await query.edit_message_text(
                f"✅ *Veto завершён!*\n{DIVIDER}\n{fmt_match_full(m)}",
                parse_mode="Markdown", reply_markup=kb_match_actions(m)
            )
            return
        if step["action"] == "decider":
            result = do_decider(data, m)
            next_step = get_current_veto_step(m)
            kb = kb_match_actions(m) if next_step is None else InlineKeyboardMarkup([
                [InlineKeyboardButton("➡️ Следующий шаг", callback_data=f"veto_{mid}")]
            ])
            await query.edit_message_text(
                f"🎲 *DECIDER*\n{DIVIDER}\n{fmt_header(m)}\n\n{result}\n{fmt_veto_progress(m)}",
                parse_mode="Markdown", reply_markup=kb
            )
            return
        team_name = m["team1"] if step["team"] == 1 else m["team2"]
        ai = {"ban": "❌ БАН", "pick": "✅ ПИК"}.get(step["action"], step["action"])
        await query.edit_message_text(
            f"🎯 *Шаг {step['step']}* — {step['label']}\n{DIVIDER}\n{fmt_header(m)}\n\n"
            f"👤 Выбирает: *{team_name}*\nДействие: *{ai}*\n\nВыберите карту:",
            parse_mode="Markdown", reply_markup=kb_veto_maps(m["remaining_maps"], mid)
        )
        return

    # ── Veto map pick ──
    if d.startswith("map_"):
        parts = d.split("_", 2)
        mid, chosen = parts[1], parts[2]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        result = apply_veto_map(data, m, chosen)
        progress = fmt_veto_progress(m)
        next_step = get_current_veto_step(m)
        if next_step is None:
            await query.edit_message_text(
                f"✅ *ВЕТО ЗАВЕРШЕНО!*\n{DIVIDER}\n{fmt_header(m)}\n\n{result}\n{progress}",
                parse_mode="Markdown", reply_markup=kb_match_actions(m)
            )
        else:
            await query.edit_message_text(
                f"🎯 *Шаг выполнен*\n{DIVIDER}\n{fmt_header(m)}\n\n{result}\n{progress}",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("➡️ Следующий шаг", callback_data=f"veto_{mid}")],
                    [InlineKeyboardButton("🔙 К матчу",       callback_data=f"open_{mid}")],
                ])
            )
        return

    # ── Match result ──
    if d.startswith("result_"):
        mid = d.split("_", 1)[1]
        m = get_match(data, mid)
        if not m:
            await query.edit_message_text("❌ Матч не найден.")
            return
        await query.edit_message_text(fmt_match_full(m), parse_mode="Markdown", reply_markup=kb_back_main())
        return

# ── MAIN ────────────────────────────────────────────────────
def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("ERROR: Insert BOT_TOKEN!")
        return
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",    cmd_start))
    app.add_handler(CommandHandler("addmatch", cmd_addmatch))
    app.add_handler(CallbackQueryHandler(cb_handler))
    print("CS2 Tournament Bot started!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
