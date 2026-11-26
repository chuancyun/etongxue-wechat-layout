# 鹅同学公众号排版

把一期鹅同学 Talk 的文档排版成可直接粘贴进微信公众号的预览 HTML，并完成错别字检查与志愿者名片链接匹配。

## 安装

```bash
git clone https://github.com/chuancyun/etongxue-wechat-layout.git \
  ~/.agents/skills/etongxue-wechat-layout
```

Codex 与 DSH 都会读取 `~/.agents/skills`，安装后即可通过 `$etongxue-wechat-layout` 调用。

## 使用

直接提供 `.docx`、`.md`、`.txt` 或整理好的正文：

```text
使用 $etongxue-wechat-layout 把这份文档排版成公众号预览。
```

完整用法、章节可选规则、错别字检查和志愿者名单流程见 [SKILL.md](SKILL.md)。
