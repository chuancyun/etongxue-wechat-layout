#!/usr/bin/env python3
"""Render an Etongxue WeChat article model into a standalone preview HTML."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
BODY_FONT = "Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif"
SANS_FONT = "'PingFang SC','Microsoft YaHei',Arial,sans-serif"


def norm(value: str) -> str:
    return re.sub(r"\s+", "", value or "").lower()


def load_volunteers():
    path = ROOT / "assets" / "volunteers.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    index = {}
    duplicates = []
    for person in data.get("people", []):
        keys = [person.get("card"), person.get("wechat"), *(person.get("aliases") or [])]
        for key in keys:
            if not key:
                continue
            key = norm(key)
            if key in index and index[key] is not person:
                duplicates.append(key)
            else:
                index[key] = person
    return data, index, duplicates


class Renderer:
    def __init__(self, model):
        self.model = model
        self.blocks = model.get("blocks") or []
        self.vol_data, self.vol_index, self.vol_duplicates = load_volunteers()
        self.warnings = []
        self.question_count = sum(1 for block in self.walk_blocks(self.blocks) if block.get("type") == "question")
        self.question_no = 0
        self.chapter_no = 0
        self.first_question = True
        self.first_in_chapter = False
        self.interviewer = None
        self.in_question = False
        self.first_dialogue = False

    def walk_blocks(self, blocks):
        for block in blocks:
            if not isinstance(block, dict):
                continue
            yield block
            nested = block.get("questions") or []
            if isinstance(nested, list):
                yield from self.walk_blocks(nested)

    def volunteer(self, name, applink=None, path=None):
        name = (name or "").strip()
        if not name:
            return ""
        person = None
        if applink:
            person = {"card": name, "applink": applink}
        else:
            person = self.vol_index.get(norm(name))
        if not person:
            self.warnings.append(f"志愿者未匹配到名片：{name}")
            return html.escape(name)
        return self.person_html(person, name, path)

    def person_html(self, person, display=None, path=None):
        name = (display or person.get("card") or "").strip()
        if not name:
            return ""
        appid = self.vol_data.get("appid", "wx07549f868f8b0342")
        nickname = self.vol_data.get("nickname", "照面丨关系网络")
        link = person.get("applink") or ""
        if not link:
            self.warnings.append(f"名片链接为空：{name}")
            return html.escape(name)
        return (
            f'<a class="weapp_text_link js_weapp_entry" style="color:#576B95;text-decoration:none;" '
            f'data-miniprogram-type="text" '
            f'data-miniprogram-appid="{html.escape(appid, quote=True)}" '
            f'data-miniprogram-path="{html.escape(path or person.get("path") or "", quote=True)}" '
            f'data-miniprogram-nickname="{html.escape(nickname, quote=True)}" '
            f'data-miniprogram-servicetype="0" '
            f'data-miniprogram-applink="{html.escape(link, quote=True)}">'
            f"{html.escape(name)}</a>"
        )

    def guest_candidates(self, guest, label):
        candidates = []
        tail = label.rsplit("：", 1)[-1].strip() if "：" in label else ""
        if tail and len(tail) <= 40:
            candidates.append(tail)
        raw = re.split(r"[｜|]", (guest or "").strip())[0].strip()
        if raw:
            candidates.append(raw)
            match = re.match(r"^([^（(]+)[（(]([^）)]+)[）)]$", raw)
            if match:
                first, second = match.group(1).strip(), match.group(2).strip()
                candidates += [first, second]
                first_cjk = bool(re.search(r"[\u4e00-\u9fff]", first))
                second_cjk = bool(re.search(r"[\u4e00-\u9fff]", second))
                if second_cjk and not first_cjk:
                    candidates.append(f"{second} {first}")
                elif first_cjk and not second_cjk:
                    candidates.append(f"{first} {second}")
        seen = set()
        unique = []
        for candidate in candidates:
            candidate = candidate.strip()
            if candidate and candidate not in seen:
                seen.add(candidate)
                unique.append(candidate)
        return sorted(unique, key=len, reverse=True)

    def intro_label(self, block):
        label = block.get("label") or ""
        spans = []
        link = block.get("link") or {}
        guest_person = None
        guest_text = ""
        if link.get("name") and link["name"] in label:
            guest_text = link["name"]
            guest_person = {
                "card": guest_text,
                "applink": link.get("applink") or "",
                "path": link.get("path"),
            }
        else:
            guest = block.get("guest") or self.model.get("guest")
            for candidate in self.guest_candidates(guest, label):
                person = self.vol_index.get(norm(candidate))
                if person and candidate in label and candidate != "鹅同学":
                    guest_text, guest_person = candidate, person
                    break
        if guest_person:
            start = label.find(guest_text)
            spans.append((start, start + len(guest_text), guest_person, guest_text))
        if not spans:
            return self.inline(label)
        spans.sort(key=lambda item: item[0])
        out = []
        position = 0
        for start, end, person, text in spans:
            out.append(self.inline(label[position:start]))
            out.append(self.person_html(person, text))
            position = end
        out.append(self.inline(label[position:]))
        return "".join(out)

    def inline(self, text):
        text = str(text or "")
        tokens = []

        def keep(match):
            tokens.append(match.group(1).strip())
            return f"\x00V{len(tokens) - 1}\x00"

        text = re.sub(r"\{\{v:([^}]+)\}\}", keep, text)
        out = html.escape(text, quote=False)
        out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
        out = re.sub(
            r"==(.+?)==",
            r'<span leaf="" style="color:#3156A3;font-weight:700;">\1</span>',
            out,
        )
        for index, name in enumerate(tokens):
            out = out.replace(f"\x00V{index}\x00", self.volunteer(name))
        return out.replace("\n", "<br>")

    def image(self, src, ratio=None, width=554):
        src = (src or "").strip()
        if not src:
            self.warnings.append("存在空图片地址")
            return ""
        try:
            width = int(float(width))
        except (TypeError, ValueError):
            width = 554
        style = f"width:{width}px;height:auto;"
        ratio_attr = ""
        if ratio:
            try:
                ratio = float(ratio)
                height = max(1, round(width * ratio))
                style = f"width:{width}px;height:{height}px;"
                ratio_attr = f' data-ratio="{ratio:g}"'
            except (TypeError, ValueError):
                pass
        return (
            f'<img src="{html.escape(src, quote=True)}" class="rich_pages wxw-img"'
            f'{ratio_attr} style="{style}" data-aistatus="1">'
        )

    def cover(self, block):
        img = self.image(block.get("src"), block.get("ratio"), block.get("width", 554))
        if not img:
            return ""
        return (
            '<section style="margin:0 8px 26px;padding:0 0 20px;">'
            '<section style="text-align:center;" nodeleaf="">'
            f"{img}"
            "</section>"
            "</section>"
        )

    def intro(self, block):
        label = block.get("label") or ""
        editor = (block.get("editor") or self.model.get("editor") or self.model.get("author") or "").strip()
        label_html = self.intro_label(block)
        paragraphs = block.get("paragraphs") or []
        card_margin = "18px 8px 0" if editor else "18px 8px 38px"
        parts = [
            f'<section style="margin:{card_margin};padding:13px 16px 14px;background:#F2F4F8;border-left:3px solid #C8CBD1;border-radius:0 6px 6px 0;">',
            f'<p style="margin:0 0 6px;color:#363A42;font-family:{SANS_FONT};font-size:15px;line-height:1.7;">'
            f'<strong><span leaf="">{label_html}</span></strong></p>',
        ]
        circle_linked = False
        for paragraph in paragraphs:
            if not circle_linked and "鹅同学" in paragraph:
                paragraph = paragraph.replace("鹅同学", "{{v:鹅同学}}", 1)
                circle_linked = True
            parts.append(
                f'<p style="margin:6px 0 0;color:#686965;font-family:{SANS_FONT};font-size:13px;line-height:1.75;">'
                f'<span leaf="">{self.inline(paragraph)}</span></p>'
            )
        if self.vol_index.get(norm("鹅同学")) and not circle_linked:
            self.warnings.append("导读正文没有「鹅同学」，无法设置圈子名片链接")
        parts.append("</section>")
        if editor:
            person = self.vol_index.get(norm(editor))
            if person:
                editor_html = "编辑：" + self.person_html(person, editor)
            else:
                self.warnings.append(f"编辑未匹配到名片：{editor}")
                editor_html = "编辑：" + html.escape(editor)
            parts.append(
                f'<p style="margin:8px 10px 38px;text-align:right;color:#9A9CA1;font-family:{SANS_FONT};font-size:12px;line-height:1.6;letter-spacing:0.3px;">'
                f'<span leaf="">{editor_html}</span></p>'
            )
        else:
            self.warnings.append("导语缺少编辑姓名，请补充 editor 或 --editor")
        return "".join(parts)

    def chapter(self, block):
        self.chapter_no += 1
        number = str(block.get("number") or "").strip() or f"{self.chapter_no:02d}"
        title = block.get("title") or ""
        self.first_in_chapter = True
        self.in_question = False
        self.interviewer = None
        return (
            '<section style="margin:72px 8px 22px;padding:24px 12px 22px;text-align:center;border-top:1px solid #D5DAE3;border-bottom:1px solid #D5DAE3;">'
            '<p style="margin:0 0 12px;text-align:center;line-height:1;">'
            f'<span style="display:inline-block;width:40px;height:40px;line-height:40px;border:1px solid #3156A3;border-radius:50%;color:#3156A3;font-family:{SANS_FONT};font-size:15px;font-weight:700;letter-spacing:0.5px;text-align:center;">'
            f'<span leaf="">{html.escape(number)}</span></span></p>'
            f'<p style="margin:0;text-align:center;color:#30343C;font-family:{SANS_FONT};font-size:17px;line-height:1.5;font-weight:700;letter-spacing:2px;">'
            f'<span leaf="">{self.inline(title)}</span></p>'
            "</section>"
        )

    def question(self, block):
        self.question_no += 1
        number = str(block.get("number") or "").strip() or f"{self.question_no:02d}"
        total = block.get("total") or self.question_count or self.question_no
        margin_top = 14 if (self.first_in_chapter or self.first_question) else 40
        self.first_in_chapter = False
        self.first_question = False
        self.in_question = True
        self.interviewer = None
        self.first_dialogue = True
        return (
            f'<section style="margin:{margin_top}px 8px 18px;padding:13px 16px 14px;background:#F2F4F8;border-left:3px solid #3156A3;border-radius:0 6px 6px 0;">'
            f'<p style="margin:0 0 4px;color:#7A8AAD;font-family:{SANS_FONT};font-size:12px;line-height:1.4;letter-spacing:1px;">'
            f'<span leaf="">{html.escape(number)} / {html.escape(str(total))}</span></p>'
            f'<h2 style="margin:0;color:#20242B;font-family:{SANS_FONT};font-size:18px;line-height:1.55;font-weight:700;">'
            f'<span leaf="">{self.inline(block.get("title") or "")}</span></h2>'
            "</section>"
        )

    def dialogue(self, block):
        speaker = (block.get("speaker") or "").strip()
        role = block.get("role")
        if self.first_dialogue and speaker and not self.interviewer:
            self.interviewer = speaker
        if self.first_dialogue and not role:
            role = "question"
        role = role or ("question" if speaker and speaker == self.interviewer else "answer")
        margin = "12px 4px 16px" if self.first_dialogue else "14px 4px 10px"
        color = "#6E7178" if role == "question" else "#3156A3"
        body_color = "#333842" if role == "question" else "#000"
        self.first_dialogue = False
        label = f"{html.escape(speaker)}：" if speaker else ""
        return (
            f'<p style="box-sizing:border-box;margin:{margin};padding:5px 0;color:{body_color};font-family:{BODY_FONT};font-size:16px;line-height:27px;text-align:justify;letter-spacing:0.6px;">'
            f'<strong style="margin-right:2px;font-family:{SANS_FONT};font-size:15px;color:{color};">'
            f'<span leaf="">{label}</span></strong>'
            f'<span leaf="">{self.inline(block.get("text") or "")}</span></p>'
        )

    def paragraph(self, block):
        return (
            f'<p style="box-sizing:border-box;margin:9px 4px;padding:4px 0;font-weight:400;color:#20242B;font-family:{BODY_FONT};font-size:16px;line-height:27px;text-align:justify;letter-spacing:0.6px;">'
            f'<span leaf="">{self.inline(block.get("text") or "")}</span></p>'
        )

    def figure(self, block):
        img = self.image(block.get("src"), block.get("ratio"), block.get("width", 554))
        if not img:
            return ""
        caption = block.get("caption")
        caption_html = ""
        if caption:
            caption_html = (
                f'<figcaption style="margin:9px 6px 0;color:#96989D;font-family:{SANS_FONT};font-size:12px;line-height:1.65;text-align:center;letter-spacing:0.15px;">'
                f'<span leaf="">{self.inline(caption)}</span></figcaption>'
            )
        return (
            '<figure style="margin:28px auto 34px;width:100%;max-width:100%;">'
            '<section style="text-align:center;" nodeleaf="">'
            f"{img}"
            "</section>"
            f"{caption_html}"
            "</figure>"
        )

    def separator(self, block):
        return (
            '<section style="margin:40px 8px 26px;border-top:1px solid #D8D9DC;">'
            '<span leaf=""><br></span></section>'
        )

    def note(self, block):
        return (
            f'<p style="margin:9px 6px 0;color:#96989D;font-family:{SANS_FONT};font-size:12px;line-height:1.65;text-align:center;letter-spacing:0.15px;">'
            f'<span leaf="">{self.inline(block.get("text") or "")}</span></p>'
        )

    def quote(self, block):
        return (
            '<blockquote style="margin:28px 8px;padding:16px 18px;border:0;border-left:3px solid #C8CBD1;">'
            f'<p style="margin:0;color:#686965;font-family:{SANS_FONT};font-size:14px;line-height:1.85;">'
            f'<span leaf="">{self.inline(block.get("text") or "")}</span></p></blockquote>'
        )

    def credits(self, block):
        roles = block.get("roles") or []
        parts = [
            '<section style="margin:56px 8px 10px;padding-top:23px;border-top:1px solid #D8D9DC;">',
            f'<h2 style="margin:0 0 6px;color:#30343C;font-family:{SANS_FONT};font-size:20px;line-height:1.45;">'
            '<span leaf="">特别鸣谢</span></h2>',
            f'<p style="margin:0 0 22px;color:#999A9D;font-family:{SANS_FONT};font-size:13px;line-height:1.7;">'
            '<span leaf="">本期 Talk 志愿者</span></p>',
        ]
        if not roles:
            self.warnings.append("志愿者名单缺失，请提醒用户补充")
            parts.append(
                f'<p style="margin:0;padding:9px 0;color:#C0392B;font-family:{SANS_FONT};font-size:14px;line-height:1.65;">'
                '<span leaf="">（志愿者名单待补充）</span></p>'
            )
        for item in roles:
            role = (item.get("role") or "志愿者").strip()
            names = item.get("names") or []
            if isinstance(names, str):
                names = [names]
            rendered = []
            if not names:
                self.warnings.append(f"志愿者名单缺少：{role}")
            for name in names:
                if isinstance(name, dict):
                    display = name.get("name") or ""
                    rendered.append(
                        self.volunteer(display, name.get("applink"), name.get("path"))
                    )
                else:
                    rendered.append(self.volunteer(name))
            names_html = "、".join(rendered) if rendered else '<span style="color:#C0392B;">（待补充）</span>'
            parts.append(
                f'<p style="margin:0;padding:9px 0;border-bottom:1px solid #ECECEE;color:#44474D;font-family:{SANS_FONT};font-size:14px;line-height:1.65;">'
                f'<span style="display:inline-block;width:112px;color:#8A8C91;"><span leaf="">{html.escape(role)}</span></span>'
                f"<strong><span leaf=\"\">{names_html}</span></strong></p>"
            )
        parts.append("</section>")
        return "".join(parts)

    def render_block(self, block):
        kind = block.get("type")
        method = getattr(self, kind, None) if isinstance(kind, str) else None
        if kind == "html":
            return block.get("html") or ""
        if method is None:
            self.warnings.append(f"未知 block 类型：{kind}")
            return self.paragraph(block) if block.get("text") else ""
        result = method(block)
        nested = block.get("questions") or []
        if kind == "chapter" and nested:
            result += "".join(self.render_block(child) for child in nested)
        if kind == "question":
            nested = block.get("paragraphs") or block.get("body") or []
            result += "".join(self.render_block(child) for child in nested)
        return result

    def render(self):
        if not self.blocks:
            self.warnings.append("正文为空")
        if self.blocks and self.blocks[0].get("type") != "cover":
            self.warnings.append("正文没有以头图开头")
        if not any(block.get("type") == "credits" for block in self.walk_blocks(self.blocks)):
            self.warnings.append("志愿者名单缺失，请提醒用户补充")
        if self.vol_duplicates:
            self.warnings.append("志愿者姓名有重复：" + "、".join(sorted(set(self.vol_duplicates))))
        content = "".join(self.render_block(block) for block in self.blocks)
        if re.search(r"(ProseMirror|contenteditable|data-pm-slice)", content):
            self.warnings.append("正文残留编辑器内部标记")
        if '&lt;a class="weapp_text_link' in content:
            self.warnings.append("存在被转义的名片链接")
        if re.search(r'src="http://', content):
            self.warnings.append("存在 http:// 图片链接，建议改为 https")
        article = (
            f'<section style="margin:0 auto;max-width:660px;font-family:{BODY_FONT};">'
            '<section style="padding:0 4px 28px;border-bottom:1px solid #E5E1DA;">'
            f'<section style="margin:0 auto;max-width:660px;font-family:{BODY_FONT};">'
            f"{content}"
            "</section></section></section>"
        )
        return article


def count_stats(article):
    return {
        "images": len(re.findall(r"class=\"rich_pages wxw-img\"", article)),
        "links": len(re.findall(r"data-miniprogram-applink=", article)),
        "chars": len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", article))),
    }


def load_model(path):
    path = Path(path)
    if path.suffix.lower() == ".json":
        model = json.loads(path.read_text(encoding="utf-8"))
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import extract_doc

        model = extract_doc.build_model(path)
    if not isinstance(model, dict):
        raise SystemExit("内容模型必须是 JSON object")
    model.setdefault("blocks", [])
    return model


def build_page(model):
    renderer = Renderer(model)
    article = renderer.render()
    stats = count_stats(article)
    title = model.get("title") or "鹅同学 Talk"
    issue = model.get("issue")
    title_text = f"{title} · 第 {issue} 期" if issue else title
    warning = ""
    if renderer.warnings:
        warning = "⚠ " + "；".join(dict.fromkeys(renderer.warnings))
    shell = (ROOT / "assets" / "preview-shell.html").read_text(encoding="utf-8")
    page = (
        shell.replace("{{TITLE}}", html.escape(title_text))
        .replace("{{WARNING}}", html.escape(warning))
        .replace("{{ARTICLE}}", article)
        .replace(
            "{{SRC_JSON}}",
            json.dumps(article, ensure_ascii=False).replace("</", "<\\/"),
        )
    )
    return page, list(dict.fromkeys(renderer.warnings)), stats


def main():
    parser = argparse.ArgumentParser(description="Render Etongxue WeChat preview")
    parser.add_argument("input", help="model JSON, docx, md or txt")
    parser.add_argument("--out", help="output preview HTML")
    parser.add_argument("--title", help="override preview title")
    parser.add_argument("--issue", help="override issue number")
    parser.add_argument("--author", help="override author")
    parser.add_argument("--editor", help="override editor name")
    parser.add_argument("--json-out", help="also write the model JSON")
    args = parser.parse_args()

    model = load_model(args.input)
    for key in ("title", "issue", "author", "editor"):
        value = getattr(args, key)
        if value:
            model[key] = value
    if args.editor:
        for block in Renderer(model).walk_blocks(model.get("blocks") or []):
            if block.get("type") == "intro":
                block["editor"] = args.editor
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    page, warnings, stats = build_page(model)
    issue = model.get("issue")
    out = args.out or f"preview_{issue or 'article'}.html"
    Path(out).write_text(page, encoding="utf-8")

    print(f"预览已生成：{Path(out).resolve()}")
    print(
        f"图片 {stats['images']} 张 / 名片链接 {stats['links']} 个 / 正文字符 {stats['chars']}"
    )
    if warnings:
        print("警告：")
        for item in warnings:
            print(f"- {item}")


if __name__ == "__main__":
    main()
