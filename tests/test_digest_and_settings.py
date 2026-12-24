import os
import tempfile
import threading
import unittest
from unittest import mock

import httpx

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from sqlmodel import Session, select

from app import scheduler
from app.config import settings
from app.database import create_db_and_tables, engine
from app.main import app
from app.models import AppSetting, Giveaway, Subscriber
from app.services import digest_service
from app.services.settings_service import get_email_time, get_sync_interval, save_schedule_settings


def _reset_db():
    with Session(engine) as session:
        for model in (Giveaway, Subscriber, AppSetting):
            for row in session.exec(select(model)).all():
                session.delete(row)
        session.commit()


def _seed():
    with Session(engine) as session:
        session.add(Giveaway(id=1, title="New", platforms="PC", status="Active", email_sent=False))
        session.add(Giveaway(id=2, title="Old", platforms="PC", status="Active", email_sent=True))
        session.add(Giveaway(id=3, title="Ended", platforms="PC", status="Expired", email_sent=False))
        session.add(Subscriber(email="a@b.test"))
        session.add(Subscriber(email="c@d.test", is_active=False))
        session.commit()


def _sent_flags():
    with Session(engine) as session:
        return {g.id: g.email_sent for g in session.exec(select(Giveaway)).all()}


class DigestTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        create_db_and_tables()

    def setUp(self):
        _reset_db()

    async def test_service_sends_unsent_active_giveaways_and_marks_them(self):
        _seed()
        seen = {}

        def fake_send(giveaways, subscribers, base_url):
            seen.update(ids=[g.id for g in giveaways], subs=len(subscribers), base_url=base_url)

        with mock.patch.object(digest_service, "send_daily_emails", fake_send), Session(engine) as session:
            await digest_service.send_pending_digest(session, "http://base")
        self.assertEqual(seen, {"ids": [1], "subs": 2, "base_url": "http://base"})  # is_active is no filter
        self.assertEqual(_sent_flags(), {1: True, 2: True, 3: False})

    async def test_service_sends_off_the_event_loop(self):
        _seed()
        threads = {}

        def fake_send(giveaways, subscribers, base_url):
            threads["send"] = threading.get_ident()

        with mock.patch.object(digest_service, "send_daily_emails", fake_send), Session(engine) as session:
            await digest_service.send_pending_digest(session, "http://base")
        self.assertNotEqual(threads["send"], threading.get_ident())

    async def test_service_does_nothing_without_unsent_giveaways(self):
        with mock.patch.object(digest_service, "send_daily_emails") as send, Session(engine) as session:
            result = await digest_service.send_pending_digest(session, "http://base")
        send.assert_not_called()
        self.assertEqual(result.giveaways, [])
        self.assertEqual(result.subscribers, [])

    async def test_scheduler_job_uses_configured_base_url(self):
        _seed()
        with mock.patch.object(digest_service, "send_daily_emails") as send:
            await scheduler.email_job()
        self.assertEqual(send.call_args[0][2], settings.base_url)
        self.assertEqual(_sent_flags()[1], True)

    async def test_scheduler_job_skips_when_nothing_is_unsent(self):
        with mock.patch.object(digest_service, "send_daily_emails") as send:
            await scheduler.email_job()
        send.assert_not_called()

    async def test_admin_send_email_uses_request_base_url(self):
        _seed()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            await client.post(
                "/admin/login",
                data={"username": settings.admin_username, "password": settings.admin_password},
            )
            with mock.patch.object(digest_service, "send_daily_emails") as send:
                response = await client.post("/admin/send-email")
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/admin/dashboard")
        self.assertEqual(send.call_args[0][2], "http://testserver")
        self.assertEqual(_sent_flags()[1], True)


class SettingsTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        create_db_and_tables()

    def setUp(self):
        _reset_db()

    def test_defaults(self):
        with Session(engine) as session:
            self.assertEqual(get_sync_interval(session), 5)

    def test_values_are_clamped(self):
        with Session(engine) as session:
            self.assertEqual(save_schedule_settings(session, 0, -3, 99), (1, 0, 59))
            self.assertEqual(save_schedule_settings(session, 5000, 30, 10), (1440, 23, 10))
            self.assertEqual(get_sync_interval(session), 1440)
            self.assertEqual(get_email_time(session), (23, 10))

    async def test_settings_route_clamps_and_reschedules(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            await client.post(
                "/admin/login",
                data={"username": settings.admin_username, "password": settings.admin_password},
            )
            with mock.patch("app.routes.admin.reschedule_sync") as sync, \
                    mock.patch("app.routes.admin.reschedule_email") as email:
                response = await client.post(
                    "/admin/settings",
                    data={"sync_interval": "0", "email_hour": "24", "email_minute": "-1"},
                )
        self.assertEqual(response.status_code, 303)
        sync.assert_called_once_with(1)
        email.assert_called_once_with(23, 0)


if __name__ == "__main__":
    unittest.main()
