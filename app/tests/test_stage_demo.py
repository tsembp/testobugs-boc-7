import threading
import time

import pytest
import uvicorn

from gateway.main import create_app
from scripts import stage_demo


@pytest.fixture
def live(tmp_path):
    import socket
    app = create_app(db_path=tmp_path / "s.sqlite3", seed_demo=True, demo_login=True, flag_secret=b"s")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="on"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{sock.getsockname()[1]}", app
    server.should_exit = True
    thread.join(5)


def test_staging_leaves_the_fake_invoice_alone_is_repeatable_and_leaves_no_ai_connected(live, capsys):
    base, app = live
    assert stage_demo.main(["--base", base]) == 0
    assert stage_demo.main(["--base", base]) == 0  # safe to run twice
    out = capsys.readouterr().out
    assert "left alone for the live demo" in out
    payments = app.state.invoice_guard.list_for("maria", None)
    assert payments["summary"]["ready"] == 4 and payments["summary"]["needs_you"] == 2 and payments["summary"]["blocked"] == 0
    assert len(payments["payments"]) == 6  # the second run created no duplicates
    assert all(not a["active"] for a in app.state.identity.list_agents("maria"))


def test_staging_needs_a_sign_in_when_demo_login_is_off(tmp_path, live, capsys):
    base, _ = live
    assert stage_demo.main(["--base", base, "--owner-token", "wrong"]) == 1
