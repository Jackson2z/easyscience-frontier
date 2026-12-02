#!/usr/bin/env python3
"""抓取公开来源的选题元数据；只生成候选清单，不修改文章或网页。"""

import argparse
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import os
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
MAX_RESPONSE = 8 * 1024 * 1024


def fetch(url, *, github_token=None):
    request = Request(url, headers={'User-Agent': 'EasyScience-Frontier/1.0'})
    if github_token and urlsplit(url).hostname == 'api.github.com':
        request.add_unredirected_header('Authorization', f'Bearer {github_token}')
    with urlopen(request, timeout=18) as response:
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError('响应超出大小限制')
    return data


def releases(repo, body):
    for release in json.loads(body):
        if release['draft'] or release['prerelease'] or not release['published_at']:
            continue
        url = release['html_url']
        if not url.startswith(f'https://github.com/{repo}/releases/tag/'):
            continue
        yield {
            'section': 'agents', 'kind': 'GitHub Release', 'source': repo,
            'title': release['name'] or release['tag_name'], 'url': url,
            'date': datetime.fromisoformat(release['published_at']).date().isoformat(),
        }


def papers(feed, body):
    document = ElementTree.fromstring(body)
    channel = document.find('channel')
    if channel is None:
        raise ValueError('arXiv RSS 缺少 channel')
    for item in channel.findall('item'):
        title = ' '.join(item.findtext('title', '').split())
        url = item.findtext('link', '').strip()
        text = (title + ' ' + ' '.join(item.findtext('description', '').split())).casefold()
        announcement = item.findtext('{http://arxiv.org/schemas/atom}announce_type', '').casefold()
        if announcement not in {'new', 'cross'} or not title or not url.startswith('https://arxiv.org/abs/'):
            continue
        if not any(term.casefold() in text for term in feed['terms']):
            continue
        yield {
            'section': feed['section'], 'kind': 'arXiv 预印本', 'source': feed['category'],
            'title': title, 'url': url,
            'date': parsedate_to_datetime(item.findtext('pubDate')).date().isoformat(),
        }


def identifier(url):
    parts = urlsplit(url)
    path = parts.path.rstrip('/')
    if parts.hostname == 'arxiv.org':
        path = re.sub(r'v[0-9]+$', '', path)
    return parts.hostname, path


def shortlist(entries, published, cutoff):
    seen = {identifier(url) for url in published}
    for entry in sorted(entries, key=lambda item: (item['date'], item['url']), reverse=True):
        key = identifier(entry['url'])
        if key not in seen and entry['date'] >= cutoff:
            seen.add(key)
            yield entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--days', type=int, help='覆盖 sources.json 的回看天数，用于补查')
    args = parser.parse_args()
    sources = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))
    content = json.loads((ROOT / 'content.json').read_text(encoding='utf-8'))
    days = args.days if args.days is not None else sources['lookback_days']
    if not 1 <= days <= 60:
        parser.error('回看天数须为 1 到 60')
    for repo in sources['github_releases']:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
            parser.error('无效的 GitHub 仓库名')
    for feed in sources['arxiv_feeds']:
        if not re.fullmatch(r'[a-zA-Z0-9.-]+', feed['category']):
            parser.error('无效的 arXiv 分类')

    now = datetime.now(timezone.utc)
    cutoff = (now.date() - timedelta(days=days - 1)).isoformat()
    published = [article['source'] for section in content for article in section['articles']]
    entries, failures = [], []
    count = 0
    for repo in sources['github_releases']:
        count += 1
        try:
            body = fetch(f'https://api.github.com/repos/{repo}/releases?per_page=10', github_token=os.getenv('GITHUB_TOKEN'))
            entries.extend(list(releases(repo, body)))
        except (URLError, TimeoutError, ValueError, KeyError, TypeError) as exc:
            failures.append({'source': repo, 'error': str(exc)})
    for feed in sources['arxiv_feeds']:
        count += 1
        try:
            body = fetch(f'https://rss.arxiv.org/rss/{feed["category"]}')
            entries.extend(list(papers(feed, body)))
        except (URLError, TimeoutError, ValueError, ElementTree.ParseError, TypeError) as exc:
            failures.append({'source': feed['category'], 'error': str(exc)})

    candidates = list(shortlist(entries, published, cutoff))
    report = {'as_of': now.isoformat(), 'cutoff': cutoff, 'sources_checked': count, 'failures': failures, 'candidates': candidates}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    summary = f'查询 {count} 个来源，得到 {len(candidates)} 条未发布候选，失败 {len(failures)} 个。'
    print(summary)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as output:
            output.write(f'{summary}\n\n下载本次运行的「frontier-candidates」产物查看候选与失败明细。\n')
    if count == 0 or failures:
        parser.exit(1, '有来源未能核对；已保留本次候选和失败明细。\n')


if __name__ == '__main__':
    main()
