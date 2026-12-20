import httpx

API_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000"

class ApiClient:

  def __init__(self):
    self.token = None
    self.user = None

  def headers(self):
    return {"Authorization": f"Bearer {self.token}"}

  async def register(self, username: str, password: str):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      return await c.post(
          "/auth/register", json={"username": username, "password": password}
      )

  async def login(self, username: str, password: str):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.post(
          "/auth/login", json={"username": username, "password": password}
      )
      if res.status_code == 200:
        self.token = res.json()["access_token"]
        me = await c.get("/users/me", headers=self.headers())
        self.user = me.json()
      return res

  async def get_me(self):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get("/users/me", headers=self.headers())
      if res.status_code == 200:
        self.user = res.json()
      return self.user

  async def search_users(self, query: str):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get(
          f"/users/search?query={query}", headers=self.headers()
      )
      return res.json() if res.status_code == 200 else []

  async def get_chats(self):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get("/chats", headers=self.headers())
      if res.status_code != 200:
        return []
      chats = res.json()
      for ch in chats:
        if ch["type"] == "private":
          m_res = await c.get(
              f"/chats/{ch['id']}/members", headers=self.headers()
          )
          if m_res.status_code == 200:
            mems = m_res.json()
            partner = next(
                (m for m in mems if m["id"] != self.user["id"]), mems[0]
            )
            ch["display_title"] = partner["username"]
          else:
            ch["display_title"] = f"Чат #{ch['id']}"
        else:
          ch["display_title"] = ch["title"]
      return chats

  async def create_private(self, target_id: int):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.post(
          f"/chats/private/{target_id}", headers=self.headers()
      )
      return res.json() if res.status_code in (200, 201) else None

  async def create_group(self, chat_type: str, title: str, member_ids: list):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      return await c.post(
          "/chats/create",
          headers=self.headers(),
          json={"type": chat_type, "title": title, "member_ids": member_ids},
      )

  async def get_members(self, chat_id: int):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get(f"/chats/{chat_id}/members", headers=self.headers())
      if res.status_code == 200:
        return {m["id"]: m["username"] for m in res.json()}
      return {}

  async def get_messages(self, chat_id: int):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get(
          f"/chats/{chat_id}/messages?limit=50", headers=self.headers()
      )
      if res.status_code == 200:
        return list(reversed(res.json()["messages"]))
      return []

  async def send_message(self, chat_id: int, payload: dict):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.post(
          f"/chats/{chat_id}/messages",
          headers=self.headers(),
          json=payload,
      )
      return res.json() if res.status_code == 201 else None

  async def upload_file(self, filename: str, file_bytes: bytes):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      files = {"file": (filename, file_bytes)}
      res = await c.post("/files/upload", headers=self.headers(), files=files)
      return res.json() if res.status_code == 201 else None

  async def sync_steps(self, steps: int):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      return await c.post(
          "/steps/sync", headers=self.headers(), json={"steps": steps}
      )

  async def get_leaderboard(self):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get("/steps/leaderboard", headers=self.headers())
      return res.json() if res.status_code == 200 else []

  async def get_gifts(self):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      res = await c.get("/gifts", headers=self.headers())
      return res.json() if res.status_code == 200 else []

  async def send_gift(
      self, gift_id: int, receiver_id: int, chat_id: int, message: str
  ):
    async with httpx.AsyncClient(base_url=API_URL) as c:
      return await c.post(
          "/gifts/send",
          headers=self.headers(),
          json={
              "gift_id": gift_id,
              "receiver_id": receiver_id,
              "chat_id": chat_id,
              "message": message or None,
          },
      )

