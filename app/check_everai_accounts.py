"""Regression checks for non-blocking EverAI account loading."""
import json
import os
import tempfile

from backend.everai_dub import EverAIClient


def test_structurally_valid_accounts_survive_credit_probe_failure():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as handle:
        json.dump([{
            "success": True,
            "email": "test@example.com",
            "cookies": {"sessionid": "session", "csrftoken": "csrf"},
        }], handle)
        path = handle.name
    try:
        client = EverAIClient.__new__(EverAIClient)
        client.accounts_file = path
        client.log_fn = None
        client.accounts = []
        client._idx = 0
        client._csrf = ""
        client._raw_cookies = {}
        client._account_usable = lambda account: False
        client.load_accounts()
        assert len(client.accounts) == 1
        assert client.accounts[0]["email"] == "test@example.com"
    finally:
        os.remove(path)


def test_account_listing_keeps_unknown_credit_accounts():
    client = EverAIClient.__new__(EverAIClient)
    client.accounts = [{
        "success": True,
        "email": "test@example.com",
        "cookies": {"sessionid": "session", "csrftoken": "csrf"},
    }]
    client._raw_cookies = {}
    client._csrf = ""
    client.get_credits = lambda: None
    listed = client.list_accounts()
    assert listed == [{"email": "test@example.com", "credits": None, "live": False}]


if __name__ == "__main__":
    test_structurally_valid_accounts_survive_credit_probe_failure()
    test_account_listing_keeps_unknown_credit_accounts()
    print("PASS check_everai_accounts")
