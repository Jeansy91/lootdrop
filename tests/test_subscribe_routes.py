import os
import tempfile
import unittest

import httpx

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from sqlmodel import Session, select

from app.database import create_db_and_tables, engine
from app.main import app
from app.models import Subscriber


def _subscribers():
    with Session(engine) as session:
        return list(session.exec(select(Subscriber)).all())


class SubscribeRouteTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        create_db_and_tables()

    def setUp(self):
        with Session(engine) as session:
            for sub in session.exec(select(Subscriber)).all():
                session.delete(sub)
            session.commit()

    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

    async def asyncTearDown(self):
        await self.client.aclose()

    def _add(self, email="a@b.test", language="de", platforms=""):
        with Session(engine) as session:
            sub = Subscriber(email=email, language=language, subscriber_platforms=platforms)
            session.add(sub)
            session.commit()
            session.refresh(sub)
            return sub.id, sub.token

    async def test_valid_subscribe_creates_row(self):
        response = await self.client.post(
            "/subscribe",
            data={"email": "new@example.test", "language": "en", "platforms": ["PC", "Bogus", "iOS"]},
        )
        self.assertEqual(response.status_code, 200)
        subs = _subscribers()
        self.assertEqual(len(subs), 1)
        self.assertEqual(subs[0].email, "new@example.test")
        self.assertEqual(subs[0].language, "en")
        # unknown groups are dropped, order is kept
        self.assertEqual(subs[0].subscriber_platforms, "PC,iOS")

    async def test_unknown_language_falls_back_to_de_and_no_platforms_means_all(self):
        await self.client.post("/subscribe", data={"email": "x@example.test", "language": "fr"})
        sub = _subscribers()[0]
        self.assertEqual(sub.language, "de")
        self.assertEqual(sub.subscriber_platforms, "")

    async def test_duplicate_is_rejected(self):
        data = {"email": "dup@example.test"}
        await self.client.post("/subscribe", data=data)
        response = await self.client.post("/subscribe", data=data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(_subscribers()), 1)

    async def test_invalid_email_is_rejected(self):
        for email in ("invalid", "a@b", "a b@c.de", "@c.de", "a@@c.de", "a@c."):
            with self.subTest(email=email):
                response = await self.client.post("/subscribe", data={"email": email})
                self.assertEqual(response.status_code, 200)
        self.assertEqual(_subscribers(), [])

    async def test_unsubscribe_deletes_row(self):
        _, token = self._add()
        response = await self.client.post("/unsubscribe", data={"token": token})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/unsubscribe?done=1")
        self.assertEqual(_subscribers(), [])

    async def test_unsubscribe_unknown_token_still_redirects(self):
        self._add()
        response = await self.client.post("/unsubscribe", data={"token": "nope"})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/unsubscribe?done=1")
        self.assertEqual(len(_subscribers()), 1)

    async def test_save_preferences_redirects_with_token(self):
        sub_id, token = self._add()
        response = await self.client.post(
            "/unsubscribe/save",
            data={"token": token, "language": "en", "platforms": ["PS5", "Bogus"]},
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], f"/unsubscribe?token={token}&saved=1")
        sub = _subscribers()[0]
        self.assertEqual(sub.id, sub_id)
        self.assertEqual(sub.language, "en")
        self.assertEqual(sub.subscriber_platforms, "PS5")

    async def test_save_preferences_unknown_token(self):
        response = await self.client.post("/unsubscribe/save", data={"token": "nope"})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/unsubscribe")

    async def test_preferences_page(self):
        _, token = self._add(email="pref@example.test")
        ok = await self.client.get("/unsubscribe", params={"token": token})
        self.assertEqual(ok.status_code, 200)
        self.assertIn("pref@example.test", ok.text)
        for params in ({}, {"token": "nope"}):
            bad = await self.client.get("/unsubscribe", params=params)
            self.assertEqual(bad.status_code, 200)
            self.assertNotIn("pref@example.test", bad.text)


if __name__ == "__main__":
    unittest.main()
