"""
TikTok LIVE auto-detect for the website LIVE banner.
Runs on GitHub Actions every 5 minutes. Checks if the TikTok account is live
and writes "on" / "off" into the Google Sheet (row: auto_status).

If the check fails (TikTok changed something, network error, etc.)
it does NOT change the sheet — so the banner keeps its last status
and the customer can still switch it manually (mode = on / off).
"""
import asyncio
import os
import sys

import requests
from TikTokLive import TikTokLiveClient

TIKTOK_USER = os.environ.get("TIKTOK_USER", "ll.win.win.sb").lstrip("@")
WEBHOOK_URL = os.environ.get("SHEET_WEBHOOK_URL", "")
TOKEN = os.environ.get("SHEET_TOKEN", "")


async def check_live(user: str) -> bool:
    client = TikTokLiveClient(unique_id="@" + user)
    return await client.is_live()


def update_sheet(live: bool) -> None:
    resp = requests.post(
        WEBHOOK_URL,
        json={"token": TOKEN, "live": live},
        timeout=30,
    )
    print("Sheet response:", resp.status_code, resp.text[:200])
    resp.raise_for_status()
    if '"ok":true' not in resp.text.replace(" ", ""):
        raise RuntimeError("Sheet did not accept the update — check the token / web app URL")


def main() -> int:
    if not WEBHOOK_URL or not TOKEN:
        print("Missing SHEET_WEBHOOK_URL or SHEET_TOKEN secret.")
        return 1
    try:
        live = asyncio.run(check_live(TIKTOK_USER))
    except Exception as e:  # TikTok blocked / changed / network issue
        print(f"Live check failed, sheet left unchanged: {type(e).__name__}: {e}")
        return 0  # don't mark the run as failed every 5 minutes
    print(f"@{TIKTOK_USER} is {'LIVE' if live else 'not live'}")
    update_sheet(live)
    return 0


if __name__ == "__main__":
    sys.exit(main())
