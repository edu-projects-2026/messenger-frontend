import flet as ft

def build_auth_view(page: ft.Page, api, on_success):
  username_input = ft.TextField(
      label="Никнейм",
      width=340,
      bgcolor="#1b1e2b",
      border_color="#2a2f45",
      focused_border_color="#7b61ff",
      border_radius=12,
  )
  password_input = ft.TextField(
      label="Пароль (от 8 символов)",
      password=True,
      can_reveal_password=True,
      width=340,
      bgcolor="#1b1e2b",
      border_color="#2a2f45",
      focused_border_color="#7b61ff",
      border_radius=12,
  )
  status_text = ft.Text(color="#ff6b81", size=13)

  async def handle_auth(is_register: bool):
    status_text.value = ""
    page.update()

    username = username_input.value.strip()
    password = password_input.value

    if not username or len(password) < 8:
      status_text.value = "Введите ник и пароль (минимум 8 символов)"
      page.update()
      return

    try:
      if is_register:
        reg_res = await api.register(username, password)
        if reg_res.status_code != 201:
          status_text.value = reg_res.json().get("detail", "Ошибка регистрации")
          page.update()
          return

      login_res = await api.login(username, password)
      if login_res.status_code != 200:
        status_text.value = "Неверный никнейм или пароль"
        page.update()
        return

      await on_success()
    except Exception as e:
      status_text.value = f"Нет связи с сервером: {e}"
      page.update()

  return ft.Container(
      content=ft.Column(
          [
              ft.Row(
                  [
                      ft.Container(
                          content=ft.Icon(
                              ft.Icons.BOLT, color="white", size=24
                          ),
                          bgcolor="#7b61ff",
                          padding=8,
                          border_radius=12,
                      ),
                      ft.Text("Воздух", size=28, weight=ft.FontWeight.BOLD),
                  ],
                  alignment=ft.MainAxisAlignment.CENTER,
                  spacing=10,
              ),
              ft.Text(
                  "Мессенджер нового поколения", color="#8c92ac", size=14
              ),
              username_input,
              password_input,
              status_text,
              ft.Row(
                  [
                      ft.Button(
                          "Войти",
                          bgcolor="#7b61ff",
                          color="white",
                          width=165,
                          height=44,
                          on_click=lambda e: page.run_task(handle_auth, False),
                      ),
                      ft.OutlinedButton(
                          "Регистрация",
                          width=165,
                          height=44,
                          on_click=lambda e: page.run_task(handle_auth, True),
                      ),
                  ],
                  alignment=ft.MainAxisAlignment.CENTER,
              ),
          ],
          horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          spacing=16,
      ),
      padding=36,
      bgcolor="#14161f",
      border=ft.Border.all(1, "#24283b"),
      border_radius=20,
  )

