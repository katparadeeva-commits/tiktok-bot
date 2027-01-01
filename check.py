import asyncio, json, os, sys
import urllib.parse, urllib.request
from pathlib import Path

import yt_dlp
from TikTokLive import TikTokLiveClient

USER = "max.natcorn"
STATE = Path("state.json")


def send(text):
    token = os.environ["BOT_TOKEN"]
    data = urllib.parse.urlencode(
        {"chat_id": os.environ["CHAT_ID"], "text": text}
    ).encode()
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30
    )


def check_videos(state):
    opts = {"extract_flat": True, "playlistend": 15, "quiet": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(
            f"https://www.tiktok.com/@{USER}", download=False
        )
    ids = [v["id"] for v in info["entries"]]
    if not ids:
        raise RuntimeError("TikTok не отдал список видео")
    seen = state.get("seen")
    if seen is None:
        state["seen"] = ids
        return
    for vid in reversed(ids):
        if vid not in seen:
            send(f"Новое видео!\nhttps://www.tiktok.com/@{USER}/video/{vid}")
            seen.append(vid)
    state["seen"] = seen[-200:]


async def check_live(state):
    live = await TikTokLiveClient(unique_id=USER).is_live()
    if live and not state.get("live"):
        send(f"Начался стрим!\nhttps://www.tiktok.com/@{USER}/live")
    state["live"] = live


def main():
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        send("Бот на связи. Проверяю TikTok...")
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    errors = []
    checks = {
        "видео": lambda: check_videos(state),
        "стрим": lambda: asyncio.run(check_live(state)),
    }
    for name, check in checks.items():
        try:
            check()
            print(f"{name}: проверка прошла")
        except Exception as e:
            errors.append(f"{name}: {type(e).__name__}: {e}")
    STATE.write_text(json.dumps(state))
    if errors:
        sys.exit("\n".join(errors))


main()
