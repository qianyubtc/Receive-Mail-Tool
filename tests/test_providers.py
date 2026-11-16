import imaplib
import json
import sqlite3
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.request import Request, urlopen

import mailtool as mail
import mailtool_server as api


@contextmanager
def running(server):
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


class ProviderTests(unittest.TestCase):
    def test_presets_and_custom_imports_keep_credentials_private(self):
        for provider, host in mail.IMAP_PRESETS.items():
            with self.subTest(provider=provider):
                account = mail.parse_accounts("demo@example.com----fixture-secret", provider=provider)[0]
                self.assertEqual((account.imap_host, account.imap_port, account.imap_security), (host, 993, "ssl"))
                self.assertEqual(account.imap_password, "fixture-secret")
                self.assertEqual((account.client_id, account.refresh_token), ("", ""))
                self.assertNotIn("fixture-secret", repr(account))
        custom = mail.parse_accounts("demo@example.com----fixture-secret----local-user", provider="custom",
                                     imap_host="mail.example.com", imap_port=143, imap_security="starttls")[0]
        self.assertEqual(custom.imap_username, "local-user")
        self.assertEqual(custom.imap_port, 143)
        grouped = mail.parse_accounts("demo@gmail.com----abcd efgh ijkl mnop", provider="gmail")[0]
        self.assertEqual(grouped.imap_password, "abcdefghijklmnop")

    def test_invalid_settings_never_include_secrets_in_errors(self):
        for settings in ({"provider": "unknown"}, {"provider": "custom"},
                         {"provider": "custom", "imap_host": "https://mail.example.com"},
                         {"provider": "custom", "imap_host": "mail.example.com", "imap_port": True},
                         {"provider": "custom", "imap_host": "mail.example.com", "imap_security": "plain"}):
            with self.subTest(settings=settings), self.assertRaises(mail.MailError) as error:
                mail.parse_accounts("demo@example.com----fixture-secret", **settings)
            self.assertNotIn("fixture-secret", str(error.exception))

    def test_old_database_migrates_and_provider_reimport_keeps_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.sqlite3"
            with sqlite3.connect(path) as db:
                db.execute("""CREATE TABLE accounts (id INTEGER PRIMARY KEY, email TEXT UNIQUE COLLATE NOCASE,
                    client_id TEXT, refresh_token TEXT, checked_at TEXT, error TEXT DEFAULT '',
                    messages TEXT DEFAULT '[]', protocol TEXT DEFAULT '', warnings TEXT DEFAULT '[]')""")
                db.execute("INSERT INTO accounts(id,email,client_id,refresh_token) VALUES(7,'demo@example.com','client','token')")
            store = mail.Store(path)
            old = store.account(7)
            self.assertEqual((old.provider, old.client_id, old.refresh_token), ("microsoft", "client", "token"))
            store.import_accounts(mail.parse_accounts("demo@example.com----fixture-secret", provider="gmail"))
            new = store.account(7)
            self.assertEqual(new.provider, "gmail")
            self.assertEqual(new.revision, old.revision + 1)
            self.assertNotIn("fixture-secret", json.dumps(store.accounts()))
            store.import_accounts(mail.parse_accounts("demo@example.com----unused----new-client----new-token"))
            self.assertEqual(store.account(7).imap_password, "")
            self.assertEqual(store.account(7).provider, "microsoft")

    def test_tls_connection_and_starttls_failure_close_the_socket(self):
        preset = mail.parse_accounts("demo@qq.com----fixture-secret", provider="qq")[0]
        with patch.object(mail.imaplib, "IMAP4_SSL") as ssl_connect:
            mail.imap_connect(preset)
        self.assertEqual(ssl_connect.call_args.args, ("imap.qq.com", 993))
        self.assertTrue(ssl_connect.call_args.kwargs["ssl_context"].check_hostname)
        account = mail.parse_accounts("demo@example.com----fixture-secret", provider="custom",
                                      imap_host="mail.example.com", imap_port=143, imap_security="starttls")[0]
        client = Mock()
        imap_error = imaplib.IMAP4.error
        with patch.object(mail.imaplib, "IMAP4", return_value=client, error=imap_error) as connect:
            self.assertIs(mail.imap_connect(account), client)
        connect.assert_called_once_with("mail.example.com", 143, timeout=mail.TIMEOUT)
        context = client.starttls.call_args.kwargs["ssl_context"]
        self.assertTrue(context.check_hostname)
        client.starttls.side_effect = imap_error("fixture TLS rejection")
        with patch.object(mail.imaplib, "IMAP4", return_value=client, error=imap_error), self.assertRaises(imap_error):
            mail.imap_connect(account)
        client.shutdown.assert_called_once()
        client.login.assert_not_called()

    def test_163_sends_id_after_login_and_custom_utf8_uses_sasl_plain(self):
        account = mail.parse_accounts("demo@163.com----fixture-secret", provider="163")[0]
        client = Mock()
        client.xatom.return_value = ("OK", [])
        mail.imap_authenticate(client, account.email, account.imap_password, account=account)
        self.assertEqual([call[0] for call in client.mock_calls], ["login", "xatom"])
        self.assertEqual(client.xatom.call_args.args[0], "ID")
        account.imap_password = "示例密码"
        account.provider = "custom"
        client.reset_mock()
        mail.imap_authenticate(client, account.email, account.imap_password, account=account)
        mechanism, response = client.authenticate.call_args.args
        self.assertEqual(mechanism, "PLAIN")
        self.assertEqual(response(b""), ("\0" + account.email + "\0示例密码").encode())
        client.login.assert_not_called()

    def test_mixed_batch_uses_each_mailbox_authentication(self):
        with tempfile.TemporaryDirectory() as directory:
            store = mail.Store(Path(directory) / "accounts.sqlite3")
            store.import_accounts(mail.parse_accounts("ms@example.com----unused----fixture-app----fixture-refresh"))
            store.import_accounts(mail.parse_accounts("qq@example.com----fixture-secret", provider="qq"))
            monitor = mail.BatchMonitor(store, mail.MailService(store), stagger=0)
            self.addCleanup(monitor.close)
            with patch.object(mail, "refresh_access", return_value={"access_token": "fixture-access"}) as refresh, \
                    patch.object(mail, "graph_messages", return_value=([], [])) as graph, \
                    patch.object(mail, "imap_messages", return_value=([], [])) as imap:
                monitor.start([1, 2], "auto", 5)
                deadline = time.monotonic() + 3
                while monitor.status()["checked"] < 2 and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertEqual(monitor.status()["checked"], 2)
                monitor.stop()
                refresh.assert_called_once()
                graph.assert_called_once_with("fixture-access")
                self.assertEqual(imap.call_args.args, ("qq@example.com", "fixture-secret"))
                self.assertEqual(imap.call_args.kwargs["account"].provider, "qq")

    def test_server_uses_imap_and_delivers_code_for_each_provider(self):
        delivered = []

        class Callback(BaseHTTPRequestHandler):
            def do_POST(self):
                delivered.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(204)
                self.end_headers()

            def log_message(self, *_):
                pass

        with tempfile.TemporaryDirectory() as directory, running(ThreadingHTTPServer(("127.0.0.1", 0), Callback)) as callback:
            store = mail.Store(Path(directory) / "server.sqlite3")
            defaults = {"protocol": "graph", "interval": 1, "timeout": 10,
                        "webhook_url": callback, "webhook_secret": "fixture-signing-secret" * 2}
            settings = api.ServerSettings(store, mail.MailService(store), defaults)
            monitor = api.SingleMailboxMonitor(*settings.runtime())
            self.addCleanup(monitor.close)
            with running(api.make_api_server(0, store, monitor, "fixture-api-key",
                         admin_token="fixture-admin-key", settings=settings)) as base, \
                    patch.object(mail, "refresh_access") as oauth, patch.object(mail, "imap_connect") as connect:
                def request(path, payload, key):
                    with urlopen(Request(base + path, json.dumps(payload).encode(),
                                         {"Authorization": "Bearer " + key}), timeout=2) as response:
                        return response.status, json.load(response)

                for index, provider in enumerate(("gmail", "qq", "163", "custom"), 1):
                    address = f"demo{index}@example.com"
                    request("/admin/api/import", {"text": address + "----fixture-secret", "provider": provider,
                            "imap_host": "mail.example.com"}, "fixture-admin-key")
                    mime = EmailMessage()
                    mime["Subject"] = "Your verification code"
                    mime["Message-ID"] = f"<fixture-{index}@example.com>"
                    mime.set_content(f"Your verification code is 04268{index}.")
                    date = datetime.fromtimestamp(time.time() + 5, timezone.utc).strftime("%d-%b-%Y %H:%M:%S %z")
                    client = Mock(capabilities=("IMAP4REV1",))
                    client.select.return_value = ("OK", [b"1"])
                    client.response.return_value = ("UIDVALIDITY", [b"1"])
                    client.xatom.return_value = ("OK", [])
                    client.uid.side_effect = [("OK", [b"1"]),
                        ("OK", [f'1 (UID 1 INTERNALDATE "{date}")'.encode()]),
                        ("OK", [(b"1", mime.as_bytes())])]
                    connect.return_value = client
                    status, _ = request("/v1/watches", {"email": address}, "fixture-api-key")
                    self.assertEqual(status, 202)
                    deadline = time.monotonic() + 3
                    while len(delivered) < index and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertEqual(delivered[-1], {"code": f"04268{index}"})
                    self.assertEqual(connect.call_args.args[0].provider, provider)
                    client.login.assert_called_once_with(address, "fixture-secret")
                oauth.assert_not_called()
