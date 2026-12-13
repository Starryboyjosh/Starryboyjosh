#!/usr/bin/env python3
"""Regenerate the terminal header from its immutable animated template.
Only public GitHub data is requested. Failed requests leave the last image intact.
"""
import json
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from PIL import Image, ImageDraw, ImageFont, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
USER = "Starryboyjosh"
API = "https://api.github.com"
NOW = datetime.now(timezone.utc)
BG = (22, 24, 39)
LAV = (201, 164, 239)
CYAN = (149, 225, 255)
GOLD = (255, 211, 112)

def request(path):
    # Public endpoints; no personal access token or private scope needed.
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "starfetch-profile"}
    with urlopen(Request(API + path, headers=headers), timeout=30) as response:
        return json.load(response)

def pages(path, limit=None):
    result = []
    for page in range(1, (limit or 100) + 1):
        batch = request(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        result.extend(batch)
        if len(batch) < 100:
            break
    return result

def get_stats():
    user = request(f"/users/{USER}")
    repos = pages(f"/users/{USER}/repos?type=owner")
    events = pages(f"/users/{USER}/events/public", 3)
    days = [NOW.date() - timedelta(days=i) for i in range(13, -1, -1)]
    day_set = set(days)
    counts = Counter()
    for event in events:
        day = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00")).date()
        if day in day_set:
            counts[day] += 1
    return user, sum(r["stargazers_count"] for r in repos), [counts[d] for d in days]

def render(stats):
    user, stars, counts = stats
    source = ROOT / "assets/fastfetch-template.gif"
    target = ROOT / "assets/fastfetch.gif"
    font = ImageFont.truetype("DejaVuSansMono.ttf", 15)
    small = ImageFont.truetype("DejaVuSansMono.ttf", 12)
    frames, durations = [], []
    with Image.open(source) as gif:
        for frame in ImageSequence.Iterator(gif):
            im = frame.convert("RGB")
            d = ImageDraw.Draw(im)
            background = im.getpixel((870, 410))
            d.rectangle((320, 320, 879, 434), fill=background)
            d.text((320, 327), "GitHub Activity", font=font, fill=LAV)
            d.line((320, 348, 854, 348), fill=LAV)
            d.text((320, 356), f"Repos: {user['public_repos']}    Stars: {stars}", font=font, fill=GOLD)
            d.text((320, 376), f"Followers: {user['followers']}    Following: {user['following']}", font=font, fill=CYAN)
            d.text((320, 399), "Public events / 14d", font=small, fill=LAV)
            d.text((320, 414), f"{sum(counts)} recent events", font=small, fill=CYAN)
            peak = max(1, max(counts))
            for i, count in enumerate(counts):
                x = 565 + i * 20
                h = max(3, round(28 * count / peak))
                d.rectangle((x, 426-h, x+14, 426), fill=CYAN if count else (46, 47, 72))
            frames.append(im)
            durations.append(frame.info.get("duration", 120))
    tmp = target.with_suffix(".tmp.gif")
    frames[0].save(tmp, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True, disposal=1)
    with Image.open(tmp) as check:
        assert check.size == (880, 486) and check.n_frames > 1
    tmp.replace(target)

if __name__ == "__main__":
    render(get_stats())
