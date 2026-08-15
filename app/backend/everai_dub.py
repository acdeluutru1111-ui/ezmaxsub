"""EverAI voice dubbing client.

Parses SRT text, dubs it through EverAI's voice-dubbing API using a pool of
accounts loaded from a JSON file, and downloads the resulting audio.
"""

import ast
import json
import re
import urllib.error
import urllib.request
from urllib.parse import urljoin

import websocket

BASE_URL = "https://www.everai.vn"
DUB_CREATE_URL = BASE_URL + "/voice-dubbing/create-request"
CREDIT_URL = BASE_URL + "/credit-info"
WS_URL = "wss://www.everai.vn/wstts/authenticated"

_TIMESTAMP_RE = re.compile(
    r"^(\d{1,2}:\d{2}:\d{2}[,.]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,.]\d{1,3})$"
)

_DEFAULT_SPEAKER_ID = "vi_male_vanduy_mb"
_DEFAULT_MODEL_ID = "everai-v1.6"

# Danh sách giọng EverAI (đồng bộ với SPEAKERS trong everai_voice.py gốc)
SPEAKERS = {
    "🇻🇳 Nam - Văn Duy (MB)": "vi_male_vanduy_mb",
    "🇻🇳 Nam - Lê Đức (MB)": "vi_male_leduc_mb",
    "🇻🇳 Nam - Lê Nghĩa (MB)": "vi_male_lenghia_mb",
    "🇻🇳 Nam - Minh Triết (MB)": "vi_male_minhtriet_mb",
    "🇻🇳 Nam - Lê Hoàng (MB)": "vi_male_lehoang_mb",
    "🇻🇳 Nam - Đăng Khoa (MB)": "vi_male_dangkhoa_mb",
    "🇻🇳 Nam - Đức Trọng (MB)": "vi_male_ductrong_mb",
    "🇻🇳 Nam - Trí Dũng (MN)": "vi_male_tridung_mn",
    "🇻🇳 Nam - Thành Trung (MN)": "vi_male_thanhtrung_mn",
    "🇻🇳 Nam - Gia Huy (MB)": "vi_male_giahuy_mb",
    "🇻🇳 Nam - Minh Quân (MB)": "vi_male_minhquan_mb",
    "🇻🇳 Nam - Minh Khang (MB)": "vi_male_minhkhang_mb",
    "🇻🇳 Nam - Tuấn Kiệt (MN)": "vi_male_tuankiet_mn",
    "🇻🇳 Nam - Văn Đức (MN)": "vi_male_vanduc_mn",
    "🇻🇳 Nữ - Thúy Tiên (MN)": "vi_female_thuytien_mn",
    "🇻🇳 Nữ - Thúy Trang (MB)": "vi_female_thuytrang_mb",
    "🇻🇳 Nữ - Kim Phượng (MB)": "vi_female_kimphuong_mb",
    "🇻🇳 Nữ - Thùy Linh (MB)": "vi_female_thuylinh_mb",
    "🇻🇳 Nữ - Hoài Thương (MB)": "vi_female_hoaithuong_mb",
    "🇻🇳 Nữ - Hoài An (MB)": "vi_female_hoaian_mb",
    "🇻🇳 Nữ - Hồng Ngân (MN)": "vi_female_hongngan_mn",
    "🇻🇳 Nữ - Trà My (MB)": "vi_female_tramanh_mb",
    "🇻🇳 Nữ - Hồng Hạnh (MN)": "vi_female_honghanh_mn",
    "🇻🇳 Nữ - Khánh Huyền (MB)": "vi_female_khanhhuyentvc_mb",
    "🇻🇳 Nữ - Khánh Linh (MB)": "vi_female_khanhlinh_mb",
    "🇻🇳 Nữ - Trân Anh (MB)": "vi_female_trananh_mb",
    "🇻🇳 Nữ - Kiều Nhi (MN)": "vi_female_kieunhi_mn",
    "🇻🇳 Nữ - Huyền Anh (MB)": "vi_female_huyenanh_mb",
    "🇻🇳 Nữ - Hà Cúc (MB)": "vi_female_hacuc_mb",
    "🇻🇳 Nữ - Thu Hiền (MB)": "vi_female_thuhien_mb",
    "🇻🇳 Nữ - Thu Hà (MN)": "vi_female_thuha_mn",
    "🇬🇧 EN Male - Echo": "en_male_echo_default",
    "🇬🇧 EN Female - Nova": "en_female_nova_default",
    "🇬🇧 EN Male - Onyx": "en_male_onyx_default",
    "🇬🇧 EN Male - Edward Thomas": "en_male_eward__thomas",
    "🇬🇧 EN Male - Lucas Brown": "en_male_lucas_brown",
    "🇬🇧 EN Female - Christopher": "en_famle_christopher",
    "🇬🇧 EN Male - James": "en_male_james_alexander",
    "🇬🇧 EN Male - Billy Joe": "en_male_billy_joe",
    "🇬🇧 EN Male - John Luke": "en_male_john_luke",
    "🇬🇧 EN Female - Sophia": "en_female_sophia",
    "🇬🇧 EN Female - Emily (US)": "en_female_emily_us",
    "🇬🇧 EN Female - Alice": "en_female_alice_default",
    "🇬🇧 EN Female - Jessica (AU)": "en_female_jessica_au",
    "🇬🇧 EN Female - Elara (BR)": "en_female_elara_br",
    "🇬🇧 EN Female - Meera (Indian)": "en_female_meera_indian",
    "🇨🇳 ZH Female - Liu Ying": "zh_female_liu-ying_default",
    "🇯🇵 JP Female - Yuki": "jp_female_yuki_default",
    "🇰🇷 KR Female - Seo-yeon": "kr_female_seo-yeon_default",
    "🇫🇷 FR Female - Camille": "fr_female_camille_default",
    "🇪🇸 ES Female - Elana": "es_female_elana_default",
}


def parse_srt(text):
    """Parse SRT text into a list of dicts: {id, number, timestamp, text}.

    Returns at least an empty list for invalid/empty input. If parsing fails
    (or the text contains no real cues), the raw text is kept as a single
    cue so the dub request still carries the content.
    """
    if not text or not isinstance(text, str):
        return []
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")

    cues = []
    for block in re.split(r"\n{2,}", text):
        lines = [ln for ln in block.split("\n")]
        if not lines:
            continue
        number = None
        if lines[0].strip().isdigit():
            number = int(lines[0].strip())
            lines = lines[1:]
        if not lines:
            continue
        if not _TIMESTAMP_RE.match(lines[0].strip()):
            continue
        timestamp = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        if not body:
            continue
        cues.append({
            "id": "sub%d" % (number if number is not None else len(cues) + 1),
            "number": number if number is not None else len(cues) + 1,
            "timestamp": timestamp,
            "text": body,
        })
    if not cues:
        return [{
            "id": "sub1",
            "number": 1,
            "timestamp": "00:00:00,000 --> 00:00:03,000",
            "text": text,
        }]
    return cues


class EverAIClient:
    """Client for EverAI voice dubbing with round-robin account rotation."""

    def __init__(self, accounts_file, log_fn=None):
        self.accounts_file = accounts_file
        self.log_fn = log_fn
        self.accounts = []
        self._idx = 0
        self._csrf = ""
        self._raw_cookies = {}
        self.load_accounts()

    def _log(self, msg):
        if self.log_fn:
            try:
                self.log_fn(str(msg))
            except Exception:
                pass

    def load_accounts(self):
        """Reload and filter accounts, then apply the first usable one.

        Filters out expired sessions by probing credit-info (a dead session
        returns the login page, so get_credits() returns None).
        """
        with open(self.accounts_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data = data.get("accounts") or data.get("data") or []
        accounts = []
        for entry in data if isinstance(data, list) else []:
            if not isinstance(entry, dict):
                continue
            if entry.get("success") is not True:
                continue
            cookies = entry.get("cookies")
            if not isinstance(cookies, dict):
                continue
            if cookies.get("sessionid") and cookies.get("csrftoken"):
                accounts.append(entry)
        # Keep structurally valid accounts available even when the credit
        # endpoint is temporarily unreachable. Credit/session validation is
        # performed lazily by _pick_account immediately before a TTS request.
        self.accounts = accounts
        self._log("Loaded %d EverAI accounts" % len(accounts))
        if self.accounts:
            self._apply_account(self.accounts[0])

    def _apply_account(self, acc):
        cookies = dict(acc.get("cookies") or {})
        cookies.pop("messages", None)
        self._raw_cookies = cookies
        self._csrf = cookies.get("csrftoken", "") or ""

    def list_speakers(self):
        """Trả danh sách giọng EverAI: [{label, voice_id}] để UI hiển thị dropdown."""
        return [{"label": label, "voice_id": vid} for label, vid in SPEAKERS.items()]

    def list_accounts(self):
        """Trả danh sách account còn session + credit, để UI hiển thị dropdown.

        Mỗi entry: {email, credits, live}. live=True khi session còn sống.
        """
        result = []
        saved = (self._raw_cookies, self._csrf)
        for entry in self.accounts:
            try:
                self._apply_account(entry)
                credits = self.get_credits()
            except Exception:
                credits = None
            result.append({
                "email": entry.get("email"),
                "credits": credits,
                "live": credits is not None,
            })
        # Restore trạng thái account trước đó
        self._raw_cookies, self._csrf = saved
        return result

    def _pick_account(self, account_email=None):
        """Pick the next account with remaining credits (round-robin).

        Nếu account_email được chỉ định, dùng đúng account đó (nếu còn credit).

        Raises RuntimeError if no usable account has credits.
        """
        if not self.accounts:
            raise RuntimeError("No valid EverAI accounts available")
        # Chọn account theo email nếu được yêu cầu
        if account_email:
            for acc in self.accounts:
                if acc.get("email") == account_email:
                    self._apply_account(acc)
                    credits = self.get_credits()
                    if credits is not None and credits > 0:
                        return acc
                    raise RuntimeError(
                        "Account %s không còn credit hoặc hết session" % account_email)
            raise RuntimeError("Không tìm thấy account %s" % account_email)
        # Ngược lại: round-robin qua account còn credit
        n = len(self.accounts)
        for _ in range(n):
            acc = self.accounts[self._idx % n]
            self._idx = (self._idx + 1) % n
            saved = (self._raw_cookies, self._csrf)
            self._apply_account(acc)
            credits = self.get_credits()
            if credits is not None and credits > 0:
                return acc
            # Restore previous account state if this one is unusable
            self._raw_cookies, self._csrf = saved
        raise RuntimeError("No EverAI account with remaining credits")

    def _cookie_str(self):
        return "; ".join("%s=%s" % (k, v) for k, v in self._raw_cookies.items())

    def get_credits(self):
        """Return total EverAI credits as float, or None if the session is dead.

        EverAI returns the login page (non-JSON) for expired sessions, which
        makes this return None. A live session with 0 credits returns 0.0.
        """
        req = urllib.request.Request(
            CREDIT_URL,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Cookie": self._cookie_str(),
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8", "replace"))
        except Exception:
            return None
        if not isinstance(payload, dict):
            return None
        val = payload.get("free_credits")
        if val is None:
            val = payload.get("total_credits")
        if val is None:
            return None
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    def _account_usable(self, acc):
        """True if the account's session is alive (credit-info returns JSON)."""
        saved = (self._raw_cookies, self._csrf)
        self._apply_account(acc)
        try:
            return self.get_credits() is not None
        finally:
            self._raw_cookies, self._csrf = saved

    def dub_srt(self, srt_text, title="", speaker_id=_DEFAULT_SPEAKER_ID,
                model_id=_DEFAULT_MODEL_ID, speed=1.0, pitch=1.0, volume=100,
                bitrate="128 kbps", audio_type="mp3", enhance=False,
                account_email=None):
        """Submit an SRT for dubbing and wait for the result via WebSocket.

        Nếu account_email được chỉ định, dùng đúng account đó (nếu còn credit).

        Returns {success, audio_url, error}.
        """
        subtitles = parse_srt(srt_text)
        acc = self._pick_account(account_email=account_email)
        payload = {
            "title": title,
            "subtitles": subtitles,
            "dub_mode": "auto",
            "audio_type": audio_type,
            "speed": str(speed),
            "pitch": str(pitch),
            "volume": str(volume),
            "bitrate": bitrate,
            "speaker_id": speaker_id,
            "model_id": model_id,
            "enhance_voice": bool(enhance),
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            DUB_CREATE_URL,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Origin": BASE_URL,
                "Referer": BASE_URL + "/voice-dubbing",
                "X-Requested-With": "XMLHttpRequest",
                "X-CSRFToken": self._csrf,
                "Cookie": self._cookie_str(),
                "User-Agent": "Mozilla/5.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            self._log("EverAI dub HTTP %s: %s" % (e.code, err_body))
            return {"success": False, "audio_url": None,
                    "error": err_body or "HTTP %d" % e.code}
        except Exception as e:
            self._log("EverAI dub request error: %s" % e)
            return {"success": False, "audio_url": None, "error": str(e)}

        try:
            result = json.loads(raw)
        except Exception:
            result = {"status": 0, "result": raw}
        if result.get("status") != 1:
            self._log("EverAI dub not accepted: %s" % result)
            return {"success": False, "audio_url": None, "error": str(result)}

        rid = None
        inner = result.get("result")
        if isinstance(inner, str):
            rid = inner
        elif isinstance(inner, dict):
            rid = inner.get("request_id")
        if not rid:
            return {"success": False, "audio_url": None,
                    "error": "No request_id in response: %s" % result}
        return self._ws_wait(rid)

    def _ws_wait(self, rid, timeout=300):
        """Wait on the WebSocket until the dubbing event for rid finishes."""
        cookie_str = self._cookie_str()
        try:
            ws = websocket.create_connection(
                WS_URL,
                header={
                    "Cookie": cookie_str,
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                },
            )
        except Exception as e:
            self._log("EverAI WS connect error: %s" % e)
            return {"success": False, "audio_url": None, "error": str(e)}

        import time
        deadline = time.time() + timeout
        try:
            while time.time() < deadline:
                try:
                    ws.settimeout(5)
                    message = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                except Exception as e:
                    return {"success": False, "audio_url": None, "error": str(e)}

                if message is None:
                    continue
                if isinstance(message, bytes):
                    message = message.decode("utf-8", "replace")
                if not isinstance(message, str):
                    continue

                try:
                    data = json.loads(message)
                except Exception:
                    # Fallback: server sometimes sends single-quoted Python-ish dicts
                    if message.lstrip().startswith(("{", "'")):
                        try:
                            data = ast.literal_eval(message)
                        except Exception:
                            continue
                    else:
                        continue
                # Server wraps the JSON payload in a JSON string; unwrap.
                for _ in range(3):
                    if isinstance(data, str):
                        try:
                            data = json.loads(data)
                        except Exception:
                            # Inner payload uses single quotes (Python dict literal)
                            try:
                                data = ast.literal_eval(data)
                            except Exception:
                                break
                    else:
                        break
                if not isinstance(data, dict):
                    continue
                evt = None
                for key in ("tts_event", "part_event", "dub_event"):
                    candidate = data.get(key)
                    if isinstance(candidate, dict):
                        evt = candidate
                        break
                if not isinstance(evt, dict):
                    continue
                if evt.get("request_id") != rid:
                    continue
                status = evt.get("status")
                if status == "d":
                    url = evt.get("url") or evt.get("part_url")
                    return {"success": True, "audio_url": url, "error": None}
                if status == "e":
                    return {"success": False, "audio_url": None,
                            "error": str(evt)}
        finally:
            try:
                ws.close()
            except Exception:
                pass
        return {"success": False, "audio_url": None, "error": "WebSocket timeout"}

    def download_audio(self, url, dest):
        """Download audio from url (joined with BASE_URL) into dest.

        Returns dest if the file is larger than 100 bytes, else None.
        """
        full_url = urljoin(BASE_URL, url)
        req = urllib.request.Request(
            full_url,
            headers={"User-Agent": "Mozilla/5.0", "Cookie": self._cookie_str()},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
        except Exception as e:
            self._log("EverAI download error: %s" % e)
            return None
        if len(data) <= 100:
            return None
        with open(dest, "wb") as f:
            f.write(data)
        return dest
