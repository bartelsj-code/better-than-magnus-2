import requests
from dataclasses import dataclass

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Tuple
import re



CHESS_API = "https://api.chess.com/pub"

class SeekerHTTP:
    def __init__(self, user_agent: str):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": user_agent,
            "Accept": "application/json",
        })
        self.base_url = CHESS_API.rstrip("/")

    def get(self, path: str):
        url = path if path.startswith("http") else f"{self.base_url}/{path.lstrip("/")}"
        response = self.session.get(url, timeout=(5,10))
        return response
    
def _status_to_is_valid(status: Optional[str]):
    if not status:
        return True
    else:
        return status not in ["closed:fair_play_violations","closed"]
    
def fetch_player_profile(http: SeekerHTTP, username: str):
    u = username.strip().lower()
    resp = http.get(f"player/{u}")

    result = {
        "status_code": resp.status_code,
        "username": u,
        "profile": None,
        "is_valid": None,
    }

    if resp.status_code == 200:
        data = resp.json()
        result["profile"] = data
        result["is_valid"] = _status_to_is_valid(data.get("status"))
        return result
    
    return result


_ARCHIVE_RE = re.compile(r"/games/(\d{4})/(\d{2})$")

def _parse_archive_ym(url: str):
    m = _ARCHIVE_RE.search(url)
    if not m:
        return None
    y, mm = int(m.group(1)), int(m.group(2))
    return y, mm

def fetch_archive_list(http: SeekerHTTP, username: str):
    u = username.strip().lower()
    resp = http.get(f"player/{u}/games/archives")

    out = {
        "status_code": resp.status_code,
        "username": u,
        "archives": [],
        "months": [],
    }

    if resp.status_code == 200:
        data = resp.json() or {}
        urls: List[str] = data.get("archives", []) or []
        out["archives"] = urls
        out["months"] = [ym for ym in (_parse_archive_ym(url) for url in urls) if ym is not None]
        return out

    return out

def _player_username(v) -> str:
    """Accepts either a dict {'username': ...} or a URL/string. Returns lowercase username or ''."""
    if isinstance(v, dict):
        u = v.get("username") or ""
        if u:
            return u.strip().lower()
        # sometimes '@id' exists
        atid = v.get("@id")
        if atid:
            return str(atid).rstrip("/").split("/")[-1].lower()
        return ""
    if v is None:
        return ""
    s = str(v).strip()
    if not s:
        return ""
    return s.rstrip("/").split("/")[-1].lower()

def _normalize_result2(g: dict) -> str | None:
    """
    Works with both schemas:
      - dict players: g['white']['result'], g['black']['result']
      - flat: g['white_result'], g['black_result']
    Returns '1-0' | '0-1' | '1/2-1/2' or None if ambiguous.
    """
    # dict-style
    w_res = None
    b_res = None
    w = g.get("white")
    b = g.get("black")
    if isinstance(w, dict):
        w_res = (w.get("result") or "").lower()
    if isinstance(b, dict):
        b_res = (b.get("result") or "").lower()
    # flat-style fallbacks
    w_res = w_res or (g.get("white_result") or "").lower()
    b_res = b_res or (g.get("black_result") or "").lower()

    # draws
    DRAW = {
        "stalemate","agreed","repetition","insufficient","50move","timevsinsufficient",
        "insufficient material","repetition of position","threefold repetition","draw"
    }
    WIN  = {"win","checkmated","timeout","resigned","abandoned","lose on time"}
    LOSS = {"checkmated","timeout","resigned","abandoned","lose on time"}

    if w_res in DRAW or b_res in DRAW:
        return "1/2-1/2"
    if w_res in WIN or b_res in LOSS:
        return "1-0"
    if b_res in WIN or w_res in LOSS:
        return "0-1"
    return None


# _DRAW = {
#     "stalemate", "agreed", "repetition", "insufficient", "50move", "timevsinsufficient",
#     "insufficient material", "repetition of position", "threefold repetition", "draw",
# }
# _WIN = {"win", "checkmated", "timeout", "resigned", "abandoned", "lose on time"}
# _LOSS = {"checkmated", "timeout", "resigned", "abandoned", "lose on time"}

# def _normalize_result(white_result: Optional[str], black_result: Optional[str]) -> Optional[str]:

#     w = (white_result or "").strip().lower()
#     b = (black_result or "").strip().lower()

#     if w in _DRAW or b in _DRAW:
#         return "1/2-1/2"
#     # If either side says explicit win/lose, prefer that
#     if w in _WIN or b in _LOSS:
#         return "1-0"
#     if b in _WIN or w in _LOSS:
#         return "0-1"
#     # Some payloads mark only the winner with 'win' and the other with a cause; handled above.
#     # If still ambiguous, return None so caller can skip or log.
#     return None

@dataclass
class ParsedGame:
    game_id: str
    white: str
    black: str
    result: str          # '1-0' | '0-1' | '1/2-1/2'
    rated: bool
    rules: str
    speed: str
    time_control: str | None
    end_time: Optional[datetime]
    end_epoch: Optional[int] = None


def fetch_month_games(http, handle: str, year: int, month: int) -> List[ParsedGame]:
    j = http.get(f"player/{handle.lower()}/games/{year:04d}/{month:02d}").json()
    out: List[ParsedGame] = []
    for g in j.get("games", []):
        url = g.get("url") or g.get("@id")
        if not url:
            continue

        white = _player_username(g.get("white"))
        black = _player_username(g.get("black"))
        if not white or not black:
            continue

        result = _normalize_result2(g)
        if result is None:
            # skip ambiguous records quietly
            continue

        end_epoch = g.get("end_time")
        end_dt = datetime.fromtimestamp(end_epoch, tz=timezone.utc) if end_epoch else None

        out.append(ParsedGame(
            game_id=str(url),
            white=white,
            black=black,
            result=result,
            rated=bool(g.get("rated", False)),
            rules=g.get("rules") or "chess",
            speed=g.get("time_class") or "",
            time_control=g.get("time_control"),
            end_time=end_dt,
            end_epoch=end_epoch,
        ))
    return out


# def fetch_month_games(http: SeekerHTTP, username: str, year: int, month: int) -> Dict[str, Any]:
#     """
#     Fetch one monthly archive and return a compact list of games with normalized fields.

#     Returns:
#       {
#         "status_code": int,
#         "username": str,
#         "year": int,
#         "month": int,
#         "games": List[{
#            "game_id": str,                 # we use the Chess.com 'url' as a stable id
#            "white": str,                   # username (lowercase)
#            "black": str,                   # username (lowercase)
#            "result": str,                  # '1-0' | '0-1' | '1/2-1/2'
#            "time_control": str,            # e.g. '600+0'
#            "rules": str,                   # 'chess', 'chess960', etc.
#            "speed": str,                   # time class: 'bullet' | 'blitz' | 'rapid' | 'daily'
#            "rated": bool,
#         }]
#       }
#     """
#     u = username.strip().lower()
#     mm = f"{month:02d}"
#     resp = http.get(f"player/{u}/games/{year}/{mm}")

#     out: Dict[str, Any] = {
#         "status_code": resp.status_code,
#         "username": u,
#         "year": year,
#         "month": month,
#         "games": [],
#     }

#     if resp.status_code != 200:
#         return out

#     payload = resp.json() or {}
#     for g in payload.get("games", []) or []:
#         # Pull fields with conservative defaults
#         url = g.get("url") or g.get("@id")  # 'url' is standard; '@id' sometimes appears
#         white = (g.get("white", {}) or {}).get("username") or ""
#         black = (g.get("black", {}) or {}).get("username") or ""

#         result = _normalize_result(
#             (g.get("white", {}) or {}).get("result"),
#             (g.get("black", {}) or {}).get("result"),
#         )
#         if not url or not white or not black or not result:
#             # Skip malformed/ambiguous entries quietly; we can log later
#             continue

#         out["games"].append({
#             "game_id": str(url),
#             "white": white.lower(),
#             "black": black.lower(),
#             "result": result,
#             "time_control": g.get("time_control") or "",
#             "rules": g.get("rules") or "chess",
#             "speed": g.get("time_class") or "",   # Chess.com calls this 'time_class'
#             "rated": bool(g.get("rated", False)),
#         })

#     return out