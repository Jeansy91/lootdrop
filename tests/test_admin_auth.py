import os
import tempfile
import unittest

import httpx

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.database import create_db_and_tables
from app.main import app

# Every admin route except login/logout; POST routes get valid form data so that
# only the auth check decides the outcome. No network access happens: without
# a session the handlers return before doing any work.
PROTECTED_GET = ["/admin/dashboard", "/admin/giveaways", "/admin/subscribers"]
PROTECTED_POST = [
    ("/admin/settings", {"sync_interval": "5", "email_hour": "18", "email_minute": "0"}),
    ("/admin/refresh", {}),
    ("/admin/send-email", {}),
    ("/admin/giveaways/1/delete", {}),
    ("/admin/giveaways/1/reset-email", {}),
    ("/admin/subscribers/add", {"email": "a@b.test"}),
    ("/admin/subscribers/1/delete", {}),
]


class AdminAuthTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        create_db_and_tables()

    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

    async def asyncTearDown(self):
        await self.client.aclose()

    def _assert_login_redirect(self, response):
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/admin/login")
        self.assertEqual(response.content, b"")

    async def test_get_routes_redirect_without_login(self):
        for path in PROTECTED_GET:
            with self.subTest(path=path):
                self._assert_login_redirect(await self.client.get(path))

    async def test_post_routes_redirect_without_login(self):
        for path, data in PROTECTED_POST:
            with self.subTest(path=path):
                self._assert_login_redirect(await self.client.post(path, data=data))

    async def test_public_admin_routes(self):
        root = await self.client.get("/admin/")
        self.assertEqual(root.status_code, 307)
        self.assertEqual(root.headers["location"], "/admin/dashboard")
        self.assertEqual((await self.client.get("/admin/login")).status_code, 200)
        logout = await self.client.get("/admin/logout")
        self.assertEqual(logout.status_code, 307)
        self.assertEqual(logout.headers["location"], "/admin/login")


if __name__ == "__main__":
    unittest.main()
