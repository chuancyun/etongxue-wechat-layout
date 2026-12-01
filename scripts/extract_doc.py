#!/usr/bin/env python3
"""Extract a draft article model from docx / Markdown / txt."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import re
import subprocess
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W, "a": A, "r": R}

ROLE_WORDS = (
    "统筹",
    "主持人",
    "海报设计",
    "直播课代表",
    "文字编辑",
    "音频剪辑",
    "直播群组建运营",
    "社区合作",
    "运营",
    "设计",
    "剪辑",
    "编辑",
)

NON_NAME_HINTS = ("主持", "嘉宾", "老师", "导演", "主编", "编辑", "作者", "翻译", "记者")


def format_guest_name(name):
    name = (name or "").strip()
    match = re.match(r"^([^（(]+)[（(]([^）)]+)[）)]$", name)
    if not match:
        return name
    first, second = match.group(1).strip(), match.group(2).strip()
    if not first or not second or any(hint in second for hint in NON_NAME_HINTS):
        return name
    first_cjk = bool(re.search(r"[\u4e00-\u9fff]", first))
    second_cjk = bool(re.search(r"[\u4e00-\u9fff]", second))
    if second_cjk and not first_cjk:
        return f"{second} {first}"
    if first_cjk and not second_cjk:
        return f"{first} {second}"
    return name

SPEAKER_STOPWORDS = {
    "第一",
    "第二",
    "第三",
    "首先",
    "其次",
    "最后",
    "另外",
    "注意",
    "所以",
    "但是",
    "因为",
    "如果",
    "其实",
    "例如",
    "比如",
    "总结",
    "重点",
}


def qn(tag):
    prefix, local = tag.split(":")
    return f"{{{NS[prefix]}}}{local}"


def clean_text(text):
    text = (text or "").replace("\u00a0", " ").strip()
    text = re.sub(r"[ \t]+", " ", text)
    text = text.replace("儿童学", "鹅同学")
    text = re.sub(r"儿童\s*talk", "鹅同学 Talk", text, flags=re.I)
    text = re.sub(r"鹅同学\s*talk", "鹅同学 Talk", text, flags=re.I)
    return text


def read_docx(path, assets_dir=None):
    path = Path(path)
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        rels = {}
        rel_path = "word/_rels/document.xml.rels"
        if rel_path in names:
            rel_root = ET.fromstring(archive.read(rel_path))
            for rel in rel_root:
                rels[rel.get("Id")] = rel.get("Target", "")

        root = ET.fromstring(archive.read("word/document.xml"))
        body = root.find("w:body", NS)
        paragraphs = []
        tables = []
        if body is None:
            return {"title": "", "paragraphs": [], "tables": []}

        for child in body:
            if child.tag == qn("w:p"):
                text = clean_text("".join(t.text or "" for t in child.iter(qn("w:t"))))
                style = ""
                p_pr = child.find("w:pPr", NS)
                if p_pr is not None:
                    p_style = p_pr.find("w:pStyle", NS)
                    if p_style is not None:
                        style = p_style.get(qn("w:val"), "")
                images = []
                for blip in child.iter(qn("a:blip")):
                    rid = blip.get(qn("r:embed"))
                    target = rels.get(rid, "")
                    if not target:
                        continue
                    name = Path(target).name
                    member = target if target.startswith("word/") else f"word/{target.lstrip('/')}"
                    if member not in names:
                        member = f"word/media/{name}"
                    if member not in names:
                        continue
                    raw = archive.read(member)
                    if assets_dir:
                        out_dir = Path(assets_dir)
                        out_dir.mkdir(parents=True, exist_ok=True)
                        out_path = out_dir / name
                        out_path.write_bytes(raw)
                        images.append(str(out_path))
                    else:
                        mime = mimetypes.guess_type(name)[0] or "image/png"
                        images.append(
                            f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"
                        )
                if text or images:
                    paragraphs.append({"text": text, "style": style, "images": images})
            elif child.tag == qn("w:tbl"):
                rows = []
                for tr in child.findall("w:tr", NS):
                    cells = []
                    for tc in tr.findall("w:tc", NS):
                        cells.append(clean_text("".join(t.text or "" for t in tc.iter(qn("w:t")))))
                    if any(cells):
                        rows.append(cells)
                if rows:
                    tables.append(rows)
    title = next(
        (p["text"] for p in paragraphs if p["style"].lower().startswith(("heading", "标题")) and p["text"]),
        next((p["text"] for p in paragraphs if p["text"]), ""),
    )
    return {"title": title, "paragraphs": paragraphs, "tables": tables}


def read_markdown(path):
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    paragraphs = []
    in_code = False
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not line.strip():
            continue
        image_match = re.search(r"!\[([^\]]*)\]\(([^)]+)\)", line)
        if image_match:
            alt, src = image_match.group(1), image_match.group(2)
            if not re.match(r"^(?:https?:|data:|file:)", src):
                src = str((path.parent / src).resolve())
            paragraphs.append({"text": clean_text(alt), "style": "", "images": [src]})
            continue
        if re.match(r"^#{1,6}\s+", line):
            level = len(line) - len(line.lstrip("#"))
            paragraphs.append(
                {
                    "text": clean_text(re.sub(r"^#{1,6}\s+", "", line)),
                    "style": f"Heading{level}",
                    "images": [],
                }
            )
            continue
        if line.startswith(">"):
            paragraphs.append(
                {"text": clean_text(line.lstrip("> ")), "style": "Quote", "images": []}
            )
            continue
        if re.match(r"^[-*+]\s+", line):
            paragraphs.append(
                {
                    "text": clean_text(re.sub(r"^[-*+]\s+", "", line)),
                    "style": "List",
                    "images": [],
                }
            )
            continue
        paragraphs.append({"text": clean_text(line), "style": "", "images": []})
    title = next(
        (p["text"] for p in paragraphs if p["style"] == "Heading1" and p["text"]),
        next((p["text"] for p in paragraphs if p["text"]), ""),
    )
    return {"title": title, "paragraphs": paragraphs, "tables": []}


def read_text(path):
    return parse_text_lines(Path(path).read_text(encoding="utf-8").splitlines())


def parse_text_lines(raw_lines):
    paragraphs = []
    buffer = []

    def flush():
        if buffer:
            paragraphs.append(
                {"text": clean_text(" ".join(buffer)), "style": "", "images": []}
            )
            buffer.clear()

    for raw in raw_lines:
        line = raw.rstrip()
        if not line.strip():
            flush()
        elif re.match(r"^\s*(?:[A-Za-z][\w .-]{0,15}|[\u4e00-\u9fff]{1,8})[：:]", line):
            flush()
            paragraphs.append({"text": clean_text(line), "style": "", "images": []})
        elif re.match(r"^\s*\d{1,2}\s*/\s*\d{1,2}\s*$", line):
            flush()
            paragraphs.append({"text": clean_text(line), "style": "", "images": []})
        else:
            buffer.append(line.strip())
    flush()
    title = next((p["text"] for p in paragraphs if p["text"]), "")
    return {"title": title, "paragraphs": paragraphs, "tables": []}


def read_document(path, assets_dir=None):
    suffix = Path(path).suffix.lower()
    if suffix == ".docx":
        return read_docx(path, assets_dir)
    if suffix in (".md", ".markdown"):
        return read_markdown(path)
    if suffix in (".doc", ".rtf"):
        text = subprocess.check_output(
            ["textutil", "-convert", "txt", "-stdout", str(path)],
            text=True,
            errors="ignore",
        )
        return parse_text_lines(text.splitlines())
    return read_text(path)


def speaker_candidates(paragraphs):
    counts = {}
    for item in paragraphs:
        text = item["text"]
        match = re.match(r"^([^：:\n]{1,12})[：:]\s*(.+)$", text)
        if not match:
            continue
        name = match.group(1).strip()
        if re.search(r"[。！？!?,，；;]", name):
            continue
        counts[name] = counts.get(name, 0) + 1
    return {name for name, count in counts.items() if count >= 2}


def is_question_number(text):
    return bool(re.match(r"^\d{1,2}\s*/\s*\d{1,2}$", text))


def is_chapter(text):
    if (
        not text
        or len(text) > 60
        or text.endswith(("？", "?", "。"))
        or "/" in text
        or re.match(r"^[0-9]{1,2}\s*(?:年|月|日|个|位|次|种|点|%)", text)
    ):
        return False
    return bool(
        re.match(r"^(?:第[一二三四五六七八九十百]+[章节部分]|[0-9]{1,2})[\s、.．:：-]+.{2,50}$", text)
    )


def is_question_title(text):
    return (
        bool(text)
        and len(text) <= 90
        and text.endswith(("？", "?"))
        and not re.search(r"[：:]", text)
    )


def parse_credits(lines, tables):
    roles = []
    for rows in tables:
        for row in rows:
            if len(row) < 2:
                continue
            role = row[0].strip(" ：:")
            if not role or role in ("角色", "分工"):
                continue
            names = re.split(r"[、,，/／]\s*", "、".join(row[1:]))
            names = [name.strip() for name in names if name.strip()]
            role_like = role in ROLE_WORDS or role.endswith(
                ("设计", "编辑", "剪辑", "运营", "统筹", "主持", "合作", "代表")
            )
            if names and role_like:
                roles.append({"role": role, "names": names})
    if roles:
        return roles
    for line in lines:
        match = re.match(r"^(.{2,12}?)[：:\s]\s*(.+)$", line)
        if not match:
            continue
        role, names_text = match.group(1).strip(), match.group(2).strip()
        if role in ("特别鸣谢", "本期 Talk 志愿者", "志愿者"):
            continue
        if role not in ROLE_WORDS and len(role) > 10:
            continue
        names = [
            name.strip()
            for name in re.split(r"[、,，/／]\s*", names_text)
            if name.strip()
        ]
        if names:
            roles.append({"role": role, "names": names})
    return roles


def editor_from_roles(roles):
    for item in roles or []:
        if "编辑" not in (item.get("role") or ""):
            continue
        for name in item.get("names") or []:
            if isinstance(name, dict):
                name = name.get("name") or ""
            name = str(name).strip()
            if name:
                return name
    return ""


def build_model(path, assets_dir=None):
    doc = read_document(path, assets_dir)
    paragraphs = doc["paragraphs"]
    tables = doc.get("tables") or []
    all_text = "\n".join(item["text"] for item in paragraphs if item["text"])

    issue_match = re.search(r"第\s*(\d{1,3})\s*期", all_text)
    issue = issue_match.group(1) if issue_match else ""
    guest = ""
    for line in all_text.splitlines():
        guest_match = re.search(r"本期采访嘉宾[：:]\s*(.+?)(?:｜|\||$)", line)
        if guest_match:
            guest = guest_match.group(1).strip()
            break

    speakers = speaker_candidates(paragraphs)
    if guest:
        speakers.add(guest)
        speakers.add(re.split(r"[（(]", guest)[0].strip())
    for common in ("jed", "主持人", "主持人（jed）"):
        if common in all_text:
            speakers.add(common)

    blocks = []
    used_images = set()

    first_image = next(
        (
            (index, image)
            for index, item in enumerate(paragraphs)
            for image in item.get("images") or []
        ),
        None,
    )
    if first_image:
        image_index, image = first_image
        blocks.append({"type": "cover", "src": image})
        used_images.add(image)
        paragraphs[image_index]["images"] = [
            item for item in paragraphs[image_index].get("images", []) if item != image
        ]

    intro_start = next(
        (
            index
            for index, item in enumerate(paragraphs)
            if any(keyword in item["text"] for keyword in ("本期采访嘉宾", "嘉宾简介"))
        ),
        None,
    )
    first_body = next(
        (
            index
            for index, item in enumerate(paragraphs)
            if is_chapter(item["text"])
            or is_question_number(item["text"])
            or is_question_title(item["text"])
        ),
        None,
    )

    start = intro_start if intro_start is not None else 0
    end = first_body if first_body is not None and first_body > start else len(paragraphs)
    intro_paragraphs = []
    label = ""
    for item in paragraphs[start:end]:
        text = item["text"]
        if not text:
            continue
        if not label and ("本期采访嘉宾" in text or "嘉宾简介" in text):
            label = text
        elif text:
            intro_paragraphs.append(text)
    if label or intro_paragraphs:
        if guest:
            guest_name = format_guest_name(guest)
            label = (
                f"鹅同学 Talk 第 {issue} 期：{guest_name}"
                if issue
                else f"本期采访嘉宾：{guest_name}"
            )
        if not label:
            label = "本期采访嘉宾"
        blocks.append(
            {
                "type": "intro",
                "label": label,
                "guest": guest_name if guest else "",
                "paragraphs": intro_paragraphs,
            }
        )

    chapter_index = 0
    body_tail = paragraphs[end:]
    question_total = sum(1 for item in body_tail if is_question_number(item["text"]))
    if not question_total:
        question_total = sum(1 for item in body_tail if is_question_title(item["text"]))
    pending_question = None
    credits_lines = []
    in_credits = False

    index = end
    while index < len(paragraphs):
        item = paragraphs[index]
        text = item["text"]
        images = item.get("images") or []

        if "特别鸣谢" in text:
            in_credits = True
            credits_lines = []
            index += 1
            while index < len(paragraphs):
                credits_lines.append(paragraphs[index]["text"])
                index += 1
            break

        if text and is_chapter(text) and pending_question is None:
            chapter_index += 1
            number = re.match(r"^(?:第[一二三四五六七八九十百]+[章节部分]|[0-9]{1,2})", text)
            number_text = number.group(0) if number else f"{chapter_index:02d}"
            number_text = re.sub(r"^第|章|节|部分$", "", number_text)
            title = re.sub(
                r"^(?:第[一二三四五六七八九十百]+[章节部分]|[0-9]{1,2})[\s、.．:：-]+",
                "",
                text,
            )
            blocks.append({"type": "chapter", "number": number_text, "title": title})
            index += 1
            continue

        if is_question_number(text):
            if pending_question:
                blocks.append(pending_question)
            number, total = [
                part.strip() for part in re.split(r"\s*/\s*", text, maxsplit=1)
            ]
            pending_question = {
                "type": "question",
                "number": number,
                "total": total or question_total,
                "title": "",
                "paragraphs": [],
            }
            index += 1
            continue

        if is_question_title(text):
            if pending_question and not pending_question["title"]:
                pending_question["title"] = text
            else:
                if pending_question:
                    blocks.append(pending_question)
                pending_question = {
                    "type": "question",
                    "number": "",
                    "total": question_total,
                    "title": text,
                    "paragraphs": [],
                }
            index += 1
            continue

        target = pending_question["paragraphs"] if pending_question else blocks
        if images:
            for image in images:
                if image in used_images:
                    continue
                used_images.add(image)
                target.append(
                    {
                        "type": "figure",
                        "src": image,
                        "caption": text if text and len(text) <= 40 else "",
                    }
                )
            index += 1
            continue

        if not text:
            index += 1
            continue

        speaker_match = re.match(r"^([^：:\n]{1,12})[：:]\s*(.+)$", text)
        speaker_name = speaker_match.group(1).strip() if speaker_match else ""
        is_speaker = bool(speaker_match) and (
            speaker_name in speakers
            or speaker_name in ("jed", "主持人")
            or (
                len(speaker_name) <= 10
                and not re.search(r"[，。！？；、\s]", speaker_name)
                and speaker_name not in SPEAKER_STOPWORDS
            )
        )
        if is_speaker:
            target.append(
                {
                    "type": "dialogue",
                    "speaker": speaker_name,
                    "text": speaker_match.group(2).strip(),
                }
            )
        elif text.startswith("[") and text.endswith("]") and pending_question is None:
            target.append({"type": "note", "text": text})
        else:
            target.append({"type": "paragraph", "text": text})
        index += 1

    if pending_question:
        blocks.append(pending_question)

    roles = []
    if in_credits:
        roles = parse_credits(credits_lines, tables)
        blocks.append({"type": "credits", "roles": roles})
    elif tables:
        roles = parse_credits([], tables)
        if roles:
            blocks.append({"type": "credits", "roles": roles})

    editor = editor_from_roles(roles)
    if editor:
        for block in blocks:
            if block.get("type") == "intro":
                block["editor"] = editor
                break

    model = {
        "title": doc.get("title") or guest or "鹅同学 Talk",
        "issue": issue,
        "editor": editor,
        "guest": guest,
        "blocks": blocks,
    }
    return model


def main():
    parser = argparse.ArgumentParser(description="Extract Etongxue article model")
    parser.add_argument("input", help="docx, md or txt")
    parser.add_argument("--out", help="output JSON")
    parser.add_argument("--assets-dir", help="extract docx images to this directory")
    args = parser.parse_args()
    model = build_model(args.input, args.assets_dir)
    payload = json.dumps(model, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(payload, encoding="utf-8")
        print(f"模型已生成：{Path(args.out).resolve()}")
        print(f"blocks {len(model['blocks'])} / 图片 {sum(1 for b in model['blocks'] if b['type'] in ('cover', 'figure'))}")
        issues = [b for b in model["blocks"] if b["type"] == "question" and not b.get("title")]
        if issues:
            print(f"警告：{len(issues)} 个问题缺少标题")
        if not any(b["type"] == "credits" for b in model["blocks"]):
            print("警告：没有找到志愿者名单，请提醒用户补充")
    else:
        print(payload)


if __name__ == "__main__":
    main()
