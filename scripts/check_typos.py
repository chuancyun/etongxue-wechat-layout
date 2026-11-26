#!/usr/bin/env python3
"""Rule-based typo check for Etongxue WeChat articles."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


# (pattern, replacement, flags, context_pattern)
SAFE_RULES = [
    (r"儿童学", "鹅同学", 0, None),
    (r"儿童\s*talk", "鹅同学 Talk", re.I, None),
    (r"鹅同学\s*talk", "鹅同学 Talk", re.I, None),
    (r"在次", "再次", 0, None),
    (r"以经", "已经", 0, None),
    (r"因该", "应该", 0, None),
    (r"即然", "既然", 0, None),
    (r"做为", "作为", 0, None),
    (r"帐号", "账号", 0, None),
    (r"登陆", "登录", 0, r"账号|微信|后台|系统|网页|客户端|APP|app"),
    (r"截止(?!日期|时间)", "截至", 0, r"目前|现在|今天|昨天|\d{4}"),
    (r"必需", "必须", 0, r"要|做|有|完成|满足"),
    (r"，{2,}", "，", 0, None),
    (r"。{2,}", "。", 0, None),
    (r"！{2,}", "！", 0, None),
    (r"？{2,}", "？", 0, None),
]

WARN_PATTERNS = [
    (r"的的|了了|是是|我我|他他|她她|它它", "疑似重复字"),
    (r"[\u4e00-\u9fff],", "中文后使用了半角逗号"),
    (r"[\u4e00-\u9fff]\.", "中文后使用了半角句号"),
    (r"[\u4e00-\u9fff];", "中文后使用了半角分号"),
    (r"其它", "“其它”建议统一为“其他”"),
]


def context(text, start, end, radius=18):
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    return text[left:right].replace("\n", " ")


def check_text(text):
    fixes = []
    warnings = []
    for pattern, replacement, flags, context_pattern in SAFE_RULES:
        for match in re.finditer(pattern, text, flags):
            if context_pattern and not re.search(
                context_pattern, text[max(0, match.start() - 12) : match.end() + 12], flags
            ):
                continue
            if match.group(0) == replacement:
                continue
            fixes.append(
                {
                    "before": match.group(0),
                    "after": replacement,
                    "context": context(text, match.start(), match.end()),
                }
            )
    for pattern, message in WARN_PATTERNS:
        for match in re.finditer(pattern, text):
            warnings.append(
                {
                    "message": message,
                    "before": match.group(0),
                    "context": context(text, match.start(), match.end()),
                }
            )
    return fixes, warnings


def apply_fixes(text):
    result = text
    for pattern, replacement, flags, context_pattern in SAFE_RULES:
        if context_pattern:
            result = re.sub(
                pattern,
                lambda m: replacement
                if re.search(
                    context_pattern,
                    result[max(0, m.start() - 12) : m.end() + 12],
                    flags,
                )
                else m.group(0),
                result,
                flags=flags,
            )
        else:
            result = re.sub(pattern, replacement, result, flags=flags)
    return result


def walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from walk_strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from walk_strings(item)


def map_strings(value, func):
    if isinstance(value, str):
        return func(value)
    if isinstance(value, list):
        return [map_strings(item, func) for item in value]
    if isinstance(value, dict):
        return {key: map_strings(item, func) for key, item in value.items()}
    return value


def main():
    parser = argparse.ArgumentParser(description="Check Etongxue article typos")
    parser.add_argument("input", help="model JSON, md or txt")
    parser.add_argument("--fix", action="store_true", help="apply safe fixes")
    parser.add_argument("--out", help="write fixed JSON/text")
    args = parser.parse_args()

    path = Path(args.input)
    is_json = path.suffix.lower() == ".json"
    raw = path.read_text(encoding="utf-8")
    if is_json:
        data = json.loads(raw)
        strings = list(walk_strings(data))
        text = "\n".join(strings)
    else:
        data = raw
        text = raw

    fixes, warnings = check_text(text)
    print(f"可自动修正 {len(fixes)} 处，需人工确认 {len(warnings)} 处")
    for item in fixes:
        print(f"- {item['before']} → {item['after']}  …{item['context']}…")
    for item in warnings:
        print(f"- 提示：{item['message']}  …{item['context']}…")

    if args.fix:
        if is_json:
            fixed = map_strings(data, apply_fixes)
            payload = json.dumps(fixed, ensure_ascii=False, indent=2)
        else:
            payload = apply_fixes(data)
        if args.out:
            Path(args.out).write_text(payload, encoding="utf-8")
            print(f"已写入：{Path(args.out).resolve()}")
        else:
            print(payload)


if __name__ == "__main__":
    main()
