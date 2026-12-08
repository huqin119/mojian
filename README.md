# 墨间 · MOJIAN

> 在代码与文字之间，留一处空白。

一个纯静态的个人博客，内置 **科技风 / 古风 / 简约风** 三套视觉主题。没有框架、没有构建依赖、没有后端，打开即读。

**在线访问：<https://huqin119.github.io/mojian/>**

![墨间](assets/img/og.png)

## 特性

- **三套主题**：科技（深空 + 霓虹）、古风（宣纸 + 朱砂）、简约（黑白 + 一点橙），右上角随时切换，选择会记在浏览器里。
- **纯静态**：HTML + CSS + 原生 JavaScript，零运行时依赖，首屏没有外部字体与图标请求。
- **完整博客**：首页、文章列表（关键词搜索 + 标签筛选）、文章详情（阅读进度、自动目录、上一篇/下一篇）、关于页、404。
- **响应式**：桌面、平板、手机三档布局；移动端提供折叠菜单与紧凑主题切换。
- **细节**：星空 Canvas、滚动入场、阅读进度、目录高亮、复制链接、`T` 键切换主题、`Ctrl/⌘ + K` 聚焦搜索。
- **可分享**：每页都有独立的标题、描述、Open Graph 图与文章结构化数据。
- **可维护**：所有文章和站点信息集中在 `tools/content.py`，运行一个脚本生成全部页面。

## 目录结构

```text
.
├─ index.html                  # 首页
├─ articles.html               # 文章列表
├─ about.html                  # 关于
├─ 404.html
├─ posts/                      # 六篇文章（构建产物）
├─ assets/
│  ├─ css/main.css             # 三套主题与全部样式
│  ├─ js/app.js                # 主题、搜索、目录、进度等交互
│  └─ img/                     # favicon 与分享图
├─ tools/
│  ├─ content.py               # ★ 站点信息 + 文章内容
│  ├─ build.py                 # 静态页面生成器
│  ├─ make_og.py               # 生成分享图
│  └─ shoot.mjs                # 可选的截图工具（需要 Edge/Chrome）
├─ .nojekyll                   # 告诉 GitHub Pages 不要用 Jekyll
└─ README.md
```

## 本地预览

在项目根目录启动一个静态服务器：

```bash
python -m http.server 8000
```

然后访问 <http://localhost:8000>。

> 直接双击 `index.html` 也能看，但用本地服务器更接近线上环境。

## 修改内容

1. 打开 `tools/content.py`：
   - `SITE`：站点名、作者、简介、邮箱、GitHub 地址、部署 URL。
   - `POSTS`：文章标题、摘要、日期、标签、阅读时长、正文 HTML。
   - `ABOUT`：关于页的自我介绍、近况、技能与时间线。
2. 重新生成页面：

```bash
python tools/build.py
```

3. 如果改了作者或站点名，可以顺手重新生成分享图：

```bash
python tools/make_og.py
```

> 文章正文使用简单的 HTML（`<p>`、`<h2>`、`<blockquote>`、`<pre><code>`、`<ul>` 等），不需要 Markdown 解析器。`<h2>` 会自动出现在文章右侧目录里。

## 三套主题是怎么做的

`<html>` 上的 `data-theme` 决定当前主题，CSS 变量决定颜色、字体、圆角与阴影：

```css
html[data-theme="tech"] { --bg: #070b14; --accent: #3fe0ff; }
html[data-theme="ink"]  { --bg: #f1e9da; --accent: #a8322a; }
html[data-theme="min"]  { --bg: #f7f6f3; --accent: #e2522a; }
```

组件只引用变量，所以切换主题只是换一组值。选择会写入 `localStorage`，也可以通过 URL 指定，例如 `?theme=ink`。

## 部署到 GitHub Pages

1. 新建一个公开仓库，例如 `mojian`。
2. 把本目录全部文件推到 `main` 分支。
3. 打开仓库 **Settings → Pages**，Source 选择 **Deploy from a branch**，分支选 `main`、目录选 `/ (root)`，保存。
4. 等待一两分钟，访问 `https://<你的用户名>.github.io/mojian/`。

仓库里已经包含 `.nojekyll`，无需额外配置。若绑定自定义域名，在仓库根目录添加 `CNAME` 文件并填写域名即可。

## 需要替换的占位信息

- `tools/content.py` 里的作者名、简介、邮箱、GitHub 地址。
- `assets/img/og.png` 分享图（修改 `tools/make_og.py` 后重新生成）。
- 如果你的仓库名不是 `mojian`，部署地址相应变化；可在 `SITE["url"]` 中填写完整地址后重新构建，以生成 canonical、sitemap 与绝对分享图地址。

## License

MIT © 2026 墨间
