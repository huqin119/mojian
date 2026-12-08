# -*- coding: utf-8 -*-
"""静态页面生成器：python tools/build.py"""

import html
import json
import re
from pathlib import Path

from content import ABOUT, POSTS, SITE

ROOT = Path(__file__).resolve().parent.parent

THEME_BOOT = """<script>
(function () {
  try {
    var q = new URLSearchParams(location.search).get('theme');
    var t = q || localStorage.getItem('mojian-theme');
    if (['tech', 'ink', 'min'].indexOf(t) < 0) t = 'tech';
    document.documentElement.setAttribute('data-theme', t);
  } catch (e) { /* noop */ }
})();
</script>"""


def esc(text):
    return html.escape(str(text), quote=True)


def nav_item(base, href, cn, en, key, active):
    cls = ' class="active" aria-current="page"' if key == active else ""
    return (
        f'<a href="{base}{href}"{cls}>'
        f'<span>{cn}</span><em>{en}</em></a>'
    )


def theme_switch():
    return """<div class="theme-switch" role="group" aria-label="选择视觉主题">
        <button type="button" class="theme-btn" data-set-theme="tech" title="科技风" aria-pressed="false"><i class="theme-dot dot-tech"></i><span>科技</span></button>
        <button type="button" class="theme-btn" data-set-theme="ink" title="古风" aria-pressed="false"><i class="theme-dot dot-ink"></i><span>古风</span></button>
        <button type="button" class="theme-btn" data-set-theme="min" title="简约风" aria-pressed="false"><i class="theme-dot dot-min"></i><span>简约</span></button>
      </div>"""


def header(base, active):
    nav = "".join(
        [
            nav_item(base, "index.html", "首页", "Index", "home", active),
            nav_item(base, "articles.html", "文章", "Writing", "articles", active),
            nav_item(base, "about.html", "关于", "About", "about", active),
        ]
    )
    return f"""<header class="site-header" data-header>
  <div class="header-inner">
    <a class="brand" href="{base}index.html" aria-label="{SITE['name']} 首页">
      <span class="brand-mark">墨</span>
      <span class="brand-text"><strong>{SITE['name']}</strong><em>{SITE['en']}</em></span>
    </a>
    <nav class="main-nav" id="mainNav" aria-label="主导航">{nav}</nav>
    <div class="header-actions">
      {theme_switch()}
      <button type="button" class="nav-toggle" id="navToggle" aria-label="打开菜单" aria-expanded="false" aria-controls="mainNav"><span></span><span></span></button>
    </div>
  </div>
</header>"""


def footer(base):
    return f"""<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-brand">
      <a class="brand" href="{base}index.html" aria-label="{SITE['name']} 首页">
        <span class="brand-mark">墨</span>
        <span class="brand-text"><strong>{SITE['name']}</strong><em>{SITE['en']}</em></span>
      </a>
      <p>{SITE['tagline']}</p>
      <p class="footer-loc">{SITE['location']} · {SITE['role']}</p>
    </div>
    <div class="footer-col">
      <h4>浏览</h4>
      <a href="{base}index.html">首页</a>
      <a href="{base}articles.html">全部文章</a>
      <a href="{base}about.html">关于我</a>
    </div>
    <div class="footer-col">
      <h4>联系</h4>
      <a href="mailto:{SITE['email']}">写一封邮件</a>
      <a href="{SITE['github']}" target="_blank" rel="noopener">GitHub</a>
      <a href="mailto:{SITE['email']}?subject=%E8%AE%A2%E9%98%85%E5%A2%A8%E9%97%B4">订阅更新</a>
    </div>
    <div class="footer-col footer-note">
      <h4>关于本站</h4>
      <p>原生 HTML / CSS / JS 手写，托管于 GitHub Pages。没有广告，没有算法推荐。</p>
      <p class="footer-theme-tip">按 <kbd>T</kbd> 切换主题</p>
    </div>
  </div>
  <div class="footer-bottom">
    <span>© {SITE['start_year']} {SITE['name']} · {SITE['author']}</span>
    <span class="footer-made">用文字与 CSS 手工搭建 <i>◆</i></span>
  </div>
</footer>"""


def shell(title, description, body, base="", active="", body_class="", head_extra="", og_type="website", canonical_path=""):
    canonical = ""
    og_image = ""
    og_url = ""
    if SITE["url"]:
        root = SITE["url"].rstrip("/") + "/"
        page_url = root + canonical_path.lstrip("/") if canonical_path else root
        if canonical_path is not None:
            canonical = f'<link rel="canonical" href="{page_url}">'
            og_url = f'<meta property="og:url" content="{page_url}">'
        og_image = f'<meta property="og:image" content="{root}assets/img/og.png">'
    return f"""<!doctype html>
<html lang="zh-CN" data-theme="tech">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{SITE['author']}">
<meta name="theme-color" content="#070b14">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="{og_type}">
{og_image}
{og_url}
{canonical}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{base}assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{base}assets/css/main.css">
{THEME_BOOT}
{head_extra}
</head>
<body class="{body_class}">
<a class="skip-link" href="#main">跳到主要内容</a>
<div class="bg" aria-hidden="true">
  <canvas id="stars"></canvas>
  <div class="bg-grid"></div>
  <div class="bg-ink"></div>
  <div class="bg-noise"></div>
</div>
<div class="cursor-glow" id="cursorGlow" aria-hidden="true"></div>
{header(base, active)}
<main id="main">
{body}
</main>
{footer(base)}
<button type="button" class="to-top" id="toTop" aria-label="回到顶部">↑</button>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<noscript><div class="noscript">本站需要启用 JavaScript 才能切换主题与搜索文章，但所有正文都可以直接阅读。</div></noscript>
<script src="{base}assets/js/app.js" defer></script>
</body>
</html>
"""


def post_no(post):
    return POSTS.index(post) + 1


def tags_html(post):
    return "".join(f"<span>{esc(t)}</span>" for t in post["tags"])


def post_card(post, base, reveal_delay=0):
    no = post_no(post)
    return f"""<a class="post-card reveal" style="--d:{reveal_delay}s" href="{base}posts/{post['slug']}.html" data-tags="{esc('|'.join(post['tags']))}" data-title="{esc(post['title'])}" data-excerpt="{esc(post['excerpt'])}">
  <div class="card-cover cover-{no}">
    <span class="cover-no">NO. {no:02d}</span>
    <span class="cover-glyph">{post['glyph']}</span>
    <span class="cover-line"></span>
  </div>
  <div class="card-body">
    <div class="post-tags">{tags_html(post)}</div>
    <h3>{post['title']}</h3>
    <p>{post['excerpt']}</p>
    <div class="post-meta"><time datetime="{post['date']}">{post['display']}</time><i></i><span>{post['minutes']} 分钟阅读</span></div>
    <span class="card-arrow">阅读全文 <b>→</b></span>
  </div>
</a>"""


def hero():
    return f"""<section class="hero">
  <div class="hero-copy">
    <p class="eyebrow hero-eyebrow"><span class="pulse"></span> PERSONAL BLOG <i>/</i> EST. {SITE['start_year']}</p>
    <h1 class="hero-title">
      <span class="line"><span class="line-inner">在代码</span></span>
      <span class="line"><span class="line-inner">与<em>文字</em>之间</span></span>
    </h1>
    <p class="hero-desc">我是{SITE['author']}，一名前端工程师，也是一个迟钝的写作者。在这里记录技术、阅读，以及生活里那些值得停一下的瞬间。</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="articles.html"><span>开始阅读</span><b>→</b></a>
      <a class="btn btn-ghost" href="about.html">关于我</a>
    </div>
    <dl class="hero-stats">
      <div><dt>文章</dt><dd>{len(POSTS):02d}</dd></div>
      <div><dt>主题</dt><dd>03</dd></div>
      <div><dt>更新</dt><dd>2026.12</dd></div>
    </dl>
  </div>
  <div class="hero-art">
    <div class="art art-tech" aria-hidden="true">
      <div class="terminal">
        <div class="terminal-bar"><span class="terminal-dots"><i></i><i></i><i></i></span><span class="terminal-title">mojian@localhost — zsh</span></div>
        <div class="terminal-body">
          <p><span class="t-prompt">➜ ~</span> whoami</p>
          <p class="t-out">林墨 · front-end engineer</p>
          <p><span class="t-prompt">➜ ~</span> cat now.txt</p>
          <p class="t-out">写代码，读书，散步，发呆。</p>
          <p><span class="t-prompt">➜ ~</span> <span class="t-cmd">keep-writing --daily</span><span class="caret"></span></p>
          <p class="t-ok">✓ 已坚持 1024 天</p>
        </div>
        <div class="terminal-foot"><span><i></i> ONLINE</span><span>UTC+8</span></div>
      </div>
      <span class="float-chip chip-1">TypeScript</span>
      <span class="float-chip chip-2">CSS</span>
      <span class="float-chip chip-3">Writing</span>
    </div>

    <div class="art art-ink" aria-hidden="true">
      <div class="ink-scene">
        <svg class="ink-mountains" viewBox="0 0 400 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
          <path class="m1" d="M0 236 L54 168 L92 198 L146 112 L198 186 L244 142 L300 208 L352 164 L400 232 L400 300 L0 300 Z"></path>
          <path class="m2" d="M0 262 L66 204 L118 240 L176 168 L236 226 L292 188 L344 236 L400 208 L400 300 L0 300 Z"></path>
          <path class="m3" d="M0 282 L86 238 L152 264 L218 222 L284 258 L344 232 L400 254 L400 300 L0 300 Z"></path>
        </svg>
        <div class="ink-poem">
          <p>山中何事</p>
          <p>松花酿酒</p>
          <p>春水煎茶</p>
        </div>
        <span class="ink-seal">墨</span>
        <span class="ink-source">元 · 张可久《人月圆》</span>
      </div>
    </div>

    <div class="art art-min" aria-hidden="true">
      <div class="min-composition">
        <div class="min-top"><span>PORTFOLIO / 2026</span><span class="min-cross">+</span></div>
        <div class="min-title">Less<br>but<br>better<span class="min-period">.</span></div>
        <div class="min-bottom">
          <span class="min-rule"></span>
          <p>设计是减去多余，<br>写作也是。</p>
          <span class="min-dot"></span>
        </div>
      </div>
    </div>
  </div>
  <a class="scroll-cue" href="#featured"><span>SCROLL</span><i>↓</i></a>
</section>"""


def marquee():
    items = [
        ("代码", "CODE"),
        ("文字", "WORDS"),
        ("留白", "SPACE"),
        ("阅读", "READING"),
        ("生活", "LIFE"),
        ("设计", "DESIGN"),
        ("写作", "WRITING"),
    ]
    unit = "".join(
        f'<span>{cn}<i>/</i>{en}</span>' for cn, en in items
    )
    return f"""<div class="marquee" aria-hidden="true">
  <div class="marquee-track">{unit}{unit}</div>
</div>"""


def featured():
    post = POSTS[0]
    return f"""<section class="section featured-section" id="featured">
  <div class="section-head">
    <h2><span class="idx">01</span> 精选</h2>
    <a class="section-link" href="articles.html">全部文章 <span>→</span></a>
  </div>
  <a class="featured-card reveal" href="posts/{post['slug']}.html">
    <div class="featured-cover">
      <span class="cover-no">FEATURED · NO. 01</span>
      <span class="cover-glyph">{post['glyph']}</span>
      <span class="cover-caption">ESSAY / 2026</span>
      <span class="cover-ring"></span>
    </div>
    <div class="featured-body">
      <div class="post-tags">{tags_html(post)}</div>
      <h3>{post['title']}</h3>
      <p>{post['excerpt']}</p>
      <div class="post-meta"><time datetime="{post['date']}">{post['display']}</time><i></i><span>{post['minutes']} 分钟阅读</span></div>
      <span class="read-more">阅读全文 <b>→</b></span>
    </div>
  </a>
</section>"""


def latest():
    cards = "".join(
        post_card(p, "", reveal_delay=i * 0.06) for i, p in enumerate(POSTS[1:])
    )
    more = f"""<a class="post-card post-card--more reveal" style="--d:0.4s" href="articles.html">
  <span class="more-label">ALL WRITING</span>
  <span class="more-title">全部<br>文章</span>
  <span class="more-arrow">→</span>
  <span class="more-count">{len(POSTS):02d} 篇 · 持续更新</span>
</a>"""
    return f"""<section class="section latest-section">
  <div class="section-head">
    <h2><span class="idx">02</span> 最近</h2>
    <span class="section-note">Writing · Notes · Life</span>
  </div>
  <div class="post-grid">{cards}{more}</div>
</section>"""


def about_strip():
    return f"""<section class="about-strip">
  <div class="about-strip-inner">
    <div class="strip-portrait reveal"><span>墨</span><em>{SITE['author_en']}</em></div>
    <div class="strip-copy reveal" style="--d:.08s">
      <p class="eyebrow">ABOUT ME</p>
      <h2>写代码的人，<br>也在练习好好说话。</h2>
      <p>白天把界面做得清楚，晚上把想法写得诚实。我相信好的技术和好的文字一样，都是把复杂的事说简单。</p>
      <a class="link-arrow" href="about.html">关于{SITE['author']} <span>→</span></a>
    </div>
    <dl class="strip-facts reveal" style="--d:.16s">
      <div><dt>坐标</dt><dd>{SITE['location']}</dd></div>
      <div><dt>在做</dt><dd>前端 / 写作</dd></div>
      <div><dt>状态</dt><dd>持续更新</dd></div>
    </dl>
  </div>
</section>"""


def home_page():
    body = hero() + marquee() + featured() + latest() + about_strip()
    return shell(
        title=f"{SITE['name']} · 在代码与文字之间",
        description=SITE["description"],
        body=body,
        active="home",
        body_class="page-home",
    )


def articles_page():
    tags = ["全部"]
    for p in POSTS:
        for t in p["tags"]:
            if t not in tags:
                tags.append(t)
    tag_buttons = "".join(
        f'<button type="button" class="tag-btn{" active" if t == "全部" else ""}" data-tag="{esc(t)}">{t}</button>'
        for t in tags
    )
    cards = "".join(
        post_card(p, "", reveal_delay=i * 0.05) for i, p in enumerate(POSTS)
    )
    body = f"""<section class="page-head">
  <p class="eyebrow">WRITING <i>/</i> {len(POSTS):02d} ARTICLES</p>
  <h1 class="page-title">文章<span class="ghost">/</span></h1>
  <p class="page-lede">关于技术、阅读与生活的记录。按主题筛选，或直接搜索关键词。</p>
</section>
<section class="articles-section">
  <div class="articles-toolbar">
    <label class="search-box" for="searchInput">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.6-3.6"></path></svg>
      <input id="searchInput" type="search" placeholder="搜索标题、摘要或标签…" autocomplete="off">
      <kbd>Ctrl K</kbd>
    </label>
    <div class="tag-filter" id="tagFilter" role="group" aria-label="按标签筛选">{tag_buttons}</div>
  </div>
  <div class="articles-count"><span id="resultCount">{len(POSTS):02d}</span> 篇文章</div>
  <div class="post-grid" id="postGrid">{cards}</div>
  <p class="empty-state" id="emptyState" hidden>没有找到匹配的文章。<br><button type="button" class="text-btn" id="resetFilter">清除筛选</button></p>
</section>"""
    return shell(
        title=f"文章 · {SITE['name']}",
        description="墨间的全部文章：前端技术、设计、阅读与生活随笔。",
        body=body,
        active="articles",
        body_class="page-articles",
        canonical_path="articles.html",
    )


def anchor_headings(content):
    headings = []

    def repl(match):
        inner = match.group(1)
        text = re.sub(r"<[^>]+>", "", inner)
        hid = f"sec-{len(headings) + 1}"
        headings.append((hid, text))
        return f'<h2 id="{hid}">{inner}</h2>'

    return re.sub(r"<h2>(.*?)</h2>", repl, content, flags=re.S), headings


def post_page(post, index):
    content, headings = anchor_headings(post["content"])
    toc = "".join(
        f'<li><a href="#{hid}"><span>{i:02d}</span>{esc(text)}</a></li>'
        for i, (hid, text) in enumerate(headings, 1)
    )
    no = index + 1
    newer = POSTS[index - 1] if index > 0 else None
    older = POSTS[index + 1] if index < len(POSTS) - 1 else None
    pager = ""
    if newer:
        pager += f'<a class="pager-item pager-prev" href="{newer["slug"]}.html"><span>← 上一篇</span><strong>{newer["title"]}</strong></a>'
    if older:
        pager += f'<a class="pager-item pager-next" href="{older["slug"]}.html"><span>下一篇 →</span><strong>{older["title"]}</strong></a>'
    related = [p for p in POSTS if p["slug"] != post["slug"]][:3]
    related_cards = "".join(post_card(p, "../") for p in related)
    jsonld_data = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["excerpt"],
        "datePublished": post["date"],
        "author": {"@type": "Person", "name": SITE["author"]},
        "keywords": ", ".join(post["tags"]),
        "inLanguage": "zh-CN",
    }
    if SITE["url"]:
        post_url = SITE["url"].rstrip("/") + f"/posts/{post['slug']}.html"
        jsonld_data["url"] = post_url
        jsonld_data["mainEntityOfPage"] = {"@type": "WebPage", "@id": post_url}
    jsonld = json.dumps(jsonld_data, ensure_ascii=False)
    body = f"""<div class="reading-progress" aria-hidden="true"><span id="readingBar"></span></div>
<article class="post-page">
  <header class="post-header" id="top">
    <a class="back-link" href="../articles.html"><span>←</span> 返回文章</a>
    <div class="post-tags">{tags_html(post)}</div>
    <h1>{post['title']}</h1>
    <p class="post-sub">{post['sub']}</p>
    <div class="post-meta post-meta--lg">
      <time datetime="{post['date']}">{post['display']}</time><i></i><span>{post['minutes']} 分钟阅读</span><i></i><span>{SITE['author']}</span>
    </div>
  </header>
  <div class="post-layout">
    <div class="post-main">
      <div class="post-banner cover-{no}">
        <span class="cover-no">NO. {no:02d} / 2026</span>
        <span class="cover-glyph">{post['glyph']}</span>
        <span class="cover-line"></span>
      </div>
      <div class="prose">{content}</div>
      <div class="post-end"><span>完</span><i></i><em>写于 {post['display']}</em></div>
      <div class="post-share">
        <span>这篇文章对你有用吗？</span>
        <button type="button" class="share-btn" data-copy-link>复制链接</button>
        <a class="share-btn" href="mailto:{SITE['email']}?subject=%E5%85%B3%E4%BA%8E%E3%80%8A{post['title']}%E3%80%8B">写信聊聊</a>
      </div>
      <nav class="post-pager" aria-label="文章翻页">{pager}</nav>
    </div>
    <aside class="toc" aria-label="文章目录">
      <p class="toc-title">目录 <span>CONTENTS</span></p>
      <ol>{toc}</ol>
      <a class="toc-top" href="#top">回到顶部 ↑</a>
    </aside>
  </div>
</article>
<section class="section related-section">
  <div class="section-head"><h2><span class="idx">NEXT</span> 继续阅读</h2><a class="section-link" href="../articles.html">全部文章 <span>→</span></a></div>
  <div class="post-grid">{related_cards}</div>
</section>"""
    head_extra = f'<script type="application/ld+json">{jsonld}</script>'
    return shell(
        title=f"{post['title']} · {SITE['name']}",
        description=post["excerpt"],
        body=body,
        base="../",
        active="articles",
        body_class="page-post",
        head_extra=head_extra,
        og_type="article",
        canonical_path=f"posts/{post['slug']}.html",
    )


def about_page():
    intro = "".join(f"<p>{p}</p>" for p in ABOUT["intro"])
    now = "".join(f"<li><span></span>{p}</li>" for p in ABOUT["now"])
    skills = "".join(f"<span>{s}</span>" for s in ABOUT["skills"])
    timeline = "".join(
        f'<li><span class="tl-year">{year}</span><span class="tl-dot"></span><p>{text}</p></li>'
        for year, text in ABOUT["timeline"]
    )
    body = f"""<section class="about-hero">
  <div class="about-portrait reveal" aria-hidden="true">
    <span class="portrait-glyph">墨</span>
    <span class="portrait-line"></span>
    <em>{SITE['author_en']}</em>
    <span class="portrait-seal">{SITE['author'][0]}</span>
  </div>
  <div class="about-intro reveal" style="--d:.08s">
    <p class="eyebrow">ABOUT <i>/</i> 关于</p>
    <h1>你好，<br>我是{SITE['author']}。</h1>
    <p class="lede">{ABOUT['lede']}</p>
    <div class="about-quick">
      <span>{SITE['location']}</span>
      <span>{SITE['role']}</span>
      <span>正在学习慢下来</span>
    </div>
  </div>
</section>

<section class="about-body">
  <div class="about-main reveal">
    <h2><span>01</span>写在前面</h2>
    {intro}
    <h2><span>02</span>现在</h2>
    <ul class="now-list">{now}</ul>
    <blockquote class="about-quote">把复杂的事说简单，把简单的事做认真。</blockquote>
  </div>
  <aside class="about-side">
    <div class="info-card reveal">
      <h3>技能 <em>STACK</em></h3>
      <div class="skill-list">{skills}</div>
    </div>
    <div class="info-card reveal" style="--d:.08s">
      <h3>联系 <em>CONTACT</em></h3>
      <a class="contact-link" href="mailto:{SITE['email']}"><span>Email</span>{SITE['email']}</a>
      <a class="contact-link" href="{SITE['github']}" target="_blank" rel="noopener"><span>GitHub</span>@{SITE['github_handle']}</a>
      <p class="contact-note">不用客气，也不用正式。写清楚你想说什么就好。</p>
    </div>
    <div class="info-card reveal" style="--d:.16s">
      <h3>本站 <em>SITE</em></h3>
      <dl class="site-facts">
        <div><dt>构建</dt><dd>原生 HTML / CSS / JS</dd></div>
        <div><dt>主题</dt><dd>科技 · 古风 · 简约</dd></div>
        <div><dt>托管</dt><dd>GitHub Pages</dd></div>
        <div><dt>起始</dt><dd>{SITE['start_year']}</dd></div>
      </dl>
    </div>
  </aside>
</section>

<section class="timeline-section">
  <div class="section-head"><h2><span class="idx">03</span>时间线</h2><span class="section-note">A FEW STEPS</span></div>
  <ul class="timeline">{timeline}</ul>
</section>

<section class="about-cta reveal">
  <p class="eyebrow">STAY IN TOUCH</p>
  <h2>如果你也在意<br>文字与界面的质感</h2>
  <p>欢迎写信聊聊，或者只是告诉我你读到了哪一句。</p>
  <a class="btn btn-primary" href="mailto:{SITE['email']}"><span>写一封邮件</span><b>→</b></a>
</section>"""
    return shell(
        title=f"关于 · {SITE['name']}",
        description=f"关于{SITE['author']}：前端工程师、写作者，以及墨间背后的故事。",
        body=body,
        active="about",
        body_class="page-about",
        canonical_path="about.html",
    )


def not_found_page():
    body = """<section class="notfound">
  <p class="eyebrow">404 <i>/</i> LOST IN SPACE</p>
  <h1>这一页<br>走丢了<span>。</span></h1>
  <p>你要找的页面不在这里，也许它被删掉，也许链接写错了。</p>
  <a class="btn btn-primary" href="index.html"><span>回到首页</span><b>→</b></a>
</section>"""
    return shell(
        title=f"页面未找到 · {SITE['name']}",
        description="这一页走丢了。",
        body=body,
        body_class="page-404",
        canonical_path=None,
        head_extra='<meta name="robots" content="noindex">',
    )


def write(path, text):
    full = ROOT / path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(text, encoding="utf-8", newline="\n")
    print(f"  wrote {path}  ({len(text.encode('utf-8')) / 1024:.1f} KB)")


def main():
    print("Building 墨间 ...")
    write("index.html", home_page())
    write("articles.html", articles_page())
    write("about.html", about_page())
    write("404.html", not_found_page())
    for i, post in enumerate(POSTS):
        write(f"posts/{post['slug']}.html", post_page(post, i))

    write(".nojekyll", "")

    if SITE["url"]:
        base = SITE["url"].rstrip("/")
        urls = [f"{base}/", f"{base}/articles.html", f"{base}/about.html"]
        urls += [f"{base}/posts/{p['slug']}.html" for p in POSTS]
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls)
            + "</urlset>\n"
        )
        write("sitemap.xml", sitemap)
        write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")

    print(f"Done: {len(POSTS)} posts.")


if __name__ == "__main__":
    main()
