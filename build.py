#!/usr/bin/env python3
"""由一份选读内容生成 GitHub Pages 静态页面。"""

import argparse
from datetime import date
from html import escape
import json
import posixpath
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
HOME = "https://easyscience.top/"
SLUG = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def local(page, target):
    return posixpath.relpath(target or ".", page or ".") + "/"


def asset(page, path):
    return posixpath.relpath(path, page or ".")


def section_link(page, section, current):
    state = ' aria-current="page"' if section["id"] == current else ""
    return f'<a href="{local(page, section["id"])}"{state}>{escape(section["title"])}</a>'


def layout(page, title, description, body, sections, current=None):
    links = "\n        ".join(section_link(page, item, current) for item in sections)
    return f'''<!doctype html>
<!-- 由 build.py 和 content.json 生成。 -->
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f7f6f2">
  <meta name="description" content="{escape(description)}">
  <title>{escape(title)} ｜ EasyScience 前沿</title>
  <link rel="icon" href="{asset(page, 'favicon.ico')}" sizes="any">
  <link rel="icon" type="image/svg+xml" href="{asset(page, 'favicon.svg')}">
  <link rel="apple-touch-icon" href="{asset(page, 'apple-touch-icon.png')}">
  <link rel="stylesheet" href="{asset(page, 'styles.css')}">
</head>
<body>
  <a class="skip-link" href="#main">跳到主要内容</a>
  <header class="site-header">
    <div class="shell header-inner">
      <a class="brand" href="{local(page, '')}" aria-label="EasyScience 前沿首页"><img src="{asset(page, 'brand/easyscience-logo.png')}" height="28" alt="EasyScience"></a>
      <nav class="main-nav" aria-label="主题章节">
        {links}
      </nav>
    </div>
  </header>
  <main id="main" class="shell main">
{body}
  </main>
  <footer class="site-footer">
    <div class="shell footer-inner">
      <a href="{local(page, '')}">前沿选读</a>
      <a href="{HOME}">返回 EasyScience 官网</a>
    </div>
  </footer>
</body>
</html>
'''


def breadcrumb(page, section, article=False):
    title = escape(section["title"])
    trailing = f'<a href="{local(page, section["id"])}">{title}</a><span aria-hidden="true">/</span><span aria-current="page">文章</span>' if article else f'<span aria-current="page">{title}</span>'
    return f'    <nav class="breadcrumbs" aria-label="当前位置"><a href="{local(page, "")}">前沿首页</a><span aria-hidden="true">/</span>{trailing}</nav>'


def article_meta(article):
    return f'<p class="meta">{escape(article["credit"])} <span aria-hidden="true">·</span> <time datetime="{article["date"]}">{article["date"]}</time></p>'


def homepage(sections):
    cards = []
    for n, section in enumerate(sections, 1):
        title, description = escape(section["title"]), escape(section["description"])
        cards.append(f'''        <li><a class="chapter-card" href="{local('', section['id'])}">
          <span class="meta">第 {n} 章 · {len(section['articles'])} 篇</span>
          <h3>{title}</h3>
          <p>{description}</p>
          <span class="action">进入章节 <span aria-hidden="true">→</span></span>
        </a></li>''')
    latest = sorted(((item, section) for section in sections for item in section["articles"]), key=lambda pair: pair[0]["date"], reverse=True)[:3]
    latest_links = [f'        <li><a href="{local("", section["id"] + "/" + item["id"])}">{escape(item["title"])}</a><span class="meta">{escape(section["title"])} · <time datetime="{item["date"]}">{item["date"]}</time></span></li>' for item, section in latest]
    body = f'''    <section class="cover" aria-labelledby="cover-title">
      <div>
        <p class="eyebrow">EasyScience · 前沿</p>
        <h1 id="cover-title">前沿选读</h1>
        <p class="lede">从论文复现、物理模拟到开源 Agent。按主题逐篇读，和原始论文、技术报告对照。</p>
        <a class="pill" href="#chapters">浏览章节 <span aria-hidden="true">↓</span></a>
      </div>
      <figure>
        <img src="assets/wind-tunnel.webp" width="1120" height="803" alt="八英尺高速风洞试验段内部，中央可见模型支架">
        <figcaption>八英尺高速风洞试验段 · <a href="https://images.nasa.gov/details/LRC-1957-B701_P-00959">NASA／NACA</a></figcaption>
      </figure>
    </section>
    <section id="chapters" aria-labelledby="chapters-title">
      <h2 id="chapters-title">按主题阅读</h2>
      <ul class="chapter-grid">
{chr(10).join(cards)}
      </ul>
    </section>
    <section class="latest" aria-labelledby="latest-title">
      <h2 id="latest-title">近期条目</h2>
      <ul class="entry-list">
{chr(10).join(latest_links)}
      </ul>
    </section>'''
    return layout('', '前沿选读', '阅读 AI 科研、物理模拟与开源 Agent 的论文和技术进展。', body, sections)


def chapter(sections, section):
    page = section['id']
    title, description = escape(section['title']), escape(section['description'])
    entries = []
    for n, article in enumerate(section['articles'], 1):
        url = local(page, f"{page}/{article['id']}")
        entries.append(f'''        <li class="chapter-entry"><span class="number" aria-hidden="true">{n:02}</span><div>
          {article_meta(article)}
          <h2><a href="{url}">{escape(article['title'])}</a></h2>
          <p>{escape(article['summary'])}</p>
        </div></li>''')
    body = f'''{breadcrumb(page, section)}
    <div class="chapter-heading"><p class="eyebrow">章节目录 · {len(entries)} 篇</p><h1>{title}</h1><p class="lede">{description}</p></div>
    <ol class="entry-list chapter-list" aria-label="本章文章">
{chr(10).join(entries)}
    </ol>'''
    return layout(page, section['title'], section['description'], body, sections, page)


def detail(sections, section, index):
    base = section['id']
    items = section['articles']
    article = items[index]
    page = f"{base}/{article['id']}"
    title = escape(article['title'])
    paragraphs = '\n'.join(f'      <section><h2>{escape(heading)}</h2><p>{escape(text)}</p></section>' for heading, text in article['sections'])
    controls = []
    if index > 0:
        previous = local(page, f"{base}/{items[index - 1]['id']}")
        controls.append(f'<a href="{previous}"><span class="meta">← 上一篇</span>{escape(items[index - 1]["title"])}</a>')
    if index + 1 < len(items):
        following = local(page, f"{base}/{items[index + 1]['id']}")
        controls.append(f'<a href="{following}"><span class="meta">下一篇 →</span>{escape(items[index + 1]["title"])}</a>')
    controls.append(f'<a href="{local(page, base)}"><span class="meta">章节目录</span>返回{escape(section["title"])}</a>')
    body = f'''{breadcrumb(page, section, article=True)}
    <article class="reading">
      <p class="eyebrow">{escape(section['title'])} · 第 {index + 1} / {len(items)} 篇</p>
      <h1>{title}</h1>
      {article_meta(article)}
      <p class="lede">{escape(article['summary'])}</p>
{paragraphs}
      <section class="original"><h2>查看原文</h2><a href="{escape(article['source'])}">{escape(article['source_title'])} <span aria-hidden="true">↗</span></a></section>
      <nav class="reading-nav" aria-label="继续阅读">{''.join(controls)}</nav>
    </article>'''
    return layout(page, article['title'], article['summary'], body, sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='检查静态页面与内容源是否一致')
    check = parser.parse_args().check
    sections = json.loads((ROOT / 'content.json').read_text(encoding='utf-8'))
    if not sections or len({s['id'] for s in sections}) != len(sections):
        parser.error('需要不重复的章节编号')
    for section in sections:
        items = section['articles']
        if not SLUG.fullmatch(section['id']) or not items or len({item['id'] for item in items}) != len(items):
            parser.error(f'章节编号或文章列表无效：{section["id"]}')
        for article in items:
            url = urlsplit(article['source'])
            if not SLUG.fullmatch(article['id']) or url.scheme != 'https' or not url.hostname or not article['sections']:
                parser.error(f'文章编号、正文或原文链接无效：{article["id"]}')
            date.fromisoformat(article['date'])
    pages = {'': homepage(sections)}
    for section in sections:
        pages[section['id']] = chapter(sections, section)
        for index, article in enumerate(section['articles']):
            pages[f"{section['id']}/{article['id']}"] = detail(sections, section, index)
    outputs = {ROOT / path / 'index.html': html for path, html in pages.items()}
    for output in sorted(set(ROOT.rglob('index.html')) - outputs.keys()):
        parser.error(f'存在已不在内容源中的页面：{output.relative_to(ROOT)}')
    for output, html in outputs.items():
        if check:
            if not output.exists() or output.read_text(encoding='utf-8') != html:
                parser.error(f'请重新生成：{output.relative_to(ROOT)}')
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(html, encoding='utf-8')
    print(f'{len(outputs)} 个静态页面已{"核验" if check else "生成"}。')


if __name__ == '__main__':
    main()
