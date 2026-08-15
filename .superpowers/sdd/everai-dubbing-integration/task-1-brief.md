# Task 1 Brief: Module EverAI client `backend/everai_dub.py`

**Files:**
- Create: `D:\ezmaxsub\app\backend\everai_dub.py`

**Interfaces:**
- Produces: `class EverAIClient` với các method:
  - `__init__(self, accounts_file: str, log_fn=None)`
  - `load_accounts() -> list[dict]`
  - `_pick_account() -> dict`
  - `dub_srt(self, srt_text, title="", speaker_id="vi_male_vanduy_mb", model_id="everai-v1.5", speed=1.0, pitch=1.0, volume=100, bitrate="128 kbps", audio_type="mp3", enhance=False) -> dict` trả `{success, audio_url, error}`
  - `download_audio(self, url, dest) -> str|None`
  - `get_credits() -> float`

## Yêu cầu chi tiết

Tạo file `backend/everai_dub.py` với nội dung SAU ĐÂY (code đầy đủ trong plan — chép chính xác):

```python
"""EverAI Dubbing client — gọi everai.vn API tạo lồng tiếng từ SRT."""
import json
import os
import re
import time
import urllib.request
import urllib.error
from urllib.parse import urljoin

BASE_URL = "https://www.everai.vn"
DUB_CREATE_URL = f"{BASE_URL}/voice-dubbing/create-request"
CREDIT_URL = f"{BASE_URL}/credit-info"
WS_URL = "wss://www.everai.vn/wstts/authenticated"

DEFAULT_SPEAKERS = {
    "🇻🇳 Nam - Văn Duy (MB)": "vi_male_vanduy_mb",
    "🇻🇳 Nữ - Thúy Tiên (MN)": "vi_female_thuytien_mn",
    "🇻🇳 Nữ - Khánh Huyền (MB)": "vi_female_khanhhuyentvc_mb",
}


def parse_srt(text):
    """Parse SRT text → list of {id, number, timestamp, text}."""
    subs = []
    for block in text.strip().replace("\r\n", "\n").split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) >= 3 and re.match(r"^\d+$", lines[0].strip()) and "-->" in lines[1].strip():
            subs.append({"id": f"sub{lines[0].strip()}", "number": int(lines[0].strip()),
                         "timestamp": lines[1].strip(), "text": " ".join(lines[2:]).strip()})
    return subs


class EverAIClient:
    def __init__(self, accounts_file, log_fn=None):
        self.accounts_file = accounts_file
        self.log = log_fn or (lambda m: print(m))
        self.accounts = []
        self._idx = 0
        self._csrf = ""
        self._raw_cookies = {}
        self.load_accounts()

    def load_accounts(self):
        if not os.path.exists(self.accounts_file):
            self.log(f"[everai] Không tìm thấy {self.accounts_file}")
            return
        try:
            with open(self.accounts_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            self.log(f"[everai] Lỗi đọc accounts: {e}")
            return
        self.accounts = [a for a in data if a.get("success") and a.get("cookies")
                         and a["cookies"].get("sessionid") and a["cookies"].get("csrftoken")]
        self.log(f"[everai] {len(self.accounts)} account sẵn sàng")
        if self.accounts:
            self._apply_account(self.accounts[0])

    def _apply_account(self, acc):
        cookies = acc.get("cookies", {})
        self._raw_cookies = {k: v for k, v in cookies.items() if k != "messages"}
        self._csrf = cookies.get("csrftoken", "")
        self.log(f"[everai] Dùng account: {acc.get('email')}")

    def _pick_account(self):
        if not self.accounts:
            raise RuntimeError("Không có account EverAI hợp lệ")
        acc = self.accounts[self._idx % len(self.accounts)]
        self._idx += 1
        self._apply_account(acc)
        return acc

    def get_credits(self):
        try:
            req = urllib.request.Request(CREDIT_URL)
            req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items()))
            with urllib.request.urlopen(req, timeout=10) as resp:
                return float(json.loads(resp.read().decode()).get("total_credits", 0))
        except Exception:
            return 0.0

    def dub_srt(self, srt_text, title="", speaker_id="vi_male_vanduy_mb", model_id="everai-v1.5",
                speed=1.0, pitch=1.0, volume=100, bitrate="128 kbps", audio_type="mp3", enhance=False):
        subs = parse_srt(srt_text)
        if not subs:
            return {"success": False, "audio_url": None, "error": "SRT rỗng hoặc sai định dạng"}
        self._pick_account()
        payload = {
            "title": title or "EzMaxSub dub",
            "subtitles": subs,
            "dub_mode": "auto",
            "audio_type": audio_type,
            "speed": str(speed), "pitch": str(pitch), "volume": str(volume),
            "bitrate": bitrate, "speaker_id": speaker_id, "model_id": model_id,
            "enhance_voice": enhance,
        }
        req = urllib.request.Request(DUB_CREATE_URL, data=json.dumps(payload).encode("utf-8"), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Origin", BASE_URL)
        req.add_header("Referer", f"{BASE_URL}/voice-dubbing")
        req.add_header("X-Requested-With", "XMLHttpRequest")
        req.add_header("X-CSRFToken", self._csrf)
        req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items()))
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            try:
                result = json.loads(e.read().decode())
            except Exception:
                return {"success": False, "audio_url": None, "error": f"HTTP {e.code}"}
        if result.get("status") != 1:
            return {"success": False, "audio_url": None, "error": str(result)}
        rid = result.get("result", {}).get("request_id", "")
        if not rid and isinstance(result.get("result"), str):
            rid = result["result"]
        self.log(f"[everai] request_id={rid}, chờ WebSocket...")
        ws_result = self._ws_wait(rid)
        return ws_result

    def _ws_wait(self, rid, timeout=300):
        import websocket
        cookie_str = "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items())
        try:
            ws = websocket.create_connection(WS_URL, header={"Cookie": cookie_str}, timeout=timeout)
            start = time.time()
            while time.time() - start < timeout:
                try:
                    ws.settimeout(5)
                    message = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if isinstance(message, bytes):
                    message = message.decode("utf-8", errors="replace")
                try:
                    data = json.loads(message)
                    if isinstance(data, str):
                        import ast
                        data = ast.literal_eval(data)
                except Exception:
                    continue
                if not isinstance(data, dict):
                    continue
                evt = data.get("dub_event")
                if not isinstance(evt, dict) or evt.get("request_id", "") != rid:
                    continue
                status = evt.get("status", "")
                audio_url = evt.get("url") or evt.get("part_url", "")
                if status == "d":
                    ws.close()
                    return {"success": True, "audio_url": audio_url, "error": None}
                if status == "e":
                    ws.close()
                    return {"success": False, "audio_url": None, "error": str(evt)}
            ws.close()
            return {"success": False, "audio_url": None, "error": "WebSocket timeout"}
        except Exception as e:
            return {"success": False, "audio_url": None, "error": str(e)}

    def download_audio(self, url, dest):
        try:
            full = urljoin(BASE_URL, url)
            req = urllib.request.Request(full)
            req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items()))
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            with open(dest, "wb") as f:
                f.write(data)
            return dest if os.path.getsize(dest) > 100 else None
        except Exception as e:
            self.log(f"[everai] Download lỗi: {e}")
            return None
```

## Kiểm tra

1. Syntax + import:
   `cd D:\ezmaxsub\app && py -3.12 -c "import sys; sys.path.insert(0,'.'); import backend.everai_dub as m; print('OK', hasattr(m,'EverAIClient'))"`
   Expected: `OK True`

2. Integration test (tùy chọn, tốn credit — NẾU làm):
   `cd D:\ezmaxsub\app && set PYTHONIOENCODING=utf-8&& py -3.12 -c "import sys; sys.path.insert(0,'.'); from backend.everai_dub import EverAIClient; c=EverAIClient(r'D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json'); print('credits', c.get_credits())"`
   → ít nhất `credits <số>` chạy được (không bắt buộc gọi dub_srt vì tốn credit + chờ lâu).

## Ghi chú
- KHÔNG commit git (project không có git).
- Viết report vào file (controller sẽ chỉ định).
