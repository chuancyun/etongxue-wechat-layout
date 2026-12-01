---
name: etongxue-wechat-layout
description: 把一期鹅同学 Talk 的文档排版成可直接粘贴进微信公众号的预览 HTML。用户提供访谈文档、转写稿、Word/Markdown、已整理正文或要求“公众号排版”时使用；产出带“复制全文”按钮的预览，支持可选章节、错别字检查和志愿者名片超链接名单。
---

# 鹅同学公众号排版

把文档整理成鹅同学 Talk 公众号的固定版式，并输出一个单文件预览页。预览顶部有“复制全文”，复制出的 HTML 可直接粘贴进公众号编辑器。

## 输入

用户通常直接给一个文档（`.docx`、`.md`、`.txt`）或一段整理好的正文。尽量从文档和上下文中补齐：

- 期数、文章标题、作者/编辑
- 嘉宾姓名、海报/头图、嘉宾名片链接
- 开场简介（嘉宾简介、过往经历、目前状态、本期看点）
- 正文、章节（可选）、问答、配图与图注
- 本期志愿者角色与姓名

缺信息时只在必要处提问；能从文档或志愿者名单中查到的不问。不要编造头衔、数字、引语、图片或人名。

## 工作流

```bash
SKILL_DIR="${SKILL_DIR:-$HOME/.agents/skills/etongxue-wechat-layout}"
```

1. **读取全文。** 先完整读文档，不要只看开头。把“儿童学”“儿童 talk”等语音转写误写统一改成“鹅同学”“鹅同学 Talk”。

2. **先跑一条命令。** 直接传文档，脚本会提取结构、自动修正高置信错别字、渲染预览，并输出可编辑的模型：

   ```bash
   python3 "$SKILL_DIR/scripts/layout.py" <文档> \
     --out preview_<期数>.html \
     --model-out /tmp/etongxue-model.json
   ```

   如果文档结构清楚（有 `NN / NN` 问答编号、`speaker：` 对话行、`特别鸣谢`），自动结果通常可用。打开 `/tmp/etongxue-model.json` 人工核对标题、章节、问答归属、图片顺序和志愿者角色；结构不对就直接改 JSON，再重新渲染：

   ```bash
   python3 "$SKILL_DIR/scripts/render_preview.py" /tmp/etongxue-model.json \
     --out preview_<期数>.html
   ```

3. **决定章节模式。** 章节是备选项：

   - 文档有明确的 `01 起点：...`、`第一章 ...` 等章节页时，保留 `chapter` block。
   - 文档没有章节、编辑也不想加时，**不要补章节**。删掉所有 `chapter` block，正文直接从 `question` 开始，问题序号继续按 `01 / 20` 显示。
   - 同一篇里不要出现“有的章节有、有的没有”的半套结构。拿不准时默认不加章节，并在交付时说明。

4. **处理志愿者名单。** 名单是硬性检查项：

   - 文档里没有“特别鸣谢 / 本期志愿者”名单时，先生成预览，同时在回复里明确提醒用户补充，不要编造。
   - 名单里的姓名用 `assets/volunteers.json` 解析成公众号小程序名片链接。脚本会自动把 `credits` 里的姓名渲染成 `<a class="weapp_text_link ...">`。
   - 遇到名单中查不到的人名，保留原名并列出“未匹配到名片链接”，请用户确认；不要随便套用同名的人。
   - 当前名单来源是腾讯文档《鹅同学志愿者与嘉宾名片链接》，已固化在 `assets/volunteers.json`；更新名单时同时更新该文件。
   - 需要从腾讯文档刷新总表时运行：

     ```bash
     python3 "$SKILL_DIR/scripts/sync_volunteers.py"
     ```

     脚本会保留已有 `aliases` 和手动补充项，并同步生成 `references/volunteers.md`。

   名单里的「文字编辑 / 编辑」角色会自动写入导语卡片的 `editor` 字段，显示在卡片下方右侧为 `编辑：姓名`，姓名会匹配成名录里的名片链接；模型顶层也可以用 `editor` 或 `author` 兜底。稿子里没有编辑姓名时不要猜，交付前请用户补充。

   名片总表里的 `type: 圈子` 条目单独列出（当前为「鹅同学」），不混在志愿者名单里；渲染器会用它给导读正文第一个「鹅同学」做名片链接。

5. **查错别字。** 先跑规则检查，再做一次通读：

   ```bash
   python3 "$SKILL_DIR/scripts/check_typos.py" /tmp/etongxue-model.json
   ```

   `layout.py` 已经自动应用高置信修正；这一步用来确认修正清单和发现规则抓不到的语义错误。

   - “儿童学 → 鹅同学”、`在次 → 再次`、`以经 → 已经`、`因该 → 应该`、`即然 → 既然`、`做为 → 作为`、`帐号 → 账号` 这类高置信错误，改动小就直接改并写进交付说明。
   - 语义、人名、术语、数字、引语层面的不确定项不要静默改；列出来请用户确认。
   - 改完模型后重新渲染。

6. **检查并交付。**

   ```bash
   python3 "$SKILL_DIR/scripts/render_preview.py" /tmp/etongxue-model.json --out preview_<期数>.html
   ```

   渲染脚本会做基本校验：首块是否为头图、图片地址是否为空、是否有志愿者名单、是否有未解析的志愿者、是否残留 `ProseMirror` / `contenteditable` / `http://` 等不适合粘贴的标记。警告会同时打印到终端并显示在预览顶部。

   交付前用浏览器打开一次：确认顶部“复制全文”可用、正文第一眼是头图、所有图片都没有横向溢出。

   最后给出预览文件的绝对路径，并简述：

   - 用了章节模式还是无章节模式
   - 自动修正了哪些错别字
   - 志愿者名单是否完整、哪些名字没匹配到名片链接
   - 哪些信息需要用户补充

   除非用户明确要求，不要直接操作公众号后台、保存草稿或发布。

## 排版硬约束

- 正文外层最大宽度 `660px`，字体栈沿用现有模板：`Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif`。
- **正文第一个可见内容必须是头图。** 不要在头图前放标题、期数、空段落或大间距；头图 wrapper 的上边距必须是 `0`。
- 头图宽度默认 `554px`，按 `data-ratio` 计算高度；正文配图同样默认 `554px`，居中，图注 12px 灰色。
- 不在正文里重复公众号标题字段；标题、作者由公众号编辑器自身承载。
- 导语署名固定放在灰底卡片外面、卡片下方右侧，显示 `编辑：姓名`（右对齐、12px、`#9A9CA1`）；姓名要匹配成小程序名片链接（`#576B95`），取 intro 的 `editor`，再回退到模型 `editor` / `author`，未知时提醒用户补充，不要编造。
- 导语标题只链接嘉宾姓名；正文第一个「鹅同学」三个字链接圈子「鹅同学」名片，标题里的「鹅同学」不链。使用 `assets/volunteers.json` 的 `weapp_text_link` 结构，不用普通外链。
- 正文使用内联样式，不依赖外部 CSS；预览页的 CSS 只用于展示和兜底图片宽度。
- 所有 `<img>` 必须有非空 `src`。预览页 CSS 必须包含 `#article img{max-width:100%!important;height:auto!important;}`，防止固定像素宽度在窄屏溢出。
- 复制按钮只复制 `#article` 内的文章 HTML，不复制预览栏、手机外框或 CSS。
- 志愿者姓名必须是带 `data-miniprogram-appid`、`data-miniprogram-applink`、`data-miniprogram-nickname` 的 `<a class="weapp_text_link js_weapp_entry">`；不要把名片链接做成普通外链。
- 所有小程序名片链接统一用 `#576B95`、无下划线（预览 CSS 和锚点内联样式都要写）。
- docx 内嵌图片会转成 data URI 供预览使用；如果粘贴进公众号后图片没有带过去，在编辑器里重新上传原图即可。要完全避免这一步，输入文档里的图片应使用已上传的 `mmbiz.qpic.cn` 地址。

## 文件

- `assets/preview-shell.html`：预览外壳，含复制按钮和图片宽度兜底。
- `assets/volunteers.json`：志愿者、嘉宾与圈子名片链接总表（来源见文件内 `source`）。
- `references/content-schema.md`：内容模型字段与 block 写法。
- `references/format-spec.md`：每种版式 block 的 HTML 结构与样式。
- `references/volunteers.md`：志愿者名单的可读版本，方便人工核对。
- `scripts/layout.py`：一条命令完成“文档 → 错别字修正 → 预览”。
- `scripts/extract_doc.py`：从 docx / Markdown / txt 提取内容模型。
- `scripts/render_preview.py`：渲染单文件预览并做基本校验。
- `scripts/check_typos.py`：规则型错别字/术语检查，支持 `--fix` 输出修正文本。
- `scripts/sync_volunteers.py`：从腾讯文档刷新志愿者总表与可读名单。

需要改版式时先读 `references/format-spec.md`，不要直接改预览壳里的展示 CSS 来冒充正文样式。

## 版本与发布

- 源码与发布仓库：<https://github.com/chuancyun/etongxue-wechat-layout>。
- 本机 `~/.agents/skills/etongxue-wechat-layout` 同时是该仓库的工作副本；不要再维护第二份平行副本。
- 修改 skill 后先验证脚本，再提交并 push 到该仓库。按本机全局仓库规则从最新 `origin/main` 切 `codex/<topic>` 分支提交，推送后合入 `main`。
- 提交信息使用中文 Conventional Commits，例如 `feat(skill): 支持无章节排版`；生成预览、`__pycache__` 和系统文件不要提交。
