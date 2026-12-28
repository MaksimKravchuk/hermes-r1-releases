"""Signs Rabbit R1s in to this Hermes with a one-time QR code."""
import base64
import hashlib
import json
import secrets
import threading
import time

from hermes_cli.dashboard_auth import (
    DashboardAuthProvider, ProviderError, RefreshExpiredError, Session, native_flow)
from plugins.plugin_storage import plugin_data_dir
from utils import atomic_write_text

RENEW_SECONDS = 12 * 3600  # how often an online R1 has to ask Hermes whether it is still welcome
SCAN_SECONDS = 600


def digest(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


class R1Logins(DashboardAuthProvider):
    """Each R1 holds one random secret. Hermes keeps only its SHA-256, so removing it is final."""

    name = "r1"
    display_name = "Rabbit R1"
    interactive_login = False
    refresh_reuse_detection = False
    single_account = True

    def __init__(self, path):
        self._path = path
        self._lock = threading.Lock()
        self._shown = {}  # digests from QR codes nobody has scanned yet

    def devices(self):
        """Read every time: another Hermes process may have disconnected an R1."""
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as error:
            raise ProviderError(f"Could not read {self._path}") from error

    def _save(self, devices):
        atomic_write_text(self._path, json.dumps(devices), mode=0o600)

    def _session(self, secret, device):
        return Session(
            user_id=f"r1-{device['id']}", email="", display_name=self.display_name, org_id="",
            provider=self.name, expires_at=int(time.time()) + RENEW_SECONDS,
            access_token=secret, refresh_token=secret)

    def qr(self, origin):
        """The id of a possible new R1 and the text of its QR code, good for one scan in two minutes."""
        now = int(time.time())
        secret, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        device = {"id": secrets.token_hex(8), "connected": now}
        with self._lock:
            self._shown = {k: d for k, d in self._shown.items() if d["connected"] > now - SCAN_SECONDS}
            self._shown[digest(secret)] = device
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
        pending = native_flow.register_pending(
            code_challenge=challenge.decode(), redirect_uri="http://127.0.0.1/r1", client_state="")
        code = native_flow.complete_pending(pending, session=self._session(secret, device))
        return device["id"], f"{origin}/#r1={code}.{verifier}"

    def verify_session(self, *, access_token):
        key = digest(access_token)
        device = self.devices().get(key)
        if device is None:
            with self._lock:
                device = self._shown.pop(key, None)
                if device is None:
                    return None
                device["connected"] = int(time.time())
                self._save({**self.devices(), key: device})
        return self._session(access_token, device)

    def refresh_session(self, *, refresh_token):
        session = self.verify_session(access_token=refresh_token)
        if session is None:
            raise RefreshExpiredError("This R1 was disconnected")
        return session

    def forget(self, keys):
        with self._lock:
            devices = self.devices()
            if keys & devices.keys():
                self._save({k: d for k, d in devices.items() if k not in keys})

    def revoke_session(self, *, refresh_token):
        self.forget({digest(refresh_token)})

    def start_login(self, **_):
        raise NotImplementedError("An R1 signs in with the QR code on the Rabbit R1 page")

    complete_login = start_login


def register(ctx):
    ctx.register_dashboard_auth_provider(R1Logins(plugin_data_dir("hermes-r1") / "devices.json"))
