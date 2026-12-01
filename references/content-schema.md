# 内容模型

渲染器接受一个 JSON 文件。最小结构：

```json
{
  "title": "Jonathan",
  "issue": "43",
  "author": "ruby",
  "blocks": []
}
```

`blocks` 按正文顺序排列。渲染器只负责版式，不负责理解文档；先把文档整理成下面的 block，再渲染。

## Block 类型

### cover

正文第一块。没有头图就不要放 `cover`，并在交付时说明缺图。

```json
{
  "type": "cover",
  "src": "https://mmbiz.qpic.cn/.../640?wx_fmt=jpeg",
  "ratio": 0.6803
}
```

`ratio` 是图片高度 / 宽度，来自原图或 `data-ratio`；不知道时可省略，渲染器会用 `height:auto`。

### intro

嘉宾简介区块。`label` 是嘉宾简介首行的标题文字，`paragraphs` 是后面的简介段落。

```json
{
  "type": "intro",
  "label": "鹅同学 Talk 第 43 期：郑元涵 Jonathan",
  "editor": "Ruby",
  "link": {
    "name": "郑元涵 Jonathan",
    "applink": "#小程序://照面/WLcbraqrWKkBtTk",
    "path": "pages/user/profile/detail/index?targetUid=..."
  },
  "paragraphs": [
    "嘉宾简介：鹅同学 Talk 上少见的“非典型”嘉宾……",
    "过往经历：曾任腾讯 CSIG……",
    "目前状态：德乐集团（Döhler）CIO。",
    "本期看点：站在甲方（产业需求端）看 AI 落地……"
  ]
}
```

默认标签格式为 `鹅同学 Talk 第 {期数} 期：{嘉宾姓名}`。姓名中的中英文按中文在前、英文在后排列，例如 `Jonathan（郑元涵）` 会输出为 `郑元涵 Jonathan`。

`link` 可选；给了就会把 `label` 里的同名文本替换成小程序名片链接。`path` 可省略，只有 applink 也能用。嘉宾在 `assets/volunteers.json` 里时也可以省略，渲染器会自动匹配。

`editor` 是导语卡片下方、靠右对齐的编辑署名，渲染为 `编辑：Ruby`，其中姓名会按 `assets/volunteers.json` 匹配成小程序名片链接。不写时依次回退到模型顶层的 `editor`、`author`；稿子里完全没有编辑姓名时，交付前必须请用户补充，不要编造。

导语标题会把嘉宾姓名（取 `guest` / 模型 `guest` 的常见写法）链接到嘉宾名片；标题里的「鹅同学」保持纯文本。正文第一个「鹅同学」三个字链接到 `assets/volunteers.json` 中 `type` 为 `圈子` 的「鹅同学」名片。嘉宾或圈子没配名片时保留纯文本，并在交付时说明。

### chapter（可选）

只有文档明确分章时才放。没有章节就完全省略，不要生成空的 chapter。

```json
{ "type": "chapter", "number": "01", "title": "起点：从一碗味千拉面说起" }
```

### question

问答卡片。`total` 可以只在第一张写，渲染器会自动用总问题数；`number` 省略时按出现顺序补 `01`、`02`。

```json
{
  "type": "question",
  "number": "01",
  "total": 20,
  "title": "你不是IT出身，为什么能在科技业深耕近20年？"
}
```

### dialogue

带说话人的段落。第一个说话人默认是主持人（灰色），其他说话人默认是嘉宾（蓝色）；需要强制时可写 `role: "question"` 或 `role: "answer"`。

```json
{
  "type": "dialogue",
  "speaker": "jed",
  "role": "question",
  "text": "今天我们请到的嘉宾是 Jonathan……"
}
```

### paragraph

没有说话人的正文段落。支持行内标记，见下文。

```json
{ "type": "paragraph", "text": "过去 4 年，我在一家接近 190 年历史的香精香料外企做科技创新……" }
```

### figure

正文配图。`caption` 可选。

```json
{
  "type": "figure",
  "src": "https://mmbiz.qpic.cn/.../640?wx_fmt=jpeg",
  "ratio": 0.75,
  "caption": "（在 Apple 做交流）"
}
```

### separator / note / quote

```json
{ "type": "separator" }
{ "type": "note", "text": "【配图或视频剪辑 可直接嵌入】" }
{ "type": "quote", "text": "鹅同学 Talk 是鹅厂人内部聊天室……" }
```

### credits

志愿者名单。`names` 里的姓名会按 `assets/volunteers.json` 解析成小程序名片链接。

```json
{
  "type": "credits",
  "roles": [
    { "role": "统筹", "names": ["迪迦"] },
    { "role": "主持人", "names": ["神秘果jed"] },
    { "role": "海报设计", "names": ["Zoey"] },
    { "role": "直播课代表", "names": ["Stevin"] },
    { "role": "文字编辑", "names": ["Ruby"] },
    { "role": "音频剪辑", "names": ["阿川"] },
    { "role": "直播群组建运营", "names": ["饭粒"] },
    { "role": "社区合作", "names": ["阿川"] }
  ]
}
```

如果名单缺失，可以省略 `credits` 或传空 `roles`；渲染器会在预览顶部显示警告，但不会编造姓名。

### html

极少数需要手写版式时使用。内容会原样插入正文。

```json
{ "type": "html", "html": "<p>...</p>" }
```

## 行内标记

`text` 字段支持三种轻量标记：

- `**重点**` → `<strong>`，用于普通加粗
- `==重点==` → 蓝色加粗（现有文章的关键句样式）
- `{{v:迪迦}}` → 按姓名解析成志愿者小程序名片链接

不要用 Markdown 标题或列表语法；结构交给 block，行内只做强调和名片链接。

## 章节模式

有章节：

```text
cover → intro → chapter 01 → question 01 → ... → chapter 02 → question 04 → ...
```

无章节：

```text
cover → intro → question 01 → question 02 → ...
```

两种模式共用相同的 `question`、`dialogue`、`paragraph`、`figure` 样式。区别只是有没有 `chapter` block，以及第一道题的上边距。
