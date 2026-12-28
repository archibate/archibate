"""Render the two README images with Python 3 and an authenticated GitHub CLI."""

import json
import math
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from xml.etree import ElementTree


QUERY = '''
query($endCursor: String) {
  user(login: "archibate") {
    followers { totalCount }
    repositories(first: 60, after: $endCursor, privacy: PUBLIC,
                 ownerAffiliations: OWNER, isFork: false) {
      pageInfo { hasNextPage endCursor }
      totalCount
      nodes {
        stargazerCount
        languages(first: 50, orderBy: {field: SIZE, direction: DESC}) {
          totalSize
          edges { size node { name } }
        }
      }
    }
  }
  course: repository(owner: "parallel101", name: "course") { stargazerCount }
  book: repository(owner: "parallel101", name: "cppguidebook") { stargazerCount }
}
'''


def stats():
    pages = json.loads(subprocess.check_output([
        'gh', 'api', 'graphql', '--paginate', '--slurp', '-f', 'query=' + QUERY,
    ]))
    first = pages[0]['data']
    repos = [repo for page in pages for repo in page['data']['user']['repositories']['nodes']]
    if len(repos) != first['user']['repositories']['totalCount']:
        raise ValueError('Incomplete repository listing')
    # Count bytes in public, non-fork personal repositories only. The two
    # teaching projects live in a separate organization and have their own rows.
    sizes = Counter()
    total = 0
    for repo in repos:
        total += repo['languages']['totalSize']
        for edge in repo['languages']['edges']:
            sizes[edge['node']['name']] += edge['size']
    rows = [
        ('Followers', first['user']['followers']['totalCount']),
        ('Personal repo stars', sum(r['stargazerCount'] for r in repos)),
        ('Parallel course stars', first['course']['stargazerCount']),
        ('C++ guidebook stars', first['book']['stargazerCount']),
    ]
    top = sizes.most_common(5)
    top.append(('Other', total - sum(size for _, size in top)))
    return rows, len(repos), top


def card(title, description, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="356" height="194" viewBox="0 0 356 194" role="img" aria-labelledby="title desc">
  <title id="title">{escape(title)}</title>
  <desc id="desc">{escape(description)}</desc>
  <defs>
    <linearGradient id="sky" x2=".9" y2="1">
      <stop stop-color="#212642"/><stop offset="1" stop-color="#171a2c"/>
    </linearGradient>
    <clipPath id="frame"><rect width="356" height="194" rx="16"/></clipPath>
  </defs>
  <rect width="356" height="194" rx="16" fill="url(#sky)"/>
  <g clip-path="url(#frame)" font-family="-apple-system,Segoe UI,DejaVu Sans,sans-serif" font-size="13" fill="#c7d2f6">
    <text x="21" y="32" font-weight="bold" font-size="16" fill="#a8c9ff">{escape(title)}</text>
{body}
  </g>
  <rect x=".5" y=".5" width="355" height="193" rx="15.5" fill="none" stroke="#384263"/>
</svg>
'''


def github(rows):
    sky = '''    <defs>
      <radialGradient id="haze"><stop stop-color="#a1c4ff" stop-opacity=".28"/><stop offset="1" stop-color="#7191e8" stop-opacity="0"/></radialGradient>
    </defs>
    <circle cx="299" cy="56" r="70" fill="url(#haze)"/>
    <path d="M304 34 A22 22 0 1 0 318 70 A21 21 0 0 1 304 34" fill="#ffe3b2"/>
    <path fill="#a1bffc" d="M254 78l1.4 5 4.6 1.4-4.6 1.4-1.4 5-1.4-5-4.6-1.4 4.6-1.4z M330 21l1 4 4 1-4 1-1 4-1-4-4-1 4-1z"/>
    <g fill="#bdd5ff"><circle cx="232" cy="33" r="1.2"/><circle cx="261" cy="48" r="1"/><circle cx="291" cy="104" r="1.1"/><circle cx="333" cy="84" r="1.3"/><circle cx="277" cy="20" r="1"/></g>
    <path fill="#394773" d="M193 194L258 141 269 143 315 92 331 111 356 103V194Z"/>
    <path fill="#687aa7" d="M284 126L315 92 331 111 319 104 314 111 310 106Z"/>
    <path fill="#2a3458" d="M156 194L211 170 247 158 279 128 307 143 356 114V194Z"/>
    <path fill="#14192f" d="M150 194Q220 168 277 171L327 143 356 137V194Z"/>'''
    labels = []
    for i, (name, value) in enumerate(rows):
        y = 66 + i * 31
        labels.append(f'    <text x="21" y="{y}">{escape(name)}</text>'
                      f'<text x="221" y="{y}" text-anchor="end" font-size="15" font-weight="bold" fill="#e6ebff">{value:,}</text>')
    return card('GitHub', '; '.join(f'{k}: {v}' for k, v in rows), '\n'.join([sky, *labels]))


def languages(count, top):
    colors = ['#7aa2f7', '#7ed7d7', '#b59af8', '#e7be82', '#ee91b1', '#5c709e']
    total = sum(size for _, size in top)
    if not total:
        raise ValueError('No language data available')
    items = [
        '    <text x="335" y="32" text-anchor="end" fill="#a1adcd" font-size="11">BY CODE SIZE</text>',
        f'    <text x="82" y="112" text-anchor="middle" font-weight="bold" font-size="23" fill="#e6ebff">{count}</text>',
        '    <text x="82" y="130" text-anchor="middle" font-size="12">repos</text>',
    ]
    angle = -90
    circumference = math.tau * 51
    for i, ((name, size), color) in enumerate(zip(top, colors)):
        fraction = size / total
        arc = max(0, circumference * fraction - 2.5)
        y = 61 + i * 22
        items.extend([
            f'    <circle cx="82" cy="111" r="51" fill="none" stroke="{color}" stroke-width="14" stroke-dasharray="{arc:.3f} 400" transform="rotate({angle:.3f} 82 111)"/>',
            f'    <circle cx="167" cy="{y-4}" r="4" fill="{color}"/>',
            f'    <text x="180" y="{y}">{escape(name)}</text><text x="335" y="{y}" text-anchor="end">{fraction:.1%}</text>',
        ])
        angle += fraction * 360
    description = f'By bytes across {count} public non-fork repositories: ' + ', '.join(
        f'{name} {size / total:.1%}' for name, size in top)
    return card('Languages', description, '\n'.join(items))


if __name__ == '__main__':
    rows, count, top = stats()
    for name, svg in [('github', github(rows)), ('languages', languages(count, top))]:
        ElementTree.fromstring(svg)
        Path(f'assets/{name}.svg').write_text(svg, encoding='utf-8')
