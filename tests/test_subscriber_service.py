import os
import tempfile
import unittest

import httpx

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from sqlmodel import Session, select

from app.config import settings
from app.database import create_db_and_tables, engine
from app.i18n import SUPPORTED_LANGS, is_supported_lang, normalize_lang
from app.main import app
from app.models import Subscriber
from app.services import subscriber_service as svc


class LanguageTests(unittest.TestCase):
    def test_supported_langs(self):
        self.assertEqual(set(SUPPORTED_LANGS), {"de", "en"})
        self.assertTrue(is_supported_lang("en"))
        self.assertFalse(is_supported_lang("fr"))
        self.assertFalse(is_supported_lang(None))

    def test_normalize_lang(self):
        self.assertEqual(normalize_lang("en"), "en")
        self.assertEqual(normalize_lang("fr"), "de")
        self.assertEqual(normalize_lang(None), "de")


class EmailValidationTests(unittest.TestCase):
    def test_valid(self):
        for email in ("a@b.co", "first.last@sub.example.org"):
            self.assertTrue(svc.is_valid_email(email), email)

    def test_invalid(self):
        for email in ("", "a", "a@b", "a@b.", "@b.co", "a@.co", "a@@b.co", "a b@c.de",
                      "a@" + "x" * 250 + ".de"):
            self.assertFalse(svc.is_valid_email(email), email)


class SubscriberServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        create_db_and_tables()

    def setUp(self):
        self.session = Session(engine)
        for sub in self.session.exec(select(Subscriber)).all():
            self.session.delete(sub)
        self.session.commit()

    def tearDown(self):
        self.session.close()

    def test_create_normalizes_language_and_platforms(self):
        sub = svc.create_subscriber(self.session, "a@b.test", "fr", ["PC", "Bogus", "VR"])
        self.assertEqual(sub.language, "de")
        self.assertEqual(sub.subscriber_platforms, "PC,VR")
        self.assertEqual(svc.get_by_email(self.session, "a@b.test").id, sub.id)
        self.assertEqual(svc.get_by_token(self.session, sub.token).id, sub.id)

    def test_update_preferences_and_delete(self):
        sub = svc.create_subscriber(self.session, "a@b.test", "de", [])
        svc.update_preferences(self.session, sub, "en", ["iOS"])
        self.assertEqual((sub.language, sub.subscriber_platforms), ("en", "iOS"))
        svc.delete(self.session, sub)
        self.assertIsNone(svc.get_by_email(self.session, "a@b.test"))


class AdminSubscriberRouteTests(unittest.IsolatedAsyncioTestCase):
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
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        )
        await self.client.post(
            "/admin/login",
            data={"username": settings.admin_username, "password": settings.admin_password},
        )

    async def asyncTearDown(self):
        await self.client.aclose()

    def _subs(self):
        with Session(engine) as session:
            return list(session.exec(select(Subscriber)).all())

    async def test_add_skips_existing_email_silently(self):
        for _ in range(2):
            response = await self.client.post(
                "/admin/subscribers/add",
                data={"email": "a@b.test", "language": "en", "platforms": ["PC", "zz"]},
            )
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.headers["location"], "/admin/subscribers")
        subs = self._subs()
        self.assertEqual(len(subs), 1)
        self.assertEqual((subs[0].language, subs[0].subscriber_platforms), ("en", "PC"))

    async def test_add_rejects_invalid_email_silently(self):
        for bad in ("not-an-email", "a b@c.test", "a@b", "   "):
            response = await self.client.post("/admin/subscribers/add", data={"email": bad})
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.headers["location"], "/admin/subscribers")
        self.assertEqual(self._subs(), [])

    async def test_add_strips_whitespace(self):
        await self.client.post("/admin/subscribers/add", data={"email": "  a@b.test \n"})
        self.assertEqual([s.email for s in self._subs()], ["a@b.test"])

    async def test_delete(self):
        await self.client.post("/admin/subscribers/add", data={"email": "a@b.test"})
        sub_id = self._subs()[0].id
        response = await self.client.post(f"/admin/subscribers/{sub_id}/delete")
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self._subs(), [])
        # unknown id is a silent no-op
        response = await self.client.post("/admin/subscribers/9999/delete")
        self.assertEqual(response.status_code, 303)


if __name__ == "__main__":
    unittest.main()
