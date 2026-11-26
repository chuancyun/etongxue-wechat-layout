#!/usr/bin/env python3
"""One-command document -> typo check -> WeChat preview."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import check_typos  # noqa: E402
import extract_doc  # noqa: E402
import render_preview  # noqa: E402


def load_model(path):
    path = Path(path)
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    return extract_doc.build_model(path)


def main():
    parser = argparse.ArgumentParser(description="Build an Etongxue WeChat preview from a document")
    parser.add_argument("input", help="docx, md, txt or model JSON")
    parser.add_argument("--out", help="output preview HTML")
    parser.add_argument("--model-out", help="also write the model JSON")
    parser.add_argument("--no-fix", action="store_true", help="report typos without applying safe fixes")
    args = parser.parse_args()

    model = load_model(args.input)
    text = "\n".join(check_typos.walk_strings(model))
    fixes, warnings = check_typos.check_text(text)
    if fixes and not args.no_fix:
        model = check_typos.map_strings(model, check_typos.apply_fixes)

    page, render_warnings, stats = render_preview.build_page(model)
    issue = model.get("issue")
    out = Path(args.out or f"preview_{issue or 'article'}.html")
    out.write_text(page, encoding="utf-8")
    if args.model_out:
        Path(args.model_out).write_text(
            json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    print(f"预览已生成：{out.resolve()}")
    print(
        f"图片 {stats['images']} 张 / 名片链接 {stats['links']} 个 / 正文字符 {stats['chars']}"
    )
    if fixes:
        print(f"已自动修正 {len(fixes)} 处错别字：" if not args.no_fix else f"可修正 {len(fixes)} 处：")
        for item in fixes:
            print(f"- {item['before']} → {item['after']}  …{item['context']}…")
    if warnings:
        print(f"需人工确认 {len(warnings)} 处：")
        for item in warnings:
            print(f"- {item['message']}  …{item['context']}…")
    if render_warnings:
        print("排版警告：")
        for item in render_warnings:
            print(f"- {item}")


if __name__ == "__main__":
    main()
