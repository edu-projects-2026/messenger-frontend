import flet as ft

def build_right_panel(page: ft.Page, api, state: dict, on_stats_updated):
    total_steps_txt = ft.Text(f"{api.user['total_steps']:,}".replace(",", " "), size=26, weight=ft.FontWeight.BOLD)
    progress_txt = ft.Text(f"{api.user['unconverted_steps']} / 1 000 шагов", size=12, color="#8c92ac")
    progress_bar = ft.ProgressBar(value=api.user["unconverted_steps"] / 1000, color="#7b61ff", bgcolor="#222536", height=6, border_radius=4)
    custom_steps_input = ft.TextField(hint_text="Свои шаги", bgcolor="#1b1e2b", border_color="#2a2f45", border_radius=10, height=38, text_size=13, content_padding=ft.Padding.symmetric(horizontal=10), expand=True)

    async def add_steps(amount: int):
        if amount <= 0:
            return
        res = await api.sync_steps(amount)
        if res.status_code == 200:
            await api.get_me()
            total_steps_txt.value = f"{api.user['total_steps']:,}".replace(",", " ")
            progress_txt.value = f"{api.user['unconverted_steps']} / 1 000 шагов"
            progress_bar.value = api.user["unconverted_steps"] / 1000
            await on_stats_updated()
            page.update()

    async def add_custom_steps(e):
        val = custom_steps_input.value.strip()
        if val.isdigit():
            custom_steps_input.value = ""
            await add_steps(int(val))

    async def open_leaderboard(e):
        leaders = await api.get_leaderboard()
        rows = []
        for idx, item in enumerate(leaders, 1):
            medal = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"#{idx}"
            rows.append(ft.Container(
                content=ft.Row([
                    ft.Text(f"{medal} {item['username']}", expand=True),
                    ft.Text(f"{item['total_steps']:,} 👟".replace(",", " "), color="#a29bfe", weight=ft.FontWeight.BOLD),
                ]),
                padding=8,
                bgcolor="#1b1e2b",
                border_radius=8,
            ))
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("🏆 Топ-10 по шагам"),
            content=ft.Column(rows or [ft.Text("Пока пусто")], tight=True, width=320),
            actions=[ft.TextButton("Закрыть", on_click=lambda ev: page.pop_dialog())],
        ))

    def quick_step_btn(label: str, amount: int):
        return ft.Container(
            content=ft.Text(label, size=12, weight=ft.FontWeight.W_600),
            bgcolor="#1b1e2b",
            border=ft.Border.all(1, "#2a2f45"),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            on_click=lambda e: page.run_task(add_steps, amount),
        )

    steps_card = ft.Container(
        bgcolor="#14161f",
        border=ft.Border.all(1, "#232636"),
        border_radius=16,
        padding=16,
        content=ft.Column([
            ft.Row([
                ft.Text("Шаги", size=16, weight=ft.FontWeight.BOLD, expand=True),
                ft.Text("1000 = 1 ⭐", size=12, color="#7b61ff"),
            ]),
            ft.Row([total_steps_txt, ft.Text("всего шагов", size=12, color="#8c92ac")], vertical_alignment=ft.CrossAxisAlignment.END),
            ft.Row([ft.Text("До следующей звезды", size=12, color="#8c92ac", expand=True), progress_txt]),
            progress_bar,
            ft.Row([quick_step_btn("+1 000", 1000), quick_step_btn("+5 000", 5000), quick_step_btn("+10 000", 10000)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([custom_steps_input, ft.Button("Добавить", bgcolor="#26293a", color="white", height=38, on_click=lambda e: page.run_task(add_custom_steps, e))], spacing=8),
            ft.Container(
                content=ft.Row([ft.Text("🏆 Топ-10 по шагам", size=13)], alignment=ft.MainAxisAlignment.CENTER),
                bgcolor="#1b1e2b",
                border=ft.Border.all(1, "#2a2f45"),
                border_radius=10,
                padding=8,
                on_click=lambda e: page.run_task(open_leaderboard, e),
            ),
        ], spacing=10),
    )

    gifts_list_col = ft.Column(spacing=8)

    async def load_gifts_widget():
        gifts = await api.get_gifts()
        gifts_list_col.controls.clear()

        async def buy_direct(gift_id: int):
            chat = state.get("active_chat")
            if not chat:
                page.snack_bar = ft.SnackBar(ft.Text("Сначала выберите чат слева, чтобы подарить подарок!"))
                page.snack_bar.open = True
                page.update()
                return
            partner_id = next((u for u in state["members"] if u != api.user["id"]), api.user["id"])
            res = await api.send_gift(gift_id, partner_id, chat["id"], "")
            if res.status_code == 201:
                await api.get_me()
                await on_stats_updated()
            else:
                detail = res.json().get("detail", "Недостаточно звёзд")
                page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка: {detail}"))
                page.snack_bar.open = True
                page.update()

        for g in gifts:
            gifts_list_col.controls.append(ft.Container(
                bgcolor="#1b1e2b",
                border=ft.Border.all(1, "#262a3d"),
                border_radius=12,
                padding=10,
                content=ft.Row([
                    ft.Text(g["emoji"], size=24),
                    ft.Column([
                        ft.Text(g["name"], size=13, weight=ft.FontWeight.BOLD),
                        ft.Text(f"{g['price_stars']} ★", size=12, color="#ffd54f"),
                    ], spacing=1, expand=True),
                    ft.Container(
                        content=ft.Text("Подарить", size=12, weight=ft.FontWeight.W_600),
                        bgcolor="#26293a",
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                        on_click=lambda e, gid=g["id"]: page.run_task(buy_direct, gid),
                    ),
                ], spacing=10),
            ))
        page.update()

    gifts_card = ft.Container(
        bgcolor="#14161f",
        border=ft.Border.all(1, "#232636"),
        border_radius=16,
        padding=16,
        expand=True,
        content=ft.Column([
            ft.Row([ft.Text("Подарки", size=16, weight=ft.FontWeight.BOLD, expand=True), ft.Text("Витрина", size=12, color="#8c92ac")]),
            ft.Column([gifts_list_col], scroll=ft.ScrollMode.AUTO, expand=True),
        ], spacing=10, expand=True),
    )

    return ft.Container(width=310, content=ft.Column([steps_card, gifts_card], spacing=12, expand=True)), load_gifts_widget
