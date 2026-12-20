import flet as ft

def build_left_panel(page: ft.Page, api, state: dict, on_open_chat, on_reload_chats):
    chat_list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)
    search_col = ft.Column(spacing=4, visible=False)

    search_field = ft.TextField(
        hint_text="Поиск по нику...",
        bgcolor="#1b1e2b",
        border_color="#2a2f45",
        border_radius=10,
        height=38,
        text_size=13,
        content_padding=ft.Padding.symmetric(horizontal=12),
    )

    def render_chats():
        chat_list_col.controls.clear()
        aid = state["active_chat"]["id"] if state["active_chat"] else None
        for ch in state["chats"]:
            is_sel = ch["id"] == aid
            sub = "Канал" if ch["type"] == "channel" else "Группа" if ch["type"] == "group" else "Личные сообщения"
            chat_list_col.controls.append(
                ft.Container(
                    bgcolor="#221e38" if is_sel else "transparent",
                    border=ft.Border.all(1, "#483d8b") if is_sel else ft.Border.all(1, "transparent"),
                    border_radius=12,
                    padding=10,
                    on_click=lambda e, c=ch: page.run_task(on_open_chat, c),
                    content=ft.Row([
                        ft.CircleAvatar(content=ft.Text(ch["display_title"][0].upper(), weight=ft.FontWeight.BOLD), bgcolor="#2b254b", radius=20),
                        ft.Column([
                            ft.Text(ch["display_title"], size=14, weight=ft.FontWeight.BOLD),
                            ft.Text(sub, size=11, color="#8c92ac"),
                        ], spacing=2, expand=True),
                    ], spacing=10),
                )
            )
        page.update()

    async def start_pm(uid: int):
        search_field.value = ""
        search_col.visible = False
        ch = await api.create_private(uid)
        if ch:
            await on_reload_chats()
            found = next((c for c in state["chats"] if c["id"] == ch["id"]), None)
            if found:
                await on_open_chat(found)

    async def on_search(e):
        q = e.control.value.strip()
        if not q:
            search_col.visible = False
            page.update()
            return
        users = await api.search_users(q)
        search_col.controls = [
            ft.Container(
                content=ft.Text(f"👤 {u['username']}", size=13),
                padding=8,
                bgcolor="#1b1e2b",
                border_radius=8,
                on_click=lambda ev, i=u["id"]: page.run_task(start_pm, i),
            )
            for u in users if u["id"] != api.user["id"]
        ]
        search_col.visible = bool(search_col.controls)
        page.update()

    search_field.on_change = lambda e: page.run_task(on_search, e)

    async def open_create_group(e):
        t_f = ft.TextField(label="Название")
        type_dd = ft.Dropdown(value="group", options=[ft.dropdown.Option("group", "Группа"), ft.dropdown.Option("channel", "Канал")])
        m_f = ft.TextField(label="ID участников через запятую")

        async def do_create(ev):
            if not t_f.value.strip():
                return
            ids = [int(x.strip()) for x in m_f.value.split(",") if x.strip().isdigit()]
            res = await api.create_group(type_dd.value, t_f.value.strip(), ids)
            if res.status_code == 201:
                page.pop_dialog()
                await on_reload_chats()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Создать группу / канал"),
            content=ft.Column([type_dd, t_f, m_f], tight=True),
            actions=[
                ft.Button("Создать", bgcolor="#7b61ff", on_click=lambda ev: page.run_task(do_create, ev)),
                ft.TextButton("Отмена", on_click=lambda ev: page.pop_dialog()),
            ],
        ))

    panel = ft.Container(
        width=280,
        bgcolor="#14161f",
        border=ft.Border.all(1, "#232636"),
        border_radius=16,
        padding=14,
        content=ft.Column([
            ft.Row([
                ft.Text("Чаты", size=17, weight=ft.FontWeight.BOLD, expand=True),
                ft.IconButton(icon=ft.Icons.REFRESH, icon_size=18, icon_color="#8c92ac", on_click=lambda e: page.run_task(on_reload_chats)),
            ]),
            search_field,
            search_col,
            ft.Container(
                content=ft.Row([ft.Text("+ Создать группу / канал", size=13)], alignment=ft.MainAxisAlignment.CENTER),
                bgcolor="#1b1e2b",
                border=ft.Border.all(1, "#2a2f45"),
                border_radius=10,
                padding=8,
                on_click=lambda e: page.run_task(open_create_group, e),
            ),
            chat_list_col,
            ft.Row([
                ft.Container(width=8, height=8, bgcolor="#2ecc71", border_radius=4),
                ft.Text("В сети", size=12, color="#8c92ac"),
            ], spacing=6),
        ], spacing=10, expand=True),
    )
    return panel, render_chats

