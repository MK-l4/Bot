import json
import os
import re
from http.server import BaseHTTPRequestHandler
import requests

BOT_TOKEN = os.getenv("BOT_TOKEN", "9093061636:AAFQqnUwRA9g9xu2P67YBY_ap7J10xHudEY")
ADMIN_ID = int(os.getenv("ADMIN_ID", "5366832343"))
SUB_URL = "https://zero-sub-vpn-f7zn.vercel.app/api/sub?key=bunker2026"

DEFAULT_PROXIES = [
    {
        "type": "url",
        "label": "Прокси 1",
        "value": "https://t.me/webproxy?server=admin.prtw.ru%2Fmail%2Fu%2F0&secret=cN3gBfh1mhExYEovbVflUWLI",
    },
    {
        "type": "url",
        "label": "Прокси 2",
        "value": "https://t.me/proxy?server=80.47.31.106&port=443&secret=7mnomdiexo4iDKF3VXMisn9jaGVlc2VjcmFmdC5vbmxpbmU",
    },
    {
        "type": "url",
        "value": "https://t.me/proxy?server=redflag.yazaebalsyadelatproxy.uk&port=443&secret=7mnomdiexo4iDKF3VXMisn9yZWRmbGFwcm94eS5jYw",
        "label": "Прокси 3",
    },
]

API = f"https://api.telegram.org/bot{BOT_TOKEN}"
REDIS_URL = os.getenv("UPSTASH_REDIS_REST_URL", "").rstrip("/")
REDIS_TOKEN = os.getenv("UPSTASH_REDIS_REST_TOKEN", "")
MEM_STORE = {}


def tg(method: str, payload: dict):
    try:
        r = requests.post(f"{API}/{method}", json=payload, timeout=10)
        return r.json()
    except Exception:
        return {"ok": False}


def store_get(key: str):
    if REDIS_URL and REDIS_TOKEN:
        try:
            r = requests.get(
                f"{REDIS_URL}/get/{key}",
                headers={"Authorization": f"Bearer {REDIS_TOKEN}"},
                timeout=5,
            )
            data = r.json().get("result")
            return json.loads(data) if data else None
        except Exception:
            return None
    return MEM_STORE.get(key)


def store_set(key: str, value):
    raw = json.dumps(value, ensure_ascii=False)
    if REDIS_URL and REDIS_TOKEN:
        try:
            requests.post(
                f"{REDIS_URL}/set/{key}",
                headers={"Authorization": f"Bearer {REDIS_TOKEN}"},
                data=raw.encode("utf-8"),
                timeout=5,
            )
            return
        except Exception:
            pass
    MEM_STORE[key] = value


def main_keyboard():
    return [
        [{"text": "Подписка 📋", "callback_data": "sub"}],
        [{"text": "Прокси 🔥", "callback_data": "proxies"}],
        [{"text": "Поддержка 🆘", "callback_data": "support"}],
    ]


def admin_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "👥 Пользователи", "callback_data": "adm_users"}],
            [{"text": "📣 Рассылка", "callback_data": "adm_broadcast"}],
            [{"text": "✉️ Ответить по ID", "callback_data": "adm_reply"}],
            [
                {"text": "🚫 Бан", "callback_data": "adm_ban"},
                {"text": "✅ Разбан", "callback_data": "adm_unban"},
            ],
            [{"text": "➕ Добавить URL-кнопку", "callback_data": "adm_add_url"}],
            [{"text": "📋 Добавить инлайн-текст/копию", "callback_data": "adm_add_text"}],
            [{"text": "📃 Список кнопок", "callback_data": "adm_list_btns"}],
            [{"text": "❌ Удалить кнопку №", "callback_data": "adm_del_btn"}],
            [{"text": "♻️ Сбросить к базовым 3", "callback_data": "adm_reset_btns"}],
            [{"text": "🏠 На главную", "callback_data": "home"}],
        ]
    }


def start_text() -> str:
    return (
        "Привет 👋\n"
        "ZERO VPN 🆓\n"
        "Полностью бесплатный\n"
        "Обходит глушилки и помогает стабильно открывать нужные ресурсы даже при жёсткой фильтрации.\n\n"
        "Поддерживает импорт подписки в клиенты (v2rayNG, Hiddify, Happ и др.), быстрый старт без регистрации и резервные прокси."
    )


def delete_safe(chat_id: int, message_id: int):
    tg("deleteMessage", {"chat_id": chat_id, "message_id": message_id})


def send_main_menu(chat_id: int, text: str, extra_rows=None, parse_mode=None):
    rows = main_keyboard() + (extra_rows or [])
    payload = {"chat_id": chat_id, "text": text, "reply_markup": {"inline_keyboard": rows}}
    if parse_mode:
        payload["parse_mode"] = parse_mode
    tg("sendMessage", payload)


def get_users() -> dict:
    return store_get("users") or {}


def save_user(msg: dict):
    frm = msg.get("from") or {}
    uid = frm.get("id")
    if not uid:
        return
    users = get_users()
    key = str(uid)
    prev = users.get(key, {})
    users[key] = {
        "id": uid,
        "username": frm.get("username", ""),
        "first_name": frm.get("first_name", ""),
        "banned": prev.get("banned", False),
    }
    store_set("users", users)


def get_buttons() -> list:
    btns = store_get("proxy_buttons")
    if btns is None:
        store_set("proxy_buttons", DEFAULT_PROXIES)
        return [dict(x) for x in DEFAULT_PROXIES]
    return btns


def send_support_reply(chat_id: int, target_id: str, reply_text: str):
    clean = re.sub(r"\D", "", target_id or "")
    if not clean or not reply_text:
        tg("sendMessage", {"chat_id": chat_id, "text": "Формат: /reply 123456789 Текст", "reply_markup": admin_keyboard()})
        return
    res = tg("sendMessage", {"chat_id": int(clean), "text": f"💬 Ответ поддержки ZERO VPN:\n\n{reply_text}"})
    msg = f"Ответ отправлен {clean} ✅" if res.get("ok") else f"Ошибка отправки {clean}"
    tg("sendMessage", {"chat_id": chat_id, "text": msg, "reply_markup": admin_keyboard()})


def process_update(update: dict):
    if "callback_query" in update:
        cq = update["callback_query"]
        chat_id = cq["message"]["chat"]["id"]
        msg_id = cq["message"]["message_id"]
        uid = cq["from"]["id"]
        data = cq.get("data", "")
        tg("answerCallbackQuery", {"callback_query_id": cq["id"]})

        users = get_users()
        if uid != ADMIN_ID and users.get(str(uid), {}).get("banned"):
            return

        if data == "home":
            delete_safe(chat_id, msg_id)
            send_main_menu(chat_id, start_text())
        elif data == "sub":
            delete_safe(chat_id, msg_id)
            send_main_menu(chat_id, f"📋 Ваша подписка:\n\n`{SUB_URL}`", parse_mode="Markdown")
        elif data == "proxies":
            delete_safe(chat_id, msg_id)
            btns = get_buttons()
            rows = [
                [{"text": b["label"], "url": b["value"]}]
                if b.get("type") == "url"
                else [{"text": b["label"], "callback_data": f"btn_copy:{i}"}]
                for i, b in enumerate(btns)
            ]
            send_main_menu(chat_id, "🔥 Выберите прокси или действие:", rows)
        elif data.startswith("btn_copy:"):
            delete_safe(chat_id, msg_id)
            idx = int(data.split(":")[1])
            btns = get_buttons()
            item = btns[idx] if 0 <= idx < len(btns) else None
            if item:
                send_main_menu(chat_id, f"📌 {item['label']}\n\n`{item['value']}`", parse_mode="Markdown")
        elif data == "support":
            delete_safe(chat_id, msg_id)
            store_set(f"state:{uid}", {"mode": "support"})
            send_main_menu(chat_id, "🆘 Напишите сообщение для поддержки:", [[{"text": "❌ Отмена", "callback_data": "support_cancel"}]])
        elif data == "support_cancel":
            delete_safe(chat_id, msg_id)
            store_set(f"state:{uid}", None)
            send_main_menu(chat_id, start_text())
        elif uid == ADMIN_ID:
            if data == "adm_users":
                delete_safe(chat_id, msg_id)
                lines = [f"• {u['id']} @{u['username']} {'[BAN]' if u.get('banned') else ''}" for u in list(users.values())[-20:]]
                tg("sendMessage", {"chat_id": chat_id, "text": "Пользователи:\n" + ("\n".join(lines) or "Пусто"), "reply_markup": admin_keyboard()})
            elif data == "adm_broadcast":
                store_set(f"state:{uid}", {"mode": "broadcast"})
                tg("sendMessage", {"chat_id": chat_id, "text": "Текст рассылки:"})
            elif data == "adm_reply":
                store_set(f"state:{uid}", {"mode": "reply_id"})
                tg("sendMessage", {"chat_id": chat_id, "text": "Введите ID пользователя:"})
            elif data == "adm_ban":
                store_set(f"state:{uid}", {"mode": "ban"})
                tg("sendMessage", {"chat_id": chat_id, "text": "ID для бана:"})
            elif data == "adm_unban":
                store_set(f"state:{uid}", {"mode": "unban"})
                tg("sendMessage", {"chat_id": chat_id, "text": "ID для разбана:"})
            elif data == "adm_add_url":
                store_set(f"state:{uid}", {"mode": "add_url"})
                tg("sendMessage", {"chat_id": chat_id, "text": "Формат: Название | https://..."})
            elif data == "adm_add_text":
                store_set(f"state:{uid}", {"mode": "add_text"})
                tg("sendMessage", {"chat_id": chat_id, "text": "Формат: Название | текст"})
            elif data == "adm_list_btns":
                delete_safe(chat_id, msg_id)
                btns = get_buttons()
                txt = "\n".join(f"{i+1}. [{b['type']}] {b['label']} → {b['value']}" for i, b in enumerate(btns)) or "Пусто"
                tg("sendMessage", {"chat_id": chat_id, "text": txt, "reply_markup": admin_keyboard()})
            elif data == "adm_del_btn":
                btns = get_buttons()
                preview = "\n".join(f"{i+1}. {b['label']}" for i, b in enumerate(btns)) or "Пусто"
                store_set(f"state:{uid}", {"mode": "delete_btn"})
                tg("sendMessage", {"chat_id": chat_id, "text": f"Номер для удаления:\n{preview}"})
            elif data == "adm_reset_btns":
                delete_safe(chat_id, msg_id)
                store_set("proxy_buttons", [dict(x) for x in DEFAULT_PROXIES])
                tg("sendMessage", {"chat_id": chat_id, "text": "Сброшено к 3 базовым кнопкам.", "reply_markup": admin_keyboard()})
        return

    if "message" in update:
        msg = update["message"]
        chat_id = msg["chat"]["id"]
        uid = (msg.get("from") or {}).get("id")
        text = (msg.get("text") or "").strip()
        if not uid:
            return
        save_user(msg)
        users = get_users()
        if uid != ADMIN_ID and users.get(str(uid), {}).get("banned"):
            tg("sendMessage", {"chat_id": chat_id, "text": "Вы заблокированы."})
            return

        if uid == ADMIN_ID and text.startswith("/reply "):
            m = re.match(r"^/reply\s+(\d+)\s+([\s\S]+)$", text)
            if m:
                send_support_reply(chat_id, m.group(1), m.group(2).strip())
            return

        state = store_get(f"state:{uid}")
        if uid == ADMIN_ID and state:
            mode = state.get("mode")
            store_set(f"state:{uid}", None)
            if mode == "reply_id":
                store_set(f"state:{uid}", {"mode": "reply_text", "target_id": re.sub(r"\D", "", text)})
                tg("sendMessage", {"chat_id": chat_id, "text": "Введите текст ответа:"})
                return
            if mode == "reply_text":
                send_support_reply(chat_id, state.get("target_id", ""), text)
                return
            if mode == "broadcast":
                ok = fail = 0
                for u in users.values():
                    if u.get("banned"):
                        continue
                    r = tg("sendMessage", {"chat_id": u["id"], "text": text})
                    ok += 1 if r.get("ok") else 0
                    fail += 0 if r.get("ok") else 1
                tg("sendMessage", {"chat_id": chat_id, "text": f"Готово: {ok} доставлено, {fail} ошибок.", "reply_markup": admin_keyboard()})
                return
            if mode == "ban":
                tid = re.sub(r"\D", "", text)
                if tid:
                    users[tid] = {**users.get(tid, {"id": int(tid), "username": ""}), "banned": True}
                    store_set("users", users)
                tg("sendMessage", {"chat_id": chat_id, "text": f"Забанен: {tid}", "reply_markup": admin_keyboard()})
                return
            if mode == "unban":
                tid = re.sub(r"\D", "", text)
                if tid in users:
                    users[tid]["banned"] = False
                    store_set("users", users)
                tg("sendMessage", {"chat_id": chat_id, "text": f"Разбанен: {tid}", "reply_markup": admin_keyboard()})
                return
            if mode in ("add_url", "add_text"):
                parts = [p.strip() for p in text.split("|", 1)]
                if len(parts) == 2 and parts[1]:
                    btns = get_buttons()
                    btns.append({"type": "url" if mode == "add_url" else "copy", "label": parts[0], "value": parts[1]})
                    store_set("proxy_buttons", btns)
                tg("sendMessage", {"chat_id": chat_id, "text": "Кнопка сохранена.", "reply_markup": admin_keyboard()})
                return
            if mode == "delete_btn":
                idx = int(re.sub(r"\D", "", text) or "0") - 1
                btns = get_buttons()
                if 0 <= idx < len(btns):
                    btns.pop(idx)
                    store_set("proxy_buttons", btns)
                tg("sendMessage", {"chat_id": chat_id, "text": "Список обновлён.", "reply_markup": admin_keyboard()})
                return

        if state and state.get("mode") == "support":
            store_set(f"state:{uid}", None)
            who = (msg.get("from") or {}).get("username") or "без_username"
            tg("sendMessage", {"chat_id": ADMIN_ID, "text": f"📩 Поддержка от @{who} (ID: {uid})\n/reply {uid} текст\n\n{text}"})
            send_main_menu(chat_id, "Сообщение отправлено в поддержку ✅")
            return

        if text == "/start":
            send_main_menu(chat_id, start_text())
        elif text == "/admin" and uid == ADMIN_ID:
            btns = get_buttons()
            tg("sendMessage", {"chat_id": chat_id, "text": f"🛠 Админка\nЮзеров: {len(users)}\nКнопок: {len(btns)}", "reply_markup": admin_keyboard()})
        else:
            send_main_menu(chat_id, "Используйте меню ниже или /start")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ZERO VPN Vercel Python bot running")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b"{}"
        try:
            update = json.loads(body.decode("utf-8"))
            process_update(update)
        except Exception:
            pass
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
