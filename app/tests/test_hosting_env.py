import json
import stat

import pytest

from gateway.main import create_app
from scripts import make_hosting_env


def parse(path):
    return dict(line.split("=", 1) for line in path.read_text().splitlines())


def test_settings_file_is_private_prints_no_secrets_and_starts_the_app(tmp_path, monkeypatch, capsys):
    make_hosting_env.main(["--host", "https://entoli-demo.onrender.com", "--out", str(tmp_path / "out")])
    shown = capsys.readouterr().out
    env = parse(tmp_path / "out" / "settings.env")
    notes = (tmp_path / "out" / "notes.txt").read_text()

    for token in [*json.loads(env["ENTOLI_OWNER_TOKENS"]), *json.loads(env["ENTOLI_PROVISIONED_AGENTS"])]:
        assert token not in shown  # secrets go to the file, never to the terminal
        assert token in notes or any(token in line for line in notes.splitlines())
    assert stat.S_IMODE((tmp_path / "out" / "settings.env").stat().st_mode) == 0o600
    assert stat.S_IMODE((tmp_path / "out" / "notes.txt").stat().st_mode) == 0o600
    assert "BOC_REDIRECT_URI" not in env and "The bank step is off" in notes

    for name, value in env.items():
        monkeypatch.setenv(name, value)
    app = create_app(db_path=tmp_path / "h.sqlite3")
    connector, owner = next(iter(json.loads(env["ENTOLI_PROVISIONED_AGENTS"]))), next(iter(json.loads(env["ENTOLI_OWNER_TOKENS"])))
    assert app.state.identity.resolve(connector).agent_id is not None
    assert app.state.identity.resolve(owner).agent_id is None
    assert f"https://entoli-demo.onrender.com/mcp/t/{connector}" in notes


def test_bank_settings_are_copied_only_when_asked_and_the_redirect_matches_the_host(tmp_path):
    source = tmp_path / "bank.env"
    source.write_text("boc_sandbox_client_id=cid\nboc_sandbox_secret=sec\nBOC_SANDBOX_DEBTOR_ACCOUNT_ID=111\n"
                      "ENTOLI_DEMO_SUPPLIER_ACCOUNT_IDS=222\nUNRELATED=keep-out\n")
    make_hosting_env.main(["--host", "https://h.example.org", "--with-bank", "--bank-source", str(source), "--out", str(tmp_path / "o")])
    env = parse(tmp_path / "o" / "settings.env")
    assert env["BOC_REDIRECT_URI"] == "https://h.example.org/v1/bank/callback"
    assert env["boc_sandbox_client_id"] == "cid" and "UNRELATED" not in env


def test_refuses_a_non_https_host_and_missing_bank_settings(tmp_path):
    with pytest.raises(SystemExit):
        make_hosting_env.main(["--host", "http://plain.example.org", "--out", str(tmp_path / "x")])
    empty = tmp_path / "empty.env"
    empty.write_text("OTHER=1\n")
    with pytest.raises(SystemExit):
        make_hosting_env.main(["--host", "https://h.example.org", "--with-bank", "--bank-source", str(empty), "--out", str(tmp_path / "y")])
