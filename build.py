"""Build the bilingual portfolio with Python 3.10+ and its standard library."""
from __future__ import annotations

import argparse
import base64
from datetime import date
from functools import lru_cache
from html import escape
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import tempfile
from string import Template
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
LANGS = ('en', 'pt')
CATEGORIES = ('personal', 'professional', 'academic')
PUBLIC_DIRS = ('assets', 'evidence', 'demos')
ICON_PATHS = {
    'pin': '<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2.4"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/>',
    'document': '<path d="M6 3h8l4.5 4.5V21H6Z"/><path d="M14 3v5h4M9 12h6M9 16h6"/>',
    'scan': '<path d="M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5"/><circle cx="12" cy="12" r="4"/>',
    'sound': '<path d="M3 10v4m3-7v10m3-14v18m3-14v10m3-12v14m3-11v8m3-6v4"/>',
    'layers': '<path d="m12 3 10 5-10 5L2 8Zm-9 10 9 4.5 9-4.5m-18 5 9 4 9-4"/>',
    'chart': '<path d="M4 3v17h17M8 16v-4m5 4V8m5 8V5"/>',
    'book': '<path d="M3 4c4-1 6 .1 9 2 3-1.9 5-3 9-2v14c-4-1-6 0-9 2-3-2-5-3-9-2Z"/><path d="M12 6v14"/>',
    'briefcase': '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V4h8v3M3 12c6 3 12 3 18 0m-11 1h4"/>',
    'code': '<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-13-3 16"/>',
    'demo': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m10 9 5 3-5 3Z"/>',
    'zip': '<path d="M5 3h11l4 4v14H5Z"/><path d="M11 4v8m-1 2h3v3h-3z"/>',
    'link': '<path d="m9 14 5-5m-6 2-2 2a3.5 3.5 0 0 0 5 5l2-2m-2-8 2-2a3.5 3.5 0 0 1 5 5l-2 2"/>',
}
MARK = '<svg class="brand-mark" viewBox="7 10 50 44" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="5" stroke-linejoin="round"><path d="M12 46l9-29h11c11 0 15 7 12 15-3 9-9 14-20 14h-5"/><path d="M34 46c10-2 17-10 19-22"/></g></svg>'
SPRITE = '<svg class="sprite" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><defs>' + ''.join(f'<symbol id="i-{name}" viewBox="0 0 24 24">{paths}</symbol>' for name, paths in ICON_PATHS.items()) + '</defs></svg>'
CATEGORY_ICON = {'personal':'code', 'professional':'briefcase', 'academic':'book'}
MONTHS = {'en': 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), 'pt':'jan fev mar abr mai jun jul ago set out nov dez'.split()}


def esc(value):
    return escape(str(value), quote=True)


def icon(name):
    return f'<svg class="icon" aria-hidden="true"><use href="#i-{name}"></use></svg>'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


@lru_cache(maxsize=None)
def template(name):
    return Template((ROOT / 'templates' / (name + '.html')).read_text(encoding='utf-8'))


def translated(value, lang):
    if isinstance(value, dict):
        return value.get(lang) or value.get('pt') or value.get('en') or ''
    return value or ''


def date_label(value, lang):
    d = date.fromisoformat(value)
    month = MONTHS[lang][d.month - 1]
    return f'{month} {d.day}, {d.year}' if lang == 'en' else f'{d.day} {month}. {d.year}'


def route(lang, slug=''):
    prefix = '' if lang == 'en' else 'pt/'
    journal = 'journal/' if lang == 'en' else 'diario/'
    if not slug:
        return prefix + 'index.html'
    if slug == '@journal':
        return prefix + journal + 'index.html'
    return prefix + journal + slug + '/index.html'


def safe_web_url(value):
    split = urlsplit(value)
    return split.scheme == 'https' and bool(split.netloc) and not split.username and not split.password


def checked_local(path, output):
    parts = Path(path).parts
    if not parts or parts[0] not in PUBLIC_DIRS or '..' in parts or '\\' in path or not (output / path).is_file():
        raise ValueError(f'Unknown site asset: {path}')
    return path


def write_photo(photo, slug, index, output):
    payload = photo.pop('data', None)
    if payload is None:
        checked_local(photo['src'], output)
        return
    mime, sep, encoded = payload.partition(',')
    formats = {'data:image/webp;base64':'webp', 'data:image/jpeg;base64':'jpg', 'data:image/png;base64':'png'}
    if not sep or mime not in formats or len(encoded) > 8_000_000:
        raise ValueError('Choose a PNG, JPEG or WebP image of up to 6 MB.')
    raw = base64.b64decode(encoded, validate=True)
    suffix = formats[mime]
    signatures = {'jpg':raw.startswith(b'\xff\xd8\xff'), 'png':raw.startswith(b'\x89PNG\r\n\x1a\n'), 'webp':raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'}
    if not signatures[suffix]:
        raise ValueError('The image does not match its file type.')
    photo['src'] = f'assets/uploads/{slug}-{index}.{suffix}'
    dest = output / photo['src']
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)


def load_posts(source, output):
    posts = []
    seen = set()
    for path in sorted(source.glob('*.json')):
        try:
            post = read_json(path)
            slug = post['slug']
            if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}',slug) or slug in seen:
                raise ValueError('Duplicate or invalid slug.')
            seen.add(slug)
            date.fromisoformat(post['date'])
            if post['category'] not in CATEGORIES or post.get('kind','project') not in ('case','note','project'):
                raise ValueError('Unknown category or publication type.')
            if not post['text'] or set(post['text']) - set(LANGS):
                raise ValueError('Provide Portuguese or English text.')
            for entry in post['text'].values():
                if not entry['title'].strip() or not entry['summary'].strip() or not entry['sections']:
                    raise ValueError('A title, summary and article text are required.')
                for section in entry['sections']:
                    if not section['paragraphs'] or any(not isinstance(p,str) or not p.strip() for p in section['paragraphs']):
                        raise ValueError('Empty section in the article.')
            for i, photo in enumerate(post.get('photos',[]), 1):
                if not translated(photo.get('alt'),'pt').strip():
                    raise ValueError('Images need alternative text.')
                write_photo(photo,slug,i,output)
            for field in ('cover','audio'):
                if post.get(field): checked_local(post[field],output)
            for item in post.get('resources',[]):
                if not safe_web_url(item['path']): checked_local(item['path'],output)
            posts.append(post)
        except (KeyError,TypeError,ValueError,OSError) as error:
            raise ValueError(f'{path.name}: {error}') from error
    return sorted(posts, key=lambda p:(p['date'],p.get('priority',10),p['slug']), reverse=True)


class Page:
    def __init__(self, output, path, lang, strings, base_url=''):
        self.output, self.path, self.lang = output, path, lang
        self.s, self.base_url = strings[lang], base_url.rstrip('/')
        self.root = '../' * path.count('/')

    def href(self, path):
        if safe_web_url(path): return esc(path)
        return esc(posixpath.relpath(path, posixpath.dirname(self.path) or '.'))

    def url(self, slug=''):
        return self.href(route(self.lang,slug))

    def render(self, body, title, description, page_class, slug='', cover=None):
        lang_links = []
        extra = []
        for lang, label in (('en','EN'),('pt','PT')):
            language = 'en' if lang == 'en' else 'pt-BR'
            target = route(lang,slug)
            if lang == self.lang:
                lang_links.append(f'<span lang="{language}" aria-current="page">{label}</span>')
            else:
                name = 'English' if lang == 'en' else 'Português'
                lang_links.append(f'<a href="{self.href(target)}" lang="{language}" hreflang="{language}" aria-label="{name}">{label}</a>')
            if self.base_url:
                extra.append(f'<link rel="alternate" hreflang="{language}" href="{esc(self.base_url)}/{target}">')
        if self.base_url:
            exact = esc(self.base_url + '/' + self.path)
            extra += [f'<link rel="canonical" href="{exact}">', f'<meta property="og:url" content="{exact}">']
            extra.append(f'<meta property="og:image" content="{esc(self.base_url + "/" + (cover or "assets/media/optics.webp"))}">')
        home = self.url()
        home_anchor = '' if page_class == 'page-home' else home
        links = [(home_anchor+'#projects',self.s['nav_projects']), (home_anchor+'#journey',self.s['nav_journey']), (self.url('@journal'),self.s['nav_journal'])]
        nav = ''.join(f'<a href="{url}"'+(' aria-current="page"' if page_class=='page-archive' and i==2 else '')+f'>{esc(label)}</a>' for i,(url,label) in enumerate(links))
        repo = os.environ.get('GITHUB_REPOSITORY','')
        source_link = ''
        if re.fullmatch(r'[\w.-]+/[\w.-]+',repo):
            label = 'Source on GitHub' if self.lang == 'en' else 'Código no GitHub'
            source_link = f'<a href="https://github.com/{esc(repo)}">{label}</a>'
        params = {
            'source_link': source_link,
            **self.s,
            'locale': self.s['locale'],
            'root': self.root,
            'title': esc(title),
            'description': esc(description),
            'body': body,
            'head_extra': '\n'.join(extra),
            'og_type': 'article' if page_class=='page-article' else 'website',
            'icons': SPRITE,
            'pin': icon('pin'),
            'mail': icon('mail'),
            'mark': MARK,
            'nav': nav,
            'home': home,
            'contact': home_anchor+'#contact',
            'languages': '<span class="divide" aria-hidden="true">/</span>'.join(lang_links),
            'page_class': page_class,
        }
        path = self.output/self.path
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(template('layout').substitute(params),encoding='utf-8')

    def tags(self, items):
        return '<div class="tag-group">'+''.join(f'<span class="tag">{esc(item)}</span>' for item in items)+'</div>'

    def card(self, post):
        txt = translated(post['text'],self.lang)
        return f'''<a class="card" href="{self.url(post['slug'])}"><div class="card-media"><img src="{self.href(post['cover'])}" alt="{esc(translated(post.get('coverAlt'),self.lang))}" width="1080" height="510" loading="lazy"></div><div class="card-content"><div class="card-meta">{esc(txt['area'])}</div><h3>{esc(txt['title'])}</h3><div class="card-sub">{esc(txt['subtitle'])}</div><p>{esc(txt['summary'])}</p><div class="card-end">{self.tags(post.get('stack',[])[:2])}<span class="card-read">{self.s['read_case']}</span></div></div></a>'''

    def row(self, post, thumbnails=False):
        lang = self.lang if self.lang in post['text'] else next(iter(post['text']))
        txt = post['text'][lang]
        title = txt['title'] + (' · '+txt['subtitle'] if txt.get('subtitle') else '')
        category = post['category']
        photo = post.get('cover') or next((p['src'] for p in post.get('photos',[])),None)
        image = f'<img class="row-thumb" src="{self.href(photo)}" alt="" loading="lazy" width="108" height="68">' if thumbnails and photo else ''
        item_lang = 'pt-BR' if lang == 'pt' else 'en'
        return f'''<a class="entry-row" href="{self.url(post['slug'])}" data-post-category="{category}"><span class="row-category">{icon(CATEGORY_ICON[category])}{self.s[category]}</span><div class="row-copy">{image}<div lang="{item_lang}"><h3 class="row-title">{esc(title)}</h3><p class="row-summary">{esc(txt['summary'])}</p></div></div><time class="row-date" datetime="{post['date']}">{date_label(post['date'],self.lang)}</time></a>'''

    def home(self, posts):
        featured = [p for p in posts if p.get('featured')]
        latest = [p for p in posts if not p.get('featured')][:3]
        areas = ''.join(f'<a class="discipline" href="{self.url(a["slug"])}">{icon(a["icon"])}{esc(a["label"])}</a>' for a in self.s['areas'])
        miles = ''.join(f'<div class="milestone"><span class="mile-dot" aria-hidden="true"></span><div><span class="mile-meta">{esc(m["when"])}</span><h3>{esc(m["title"])}</h3><p>{esc(m["body"])}</p></div></div>' for m in self.s['milestones'])
        body = template('home').substitute({
            **self.s,
            'root': self.root,
            'hero_title': f'{esc(self.s["hero_first"])}<br><em>{esc(self.s["hero_second"])}</em>',
            'file_icon': icon('document'),
            'mail': icon('mail'),
            'scan': icon('scan'),
            'forma': self.url('forma'),
            'disciplines': areas,
            'cards': ''.join(self.card(p) for p in featured),
            'milestones': miles,
            'recent': ''.join(self.row(p) for p in latest),
            'archive': self.url('@journal'),
        })
        self.render(body,self.s['home_title'],self.s['home_description'],'page-home')

    def archive(self, posts):
        filters = ''.join(f'<button type="button" class="filter" data-category="{c}" aria-pressed="{str(c=="all").lower()}">{self.s[c]}</button>' for c in ('all','professional','personal','academic'))
        body = template('archive').substitute({**self.s,'filters':filters,'status':f'{len(posts)} {self.s["plural"]}','rows':''.join(self.row(p,True) for p in posts)})
        self.render(body,self.s['journal_title']+' | Danilo Carvalho',self.s['archive_intro'],'page-archive','@journal')

    def article(self, post):
        lang = self.lang if self.lang in post['text'] else next(iter(post['text']))
        txt = post['text'][lang]
        sections = []
        for section in txt['sections']:
            heading = f'<h2>{esc(section["heading"])}</h2>' if section.get('heading') else ''
            paragraphs = ''.join(f'<p>{esc(p)}</p>' for p in section['paragraphs'])
            sections.append('<section>'+heading+paragraphs+'</section>')
        figures = []
        if post.get('cover'):
            figures.append(f'<figure class="article-cover"><img width="1080" height="510" src="{self.href(post["cover"])}" alt="{esc(translated(post.get("coverAlt"),lang))}"></figure>')
        cover = ''.join(figures)
        figures.clear()
        for photo in post.get('photos',[]):
            caption = translated(photo.get('caption'),lang)
            caption_html = f'<figcaption>{esc(caption)}</figcaption>' if caption else ''
            figures.append(f'<figure><img src="{self.href(photo["src"])}" alt="{esc(translated(photo["alt"],lang))}" loading="lazy">{caption_html}</figure>')
        audio = ''
        if post.get('audio'):
            audio = f'<section class="audio-block"><h2>{self.s["audio_title"]}</h2><p>{self.s["audio_label"]}</p><audio controls preload="none" aria-label="{self.s["audio_label"]}" src="{self.href(post["audio"])}"></audio></section>'
        aside = []
        if post.get('resources'):
            links = []
            for item in post['resources']:
                kind = item.get('kind','document')
                if kind not in ICON_PATHS: kind = 'link'
                path = item['path']
                attr = ' download' if path.endswith(('.zip','.ipynb')) else ''
                links.append(f'<a class="resource {kind}" href="{self.href(path)}"{attr}>{icon(kind)}<span>{esc(translated(item["label"],self.lang))}</span></a>')
            aside.append((self.s['resources_title'],''.join(links)))
        if post.get('stats'):
            metrics = ''.join(f'<div class="metric"><strong>{esc(translated(m["value"],self.lang))}</strong><span>{esc(translated(m["label"],self.lang))}</span></div>' for m in post['stats'])
            aside.append((self.s['metrics_title'],metrics))
        if post.get('stack'): aside.append((self.s['stack_title'],self.tags(post['stack'])))
        if not aside: aside.append((self.s['journal_title'],f'<a class="text-link" href="{self.url("@journal")}">{self.s["all_entries"]}</a>'))
        fallback = f'<span>{self.s["translated_"+lang]}</span>' if lang != self.lang else ''
        article_lang = 'pt-BR' if lang == 'pt' else 'en'
        subtitle = f'<p class="subtitle">{esc(txt["subtitle"])}</p>' if txt.get('subtitle') else ''
        body = template('article').substitute({
            **self.s,
            'article_lang': article_lang,
            'book': icon('book'),
            'archive': self.url('@journal'),
            'category': self.s[post['category']],
            'type': self.s[post.get('kind','project')],
            'article_title': esc(txt['title']),
            'summary': esc(txt['summary']),
            'subtitle': subtitle,
            'date_iso': post['date'],
            'date': date_label(post['date'],self.lang),
            'fallback_label': fallback,
            'cover': cover,
            'sections': ''.join(sections),
            'photos': ''.join(figures),
            'audio': audio,
            'sidebar': ''.join(f'<div class="aside-block"><h2>{heading}</h2>{block}</div>' for heading,block in aside),
            'contact': self.url()+'#contact',
        })
        full_title = ' · '.join(x for x in (txt['title'],txt.get('subtitle')) if x)
        self.render(body,full_title+' | Danilo Carvalho',txt['summary'],'page-article',post['slug'],post.get('cover'))


def build(output, source, base_url=''):
    output.mkdir(parents=True,exist_ok=True)
    for name in PUBLIC_DIRS:
        shutil.copytree(ROOT/name,output/name,dirs_exist_ok=True)
    posts = load_posts(source,output)
    strings = {lang:read_json(ROOT/'content'/f'{lang}.json') for lang in LANGS}
    for lang in LANGS:
        Page(output,route(lang),lang,strings,base_url).home(posts)
        Page(output,route(lang,'@journal'),lang,strings,base_url).archive(posts)
        for post in posts:
            Page(output,route(lang,post['slug']),lang,strings,base_url).article(post)
    (output/'.nojekyll').touch()
    return len(posts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'dist')
    parser.add_argument('--posts',type=Path,default=ROOT/'content/posts')
    parser.add_argument('--base-url',default=os.environ.get('PAGES_BASE_URL',''))
    args = parser.parse_args()
    if args.output.resolve() == ROOT or any(args.output.resolve().is_relative_to(ROOT/name) for name in (*PUBLIC_DIRS,'content','templates')):
        parser.error('Use a separate output directory, such as dist.')
    # A failed input must not replace the most recent working local preview.
    args.output = args.output.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temporary:
        staging = Path(temporary) / 'site'
        total = build(staging, args.posts, args.base_url)
        generated = sorted(str(p.relative_to(staging)) for p in staging.rglob('*') if p.is_file())
        manifest = args.output / '.portfolio-build.json'
        old_files = read_json(manifest) if manifest.is_file() else []
        args.output.mkdir(parents=True, exist_ok=True)
        for name in generated:
            target = args.output / name
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staging / name, target)
        for name in set(old_files) - set(generated):
            target = (args.output / name).resolve()
            if target.is_relative_to(args.output) and target.is_file():
                target.unlink()
        manifest.write_text(json.dumps(generated, indent=2), encoding='utf-8')
    print(f'Built {total} publications in English and Portuguese at {args.output}')
