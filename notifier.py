import argparse
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


RADAR_URL = os.getenv("RADAR_URL", "https://yidinghuiziyou.com/ai/antigravity-reset/")
BEIJING = timezone(timedelta(hours=8))
TITLES = {"reset": "Antigravity 额度重置", "preview": "Antigravity 重置预告", "partial": "Antigravity 部分重置"}


def parse_items(html):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html)
    payload = "".join(json.loads(chunk) for chunk in chunks)
    decoder = json.JSONDecoder()
    for match in re.finditer(r'"items"\s*:\s*(?=\[)', payload):
        items, _ = decoder.raw_decode(payload, match.end())
        if items and isinstance(items[0], dict) and "announcedAt" in items[0]:
            return items
    raise ValueError("未找到重置雷达事件数组")


def fetch_items():
    request = Request(RADAR_URL, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
    })
    with urlopen(request, timeout=30) as response:
        return parse_items(response.read().decode())


def announced_at(item):
    return datetime.fromisoformat(item["announcedAt"])


def markdown(item):
    title = TITLES.get(item["kind"], item["kind"])
    if item.get("sameWave"):
        title += "（同一次重置后续）"
    time = announced_at(item).astimezone(BEIJING)
    scope = item.get("scope") or "未注明"
    header = f"## {title}\n北京时间：{time:%Y-%m-%d %H:%M}\n覆盖范围：{scope}\n\n"
    footer = f"\n\n[在 X 查看原帖]({item['url']}) | [打开重置雷达]({RADAR_URL})"
    summary = item.get("textZh") or item["text"]
    budget = 4096 - len((header + footer).encode())
    if len(summary.encode()) > budget:
        if budget < 3:
            raise ValueError("消息标题、范围和链接超出长度限制")
        summary = summary.encode()[:budget - 3].decode(errors="ignore") + "…"
    return header + summary + footer


def send(content):
    webhook = os.getenv("WECOM_WEBHOOK_URL")
    if not webhook:
        raise RuntimeError("缺少 WECOM_WEBHOOK_URL")
    data = json.dumps({"msgtype": "markdown", "markdown": {"content": content}}).encode()
    try:
        request = Request(webhook, data=data, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=30) as response:
            if response.status != 200 or json.load(response).get("errcode") != 0:
                raise RuntimeError("企业微信推送失败")
    except (URLError, ValueError, OSError) as exc:
        raise RuntimeError("企业微信请求失败：" + type(exc).__name__) from None


def save_state(path, seen):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"seen_ids": sorted(seen)}, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", type=Path, default=Path("state.json"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--test-latest", action="store_true")
    args = parser.parse_args(argv)

    allowed = {kind.strip() for kind in os.getenv("ALLOWED_KINDS", "reset,preview").split(",")}
    items = sorted((item for item in fetch_items() if item["kind"] in allowed), key=announced_at)
    deliver = print if args.dry_run else send
    if args.test_latest:
        if items:
            deliver(markdown(items[-1]))
        return

    seen = set()
    if args.state.exists():
        seen.update(json.loads(args.state.read_text(encoding="utf-8"))["seen_ids"])
    if not seen and not args.dry_run:
        save_state(args.state, {item["id"] for item in items})
        return

    for item in items:
        if item["id"] in seen:
            continue
        deliver(markdown(item))
        seen.add(item["id"])
        if not args.dry_run:
            save_state(args.state, seen)


if __name__ == "__main__":
    main()
