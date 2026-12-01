#!/usr/bin/env python3
"""Refresh assets/volunteers.json from the shared Tencent Docs sheet."""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_URL = "https://docs.qq.com/sheet/DSGZmUU1rSnN2SkJo?tab=BB08J2"


def fetch(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/158 Safari/537.36"
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "ignore")


def parse_cells(page):
    pattern = re.compile(r"\[%22q%22,\[%22(.*?)%22,([\d.]+),([\d.]+)\]\]")
    rows = {}
    for match in pattern.finditer(page):
        text = urllib.parse.unquote(match.group(1))
        x = float(match.group(2))
        y = round(float(match.group(3)), 1)
        rows.setdefault(y, []).append((x, text))
    return rows


def nearest(cells, target_x, tolerance=14):
    for x, text in cells:
        if abs(x - target_x) <= tolerance:
            return text
    return ""


def parse_people(page):
    rows = parse_cells(page)
    header_y = next(
        (y for y in sorted(rows) if any("微信昵称" in text for _, text in rows[y])),
        None,
    )
    if header_y is None:
        raise SystemExit("没有找到表头“微信昵称”")
    header = rows[header_y]
    nick_x = next(x for x, text in header if "微信昵称" in text)
    type_x = next((x for x, text in header if "类型" in text), None)
    card_x = next((x for x, text in header if "名片名字" in text), None)
    link_x = next((x for x, text in header if "名片链接" in text), None)
    issue_cols = {}
    for x, text in header:
        match = re.search(r"(\d{1,3})\s*期", text)
        if match:
            issue_cols[x] = match.group(1)

    people = []
    for y in sorted(rows):
        if y <= header_y:
            continue
        cells = rows[y]
        nick = nearest(cells, nick_x)
        if not nick or nick == "微信昵称":
            continue
        issues = [
            issue
            for x, issue in issue_cols.items()
            if any(abs(cell_x - x) <= 14 and cell.strip() == "✅" for cell_x, cell in cells)
        ]
        people.append(
            {
                "wechat": nick,
                "type": nearest(cells, type_x) if type_x is not None else "志愿者",
                "card": nearest(cells, card_x) if card_x is not None else nick,
                "applink": nearest(cells, link_x) if link_x is not None else "",
                "issues": issues,
            }
        )
    return people, sorted(set(issue_cols.values()), key=int)


def merge(existing, fetched):
    old_by_key = {}
    for person in existing.get("people", []):
        for key in (person.get("card"), person.get("wechat")):
            if key:
                old_by_key[re.sub(r"\s+", "", key).lower()] = person
    merged = []
    seen = set()
    for person in fetched:
        key = re.sub(r"\s+", "", person.get("card") or person.get("wechat") or "").lower()
        old = old_by_key.get(key, {})
        item = dict(person)
        for field in ("aliases", "note"):
            if old.get(field):
                item[field] = old[field]
        merged.append(item)
        seen.add(key)
    for person in existing.get("people", []):
        key = re.sub(r"\s+", "", person.get("card") or person.get("wechat") or "").lower()
        if key not in seen:
            merged.append(person)
    return merged


def markdown(data):
    people = data["people"]
    circles = [person for person in people if person.get("type") == "圈子"]
    members = [person for person in people if person.get("type") != "圈子"]
    lines = [
        "# 志愿者、嘉宾与圈子名片链接",
        "",
        f"来源：[{data.get('source_title', '腾讯文档')}]({data.get('source')})，读取日期 {data.get('updated')}。机器可读版本以 `assets/volunteers.json` 为准。",
    ]
    if circles:
        lines += [
            "",
            "## 圈子",
            "",
            "| 名片名 | 类型 | 名片链接 | 备注 |",
            "|---|---|---|---|",
        ]
        for person in circles:
            lines.append(
                f"| {person.get('card', '')} | {person.get('type', '')} | `{person.get('applink', '')}` | {person.get('note', '') or '—'} |"
            )
    lines += [
        "",
        "## 志愿者与嘉宾",
        "",
        "| 微信昵称 | 名片名 | 类型 | 名片链接 | 参加期数 |",
        "|---|---|---|---|---|",
    ]
    for person in members:
        issues = " / ".join(person.get("issues") or []) or "—"
        if person.get("note"):
            issues = f"{issues}（{person['note']}）"
        lines.append(
            f"| {person.get('wechat', '')} | {person.get('card', '')} | {person.get('type', '')} | `{person.get('applink', '')}` | {issues} |"
        )
    lines += [
        "",
        "## 使用规则",
        "",
        "- 先按名片名匹配，再按微信昵称匹配；大小写和空格不敏感。",
        "- `type` 为 `圈子` 的名片单独列在「圈子」区，不混入志愿者名单。",
        "- 文章里写 `Ruby`、`Stevin`、`Zoey` 这类简称时，JSON 里的 `aliases` 负责兜底。",
        "- 查不到的名字不要套用同名的人；保留原名，并在交付时列出。",
        "- 名单新增或链接变更时，优先更新 `assets/volunteers.json`，再同步本表。",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Sync volunteer directory from Tencent Docs")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--json", default=str(ROOT / "assets" / "volunteers.json"))
    parser.add_argument("--md", default=str(ROOT / "references" / "volunteers.md"))
    args = parser.parse_args()

    page = fetch(args.url)
    fetched, issue_columns = parse_people(page)
    json_path = Path(args.json)
    existing = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else {}
    data = {
        "source": args.url,
        "source_title": "鹅同学志愿者与嘉宾名片链接",
        "appid": existing.get("appid", "wx07549f868f8b0342"),
        "nickname": existing.get("nickname", "照面丨关系网络"),
        "updated": __import__("datetime").date.today().isoformat(),
        "roles": existing.get("roles", []),
        "people": merge(existing, fetched),
    }
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path(args.md).write_text(markdown(data), encoding="utf-8")
    print(f"已同步 {len(data['people'])} 人，期数列：{', '.join(issue_columns) or '无'}")
    print(f"JSON：{json_path.resolve()}")
    print(f"Markdown：{Path(args.md).resolve()}")


if __name__ == "__main__":
    main()
