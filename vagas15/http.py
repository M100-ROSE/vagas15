from __future__ import annotations

import time
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

DEFAULT_HEADERS = {
    "User-Agent": UA,
    "Accept-Language": "pt-BR,pt;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
}


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(DEFAULT_HEADERS)
    adapter = HTTPAdapter(max_retries=2, pool_connections=8, pool_maxsize=8)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def get(
    session: requests.Session,
    url: str,
    *,
    timeout: int = 40,
    params: Optional[dict] = None,
    headers: Optional[dict] = None,
    expect_json: bool = False,
    pause: float = 0.0,
) -> Any:
    """GET com tratamento de encoding e, opcionalmente, JSON."""
    if pause:
        time.sleep(pause)
    r = session.get(url, params=params, headers=headers, timeout=timeout)
    r.raise_for_status()
    if expect_json:
        return r.json()
    ctype = (r.headers.get("content-type") or "").lower()
    if "charset=" not in ctype:
        r.encoding = r.apparent_encoding or "utf-8"
    return r.text
