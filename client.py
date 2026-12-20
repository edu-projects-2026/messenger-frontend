import asyncio
import json
from datetime import datetime, timedelta
import flet as ft
import websockets
from api import ApiClient, API_URL, WS_URL
from auth_ui import build_auth_view
from left_panel import build_left_panel
from right_panel import build_right_panel

async def main(page: ft.Page):
    page.title = "Воздух — Мессенджер"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0d0e14"
    page.padding = 12

    api = ApiClient()
    state = {"chats": [], "active_chat": None, "members": {}, "messages": []}

    def show_login():
        api.token = None
        api.user = None
        page.controls.clear()
        page.vertical_alignment = ft.MainAxisAlignment.CENTER
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        page.add(build_auth_view(page, api, show_app))
        page.update()

    async def show_app():
        page.controls.clear()
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

        stars_txt = ft.Text(f"★ {api.user['stars_balance']}", weight=ft.FontWeight.BOLD, size=13)
        steps_txt = ft.Text(f"👟 {api.user['total_steps']:,}".replace(",", " "), weight=ft.FontWeight.BOLD, size=13)

        async def update_badges():
            stars_txt.value = f"★ {api.user['stars_balance']}"
            steps_txt.value = f"👟 {api.user['total_steps']:,}".replace(",", " ")
            page.update()

        top_bar = ft.Container(
            height=54,
            bgcolor="#14161f",
            border=ft.Border.all(1, "#232636"),
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=16),
            content=ft.Row([
                ft.Row([
                    ft.Container(content=ft.Icon(ft.Icons.BOLT, color="white", size=18), bgcolor="#7b61ff", padding=6, border_radius=10),
                    ft.Text("Воздух", size=18, weight=ft.FontWeight.BOLD),
                ], spacing=8),
                ft.Container(expand=True),
                ft.Container(content=stars_txt, bgcolor="#1b1e2b", border=ft.Border.all(1, "#2a2f45"), border_radius=12, padding=ft.Padding.symmetric(horizontal=12, vertical=6)),
                ft.Container(content=steps_txt, bgcolor="#1b1e2b", border=ft.Border.all(1, "#2a2f45"), border_radius=12, padding=ft.Padding.symmetric(horizontal=12, vertical=6)),
                ft.Text(api.user["username"], size=13, weight=ft.FontWeight.W_600),
                ft.Container(
                    content=ft.Text("Выйти", size=12, color="#8c92ac"),
                    bgcolor="#1b1e2b",
                    border=ft.Border.all(1, "#2a2f45"),
                    border_radius=10,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                    on_click=lambda e: show_login(),
                ),
            ], spacing=12),
        )

        msg_list_col = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True, auto_scroll=True)
        chat_title_txt = ft.Text("Выберите чат", size=15, weight=ft.FontWeight.BOLD)
        chat_sub_txt = ft.Text("Личные сообщения", size=12, color="#8c92ac")
        chat_avatar_txt = ft.Text("?", weight=ft.FontWeight.BOLD)

        msg_input = ft.TextField(
            hint_text="Написать сообщение...",
            bgcolor="#1b1e2b",
            border_color="#2a2f45",
            focused_border_color="#7b61ff",
            border_radius=14,
            height=42,
            content_padding=ft.Padding.symmetric(horizontal=14),
            expand=True,
        )

        def format_date_badge(iso_str: str):
            try:
                msg_date = datetime.fromisoformat(iso_str[:10]).date()
                today = datetime.now().date()
                if msg_date == today:
                    return "Сегодня"
                if msg_date == today - timedelta(days=1):
                    return "Вчера"
                months = [
                    "",
                    "января",
                    "февраля",
                    "марта",
                    "апреля",
                    "мая",
                    "июня",
                    "июля",
                    "августа",
                    "сентября",
                    "октября",
                    "ноября",
                    "декабря",
                ]
                label = f"{msg_date.day} {months[msg_date.month]}"
                if msg_date.year != today.year:
                    label += f" {msg_date.year}"
                return label
            except Exception:
                return iso_str[:10]

        def render_messages():
            msg_list_col.controls.clear()
            my_id = api.user["id"]
            chat = state["active_chat"]
            last_day = None

            for m in state["messages"]:
                created = m.get("created_at", "")
                day_key = created[:10]
                if day_key and day_key != last_day:
                    last_day = day_key
                    msg_list_col.controls.append(
                        ft.Row(
                            [
                                ft.Container(
                                    content=ft.Text(
                                        format_date_badge(created),
                                        size=12,
                                        color="#b8bed9",
                                        weight=ft.FontWeight.W_500,
                                    ),
                                    bgcolor="#1d2030",
                                    border=ft.Border.all(1, "#2c3149"),
                                    border_radius=12,
                                    padding=ft.Padding.symmetric(
                                        horizontal=14, vertical=4
                                    ),
                                )
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                        )
                    )

                is_me = m["sender_id"] == my_id
                sender = state["members"].get(
                    m["sender_id"], f"User #{m['sender_id']}"
                )
                body = []

                if not is_me and chat and chat["type"] == "group":
                    body.append(
                        ft.Text(
                            sender,
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color="#a29bfe",
                        )
                    )
                if m.get("message_type") == "image" and m.get("file_url"):
                    body.append(
                        ft.Image(
                            src=f"{API_URL}{m['file_url']}",
                            width=260,
                            border_radius=10,
                        )
                    )
                if m.get("message_type") == "gift" and m.get("gift"):
                    g = m["gift"]["gift"]
                    body.append(
                        ft.Container(
                            bgcolor="#161426",
                            border=ft.Border.all(1, "#483d8b"),
                            border_radius=12,
                            padding=10,
                            content=ft.Row(
                                [
                                    ft.Text(g["emoji"], size=28),
                                    ft.Text(
                                        f"{g['name']} ({g['price_stars']} ★)",
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                ],
                                spacing=10,
                                tight=True,
                            ),
                        )
                    )
                if m.get("text"):
                    body.append(ft.Text(m["text"], size=14, selectable=True))

                time_label = (
                    f"{created[11:16]} ✓✓" if is_me else created[11:16]
                )
                body.append(
                    ft.Text(
                        time_label,
                        size=10,
                        color="#a29bfe" if is_me else "#8c92ac",
                    )
                )

                bubble = ft.Container(
                    content=ft.Column(body, spacing=4, tight=True),
                    bgcolor="#282246" if is_me else "#181b26",
                    border=ft.Border.all(1, "#4c3f8c" if is_me else "#25293a"),
                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    border_radius=14,
                )
                msg_list_col.controls.append(
                    ft.Row(
                        [bubble],
                        alignment=(
                            ft.MainAxisAlignment.END
                            if is_me
                            else ft.MainAxisAlignment.START
                        ),
                    )
                )
            page.update()

        async def send_text(e=None):
            text = msg_input.value.strip()
            chat = state["active_chat"]
            if not text or not chat:
                return
            msg_input.value = ""
            page.update()
            saved = await api.send_message(chat["id"], {"text": text})
            if saved and not any(x["id"] == saved["id"] for x in state["messages"]):
                state["messages"].append(saved)
                render_messages()

        msg_input.on_submit = lambda e: page.run_task(send_text)

        input_panel = ft.Container(
            padding=12,
            visible=False,
            content=ft.Row([
                msg_input,
                ft.Button("Отправить", bgcolor="#7b61ff", color="white", height=42, on_click=lambda e: page.run_task(send_text)),
            ], spacing=8),
        )

        async def open_chat(ch: dict):
            state["active_chat"] = ch
            chat_title_txt.value = ch["display_title"]
            chat_avatar_txt.value = ch["display_title"][0].upper()
            input_panel.visible = not (ch["type"] == "channel" and ch["owner_id"] != api.user["id"])
            state["members"] = await api.get_members(ch["id"])
            chat_sub_txt.value = "Личные сообщения" if ch["type"] == "private" else f"Участников: {len(state['members'])}"
            state["messages"] = await api.get_messages(ch["id"])
            render_chats()
            render_messages()

        async def load_chats():
            state["chats"] = await api.get_chats()
            render_chats()

        left_panel, render_chats = build_left_panel(page, api, state, open_chat, load_chats)
        right_panel, load_gifts_widget = build_right_panel(page, api, state, update_badges)

        center_panel = ft.Container(
            expand=True,
            bgcolor="#14161f",
            border=ft.Border.all(1, "#232636"),
            border_radius=16,
            gradient=ft.RadialGradient(center=ft.Alignment(0, -0.2), radius=1.2, colors=["#1f1b38", "#14161f"]),
            content=ft.Column([
                ft.Container(
                    height=60,
                    padding=ft.Padding.symmetric(horizontal=16),
                    border=ft.Border.only(bottom=ft.BorderSide(1, "#232636")),
                    content=ft.Row([
                        ft.CircleAvatar(content=chat_avatar_txt, bgcolor="#2b254b", radius=18),
                        ft.Column([chat_title_txt, chat_sub_txt], spacing=1, expand=True),
                    ], spacing=10),
                ),
                ft.Container(content=msg_list_col, padding=16, expand=True),
                input_panel,
            ], spacing=0, expand=True),
        )

        async def ws_loop():
            while api.token:
                try:
                    async with websockets.connect(f"{WS_URL}/ws?token={api.token}") as ws:
                        async for raw in ws:
                            data = json.loads(raw)
                            if data.get("event") == "message":
                                if not any(c["id"] == data["chat_id"] for c in state["chats"]):
                                    await load_chats()
                                if state["active_chat"] and data["chat_id"] == state["active_chat"]["id"]:
                                    if not any(m["id"] == data["id"] for m in state["messages"]):
                                        state["messages"].append(data)
                                        render_messages()
                except Exception:
                    await asyncio.sleep(3)

        page.add(ft.Column([
            top_bar,
            ft.Row([left_panel, center_panel, right_panel], spacing=12, expand=True),
        ], spacing=12, expand=True))
        page.update()
        await load_chats()
        await load_gifts_widget()
        page.run_task(ws_loop)

    show_login()

ft.run(main, view=ft.AppView.WEB_BROWSER)

