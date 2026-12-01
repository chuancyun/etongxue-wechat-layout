# 版式规范

渲染器已经实现以下结构；需要手写或改版时按这里的样式对齐。不要用外部 CSS 代替正文内联样式。

## 正文外壳

```html
<section style="margin:0 auto;max-width:660px;font-family:Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif;">
  <section style="padding:0 4px 28px;border-bottom:1px solid #E5E1DA;">
    <section style="margin:0 auto;max-width:660px;font-family:Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif;">
      <!-- blocks -->
    </section>
  </section>
</section>
```

`padding-top` 必须是 `0`。正文第一块是头图，头图 wrapper 的 `margin-top` 也是 `0`。

## 头图

```html
<section style="margin:0 8px 26px;padding:0 0 20px;">
  <section style="text-align:center;" nodeleaf="">
    <img src="..." class="rich_pages wxw-img" data-ratio="0.6803" data-w="807"
      style="width:554px;height:377px;" data-aistatus="1">
  </section>
</section>
```

- 宽度 `554px`，高度 = `554 × ratio`，四舍五入到整数。
- 不知道 ratio 时用 `style="width:554px;height:auto;"`。
- 头图下方不加分割线，只用留白和下文隔开。
- 不要加 `ProseMirror-separator`、`ProseMirror-trailingBreak` 或 `contenteditable`。

## 嘉宾简介

```html
<section style="margin:18px 8px 38px;padding:13px 16px 14px;background:#F2F4F8;border-left:3px solid #C8CBD1;border-radius:0 6px 6px 0;">
  <p style="margin:0 0 6px;color:#363A42;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:15px;line-height:1.7;">
    <strong><span leaf="">鹅同学 Talk 第 43 期：<a class="weapp_text_link js_weapp_entry" style="color:#576B95;text-decoration:none;" ...>郑元涵 Jonathan</a></span></strong>
  </p>
  <p style="margin:6px 0 0;color:#686965;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:13px;line-height:1.75;">
    <span leaf="">本期嘉宾 Jonathan（郑元涵）是<a class="weapp_text_link js_weapp_entry" style="color:#576B95;text-decoration:none;" ...>鹅同学</a> Talk 上少见的“非典型”嘉宾……</span>
  </p>
  <p style="margin:6px 0 0;color:#686965;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:13px;line-height:1.75;">
    <span leaf="">嘉宾简介：……</span>
  </p>
</section>
<p style="margin:8px 10px 38px;text-align:right;color:#9A9CA1;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:12px;line-height:1.6;letter-spacing:0.3px;">
  <span leaf="">编辑：<a class="weapp_text_link js_weapp_entry" style="color:#576B95;text-decoration:none;" ...>Ruby</a></span>
</p>
```

- 卡片样式沿用问题卡片：浅色底 `#F2F4F8`、左侧 3px 竖线、右侧 6px 圆角、内边距 `13px 16px 14px`。
- 色调保持嘉宾简介原有的灰色：竖线 `#C8CBD1`，首行 `#363A42` 加粗 15px，正文 `#686965` 13px；不要换成问题卡片的蓝色。
- 首行标题只把嘉宾姓名（如 `郑元涵 Jonathan`）链接到嘉宾名片；圈子链接放在正文第一个「鹅同学」三个字上，不在标题里链。两者都使用 `assets/volunteers.json` 的 `weapp_text_link` 结构，不是普通外链。
- 导语署名放在灰底卡片**外面**、卡片下方，右对齐、12px、`#9A9CA1`，写法为 `编辑：姓名`；姓名必须按名录匹配成 `weapp_text_link` 名片链接，颜色同为 `#576B95`。有署名时卡片改为 `margin:18px 8px 0`，署名用 `margin:8px 10px 38px` 收尾。姓名取 intro 的 `editor`，其次取模型的 `editor` / `author`；没有姓名时不要留空占位，提醒用户补充；匹配不到名片时保留纯文本并提示。

## 章节页（可选）

```html
<section style="margin:72px 8px 22px;padding:24px 12px 22px;text-align:center;border-top:1px solid #D5DAE3;border-bottom:1px solid #D5DAE3;">
  <p style="margin:0 0 12px;text-align:center;line-height:1;">
    <span style="display:inline-block;width:40px;height:40px;line-height:40px;border:1px solid #3156A3;border-radius:50%;color:#3156A3;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:15px;font-weight:700;letter-spacing:0.5px;text-align:center;">
      <span leaf="">01</span>
    </span>
  </p>
  <p style="margin:0;text-align:center;color:#30343C;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:17px;line-height:1.5;font-weight:700;letter-spacing:2px;">
    <span leaf="">起点：从一碗味千拉面说起</span>
  </p>
</section>
```

没有章节时整段省略，不要用空 section 占位。

## 问题卡片

章节后的第一题用 `margin-top:14px`，同章后续题目用 `margin-top:40px`。没有章节时，intro 后第一题也用 `14px`，后续 `40px`。

```html
<section style="margin:14px 8px 18px;padding:13px 16px 14px;background:#F2F4F8;border-left:3px solid #3156A3;border-radius:0 6px 6px 0;">
  <p style="margin:0 0 4px;color:#7A8AAD;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:12px;line-height:1.4;letter-spacing:1px;">
    <span leaf="">01 / 20</span>
  </p>
  <h2 style="margin:0;color:#20242B;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:18px;line-height:1.55;font-weight:700;">
    <span leaf="">你不是IT出身，为什么能在科技业深耕近20年？</span>
  </h2>
</section>
```

## 问答段落

主持人第一段：

```html
<p style="box-sizing:border-box;margin:12px 4px 16px;padding:5px 0;color:#333842;font-family:Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif;font-size:16px;line-height:27px;text-align:justify;letter-spacing:0.6px;">
  <strong style="color:#6E7178;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:15px;">
    <span leaf="">jed：</span>
  </strong>
  <span leaf="">今天……</span>
</p>
```

嘉宾第一段：

```html
<p style="box-sizing:border-box;margin:14px 4px 10px;padding:5px 0;color:#000;font-family:Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif;font-size:16px;line-height:27px;text-align:justify;letter-spacing:0.6px;">
  <strong style="margin-right:2px;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:15px;color:#3156A3;">
    <span leaf="">Jonathan：</span>
  </strong>
  <span leaf="">我跟绝大部分鹅厂同学不太一样……</span>
</p>
```

后续无说话人段落：

```html
<p style="box-sizing:border-box;margin:9px 4px;padding:4px 0;font-weight:400;color:#20242B;font-family:Optima-Regular,Optima,PingFangSC-light,'PingFang SC',Georgia,'Times New Roman',serif;font-size:16px;line-height:27px;text-align:justify;letter-spacing:0.6px;">
  <span leaf="">……</span>
</p>
```

关键句：

```html
<span leaf="" style="color:#3156A3;font-weight:700;">关键句</span>
```

## 配图

```html
<figure style="margin:28px auto 34px;width:100%;max-width:100%;">
  <section style="text-align:center;" nodeleaf="">
    <img src="..." class="rich_pages wxw-img" data-ratio="0.75" data-w="960"
      style="width:554px;height:416px;" data-aistatus="1">
  </section>
  <figcaption style="margin:9px 6px 0;color:#96989D;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:12px;line-height:1.65;text-align:center;letter-spacing:0.15px;">
    <span leaf="">（图注）</span>
  </figcaption>
</figure>
```

## 结尾与鸣谢

```html
<section style="margin:40px 8px 26px;border-top:1px solid #D8D9DC;">
  <span leaf=""><br></span>
</section>
<p style="margin:9px 6px 0;color:#96989D;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:12px;line-height:1.65;text-align:center;letter-spacing:0.15px;">
  <span leaf="">【配图或视频剪辑 可直接嵌入】</span>
</p>
<blockquote style="margin:28px 8px;padding:16px 18px;border:0;border-left:3px solid #C8CBD1;">
  <p style="margin:0;color:#686965;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:14px;line-height:1.85;">
    <span leaf="">鹅同学 Talk 是鹅厂人内部聊天室……</span>
  </p>
</blockquote>
<section style="margin:56px 8px 10px;padding-top:23px;border-top:1px solid #D8D9DC;">
  <h2 style="margin:0 0 6px;color:#30343C;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:20px;line-height:1.45;">
    <span leaf="">特别鸣谢</span>
  </h2>
  <p style="margin:0 0 22px;color:#999A9D;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:13px;line-height:1.7;">
    <span leaf="">本期 Talk 志愿者</span>
  </p>
  <!-- 每个角色一行 -->
</section>
```

志愿者一行：

```html
<p style="margin:0;padding:9px 0;border-bottom:1px solid #ECECEE;color:#44474D;font-family:'PingFang SC','Microsoft YaHei',Arial,sans-serif;font-size:14px;line-height:1.65;">
  <span style="display:inline-block;width:112px;color:#8A8C91;">
    <span leaf="">统筹</span>
  </span>
  <strong>
    <span leaf="">
      <a class="weapp_text_link js_weapp_entry" style="color:#576B95;text-decoration:none;"
        data-miniprogram-type="text"
        data-miniprogram-appid="wx07549f868f8b0342"
        data-miniprogram-path=""
        data-miniprogram-nickname="照面丨关系网络"
        data-miniprogram-servicetype="0"
        data-miniprogram-applink="#小程序://照面/4rTVzz8SsadSKRH">迪迦</a>
    </span>
  </strong>
</p>
```

## 预览壳

预览壳只负责展示和复制，不属于正文：

- 灰色页面背景、白色手机卡片、顶部复制栏
- `#article img{max-width:100%!important;height:auto!important;}` 防止固定像素图片溢出
- 小程序名片链接使用微信链接色 `#576B95`，不加下划线；正文锚点也写内联 `color:#576B95;text-decoration:none;`
- 复制时写入 `text/html` 和 `text/plain`，只复制 `#article` 的 innerHTML
