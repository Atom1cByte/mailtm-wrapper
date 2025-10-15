import random
import string
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests


API_BASE = "https://api.mail.tm"


@dataclass
class Account:
    id: str
    address: str
    password: str
    token: Optional[str] = None


class MailTM:

    def __init__(self, base_url: str = API_BASE, session: Optional[requests.Session] = None):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/') }"

    def get_domains(self, page: int = 1) -> List[Dict[str, Any]]:
        
        resp = self.session.get(self._url(f"/domains?page={page}"))
        resp.raise_for_status()
        data = resp.json()
        return data.get("hydra:member", [])

    def _choose_domain(self) -> str:
        domains = self.get_domains()
        if not domains:
            raise RuntimeError("no domains available from mail.tm")
        return domains[0]["domain"]

    def create_account(self, username: Optional[str] = None, password: Optional[str] = None) -> Account:

        domain = self._choose_domain()
        if username is None:
            username = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
        if password is None:
            password = "".join(random.choices(string.ascii_letters + string.digits, k=12))

        address = f"{username}@{domain}"
        payload = {"address": address, "password": password}
        resp = self.session.post(self._url("/accounts"), json=payload)
        
        if resp.status_code not in (200, 201):
            
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            raise RuntimeError(f"failed to create account: {resp.status_code} {detail}")

        data = resp.json()
        return Account(id=data.get("id"), address=data.get("address"), password=password)

    def get_token(self, account: Account) -> str:
        
        payload = {"address": account.address, "password": account.password}
        resp = self.session.post(self._url("/token"), json=payload)
        resp.raise_for_status()
        data = resp.json()
        token = data.get("token")
        if not token:
            raise RuntimeError("token missing in response")
        account.token = token
        return token

    def _auth_headers(self, account: Account) -> Dict[str, str]:
        if not account.token:
            raise RuntimeError("account has no token, call get_token() first")
        return {"Authorization": f"Bearer {account.token}"}

    def get_messages(self, account: Account, page: int = 1) -> List[Dict[str, Any]]:
        
        resp = self.session.get(self._url(f"/messages?page={page}"), headers=self._auth_headers(account))
        resp.raise_for_status()
        data = resp.json()
        return data.get("hydra:member", [])

    def get_message(self, account: Account, message_id: str) -> Dict[str, Any]:
        resp = self.session.get(self._url(f"/messages/{message_id}"), headers=self._auth_headers(account))
        resp.raise_for_status()
        return resp.json()


if __name__ == "__main__":
    
    c = MailTM()
    ds = c.get_domains()
    print("eg:", ds[0]["domain"] if ds else "(none)")
