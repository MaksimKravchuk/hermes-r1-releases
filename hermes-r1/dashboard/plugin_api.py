"""The Rabbit R1 page: shows the QR code, lists connected R1s and disconnects them."""
import io
from urllib.parse import urlsplit

import qrcode
from fastapi import APIRouter, HTTPException, Request
from qrcode.image.svg import SvgPathImage

from hermes_cli import web_session_sockets, webapp_sign_in
from hermes_cli.dashboard_auth import get_provider
from hermes_cli.dashboard_auth.prefix import resolve_public_url

router = APIRouter()


def origin(request):
    """The public address an R1 can reach. The QR works only in the process that serves it."""
    url = urlsplit(resolve_public_url(request.app.state) or str(request.base_url))
    if not webapp_sign_in.applies(request) or url.scheme != "https" or url.path.strip("/"):
        raise HTTPException(409, "Open this page at the public HTTPS address of your Hermes, such as "
                                 "https://hermes.example.com. The R1 connects to that address.")
    return f"https://{url.netloc}"


@router.post("/qr")
def qr(request: Request):
    device, text = get_provider("r1").qr(origin(request))
    image = io.BytesIO()
    qrcode.make(text, image_factory=SvgPathImage, error_correction=qrcode.ERROR_CORRECT_L).save(image)
    return {"id": device, "svg": image.getvalue().decode()}


@router.get("/devices")
def devices(request: Request):
    """Connected R1s. One that signed out, or stayed offline for 30 days, has no login in Hermes."""
    found = get_provider("r1").devices()
    if webapp_sign_in.applies(request):
        with webapp_sign_in._records_lock:
            logins = set(webapp_sign_in._loaded(webapp_sign_in._home(request)))
        found = {key: device for key, device in found.items() if key in logins}
    return sorted(found.values(), key=lambda device: -device["connected"])


@router.delete("/devices/{device}")
def disconnect(device: str, request: Request):
    """Forget the R1, then end its Hermes login and close the chat it has open right now."""
    r1 = get_provider("r1")
    keys = {key for key, known in r1.devices().items() if known["id"] == device}
    r1.forget(keys)
    home = webapp_sign_in._home(request)
    with webapp_sign_in._records_lock:
        records = webapp_sign_in._loaded(home)
        logins = {records[key].login for key in keys if key in records}
        for key in [key for key, record in records.items() if record.login in logins]:
            del records[key]
        if logins and home:
            webapp_sign_in._write(home / webapp_sign_in.RECORD_PATH, records)
    for login in logins:
        web_session_sockets.close_all(login)
    return {"ok": True}
