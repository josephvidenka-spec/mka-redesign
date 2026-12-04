#!/usr/bin/env python3
"""Build the redesigned Mark Kamin & Associates site from content extracted from mka-world.com.

Usage: python3 build/build.py <content-json-dir> <raw-html-dir>
Writes static HTML pages into the folder above this script (the site root).
"""
import html, json, os, re, sys, glob
from urllib.parse import urlparse

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public')
JSON_DIR, RAW_DIR = sys.argv[1], sys.argv[2]
IMG_DIR = os.path.join(ROOT, 'assets', 'img')
IMG_FILES = set(os.listdir(IMG_DIR))
ORIGIN = 'https://mka-world.com'
esc = html.escape


def load(name):
    p = os.path.join(JSON_DIR, name + '.json')
    return json.load(open(p)) if os.path.exists(p) else None


def blocks(d, start=0):
    return [b for s in d['sections'][start:] for b in s]


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()


def titlecase(s):
    small = {'and', 'or', 'the', 'of', 'for', 'to', 'in', 'a', 'an', 'at', 'on', 'by'}
    if s.upper() != s:
        return s
    words = s.lower().split(' ')
    out = []
    for i, w in enumerate(words):
        if i and w in small:
            out.append(w)
        else:
            out.append('-'.join(p[:1].upper() + p[1:] for p in w.split('-')))
    return ' '.join(out)

# ------------------------------------------------------------------ routing
ALIASES = {'services/foundations-of-high-performance': 'services/foundations-for-high-performance',
           'calendar': 'schedule', 'clients/case-studies/detroit-based-talent-management-firm': 'case-studies/detroit-based-talent-management-firm'}
SIMPLE = {'': 'index.html', 'about-us': 'about.html', 'services': 'services.html', 'clients/case-studies': 'case-studies.html',
          'client-references': 'client-references.html', 'schedule': 'schedule.html', 'blog': 'blog.html', 'our-team': 'team.html',
          'careers': 'careers.html', 'contact': 'contact.html', 'our-cause': 'our-cause.html', 'press-release': 'press-release.html',
          'privacy-policy': 'privacy-policy.html', 'terms-of-use': 'terms-of-use.html'}
POST_SLUGS = []  # filled below
SERVICE_ANCHORS = {'services1': 'leadership-development', 'services2': 'individual-performance', 'services3': 'team-performance'}


def route(url):
    """Map an mka-world.com URL to a site-relative path, or None if it is not a page we build."""
    if not url:
        return None
    u = urlparse(url)
    if u.netloc and u.netloc.replace('www.', '') != 'mka-world.com':
        return None
    path = u.path.strip('/')
    if path.startswith('wp-content'):
        return None
    path = ALIASES.get(path, path)
    frag = SERVICE_ANCHORS.get(u.fragment, u.fragment)
    out = None
    if path in SIMPLE:
        out = SIMPLE[path]
    else:
        parts = path.split('/')
        if len(parts) == 2 and parts[0] == 'services':
            out = f'services/{parts[1]}.html'
        elif len(parts) == 2 and parts[0] == 'our-team':
            out = f'team/{parts[1]}.html'
        elif len(parts) == 2 and parts[0] == 'client-references':
            out = f'client-references/{parts[1]}.html'
        elif len(parts) == 2 and parts[0] == 'case-studies':
            out = f'case-studies/{parts[1]}.html'
        elif len(parts) == 1 and parts[0] in POST_SLUGS:
            out = f'blog/{parts[0]}.html'
        elif len(parts) == 1 and os.path.exists(os.path.join(JSON_DIR, 'our-team__' + parts[0] + '.json')):
            out = f'team/{parts[0]}.html'
    if out and frag:
        out += '#' + frag
    return out


class Page:
    def __init__(self, path):
        self.path = path
        self.depth = path.count('/')
        self.pre = '../' * self.depth

    def url(self, target):
        """Relative link from this page to a site path (or pass through external)."""
        if target is None:
            return '#'
        if target.startswith(('http://', 'https://', 'mailto:', 'tel:', '#')):
            r = route(target) if target.startswith('http') else None
            return self.pre + r if r else target
        return self.pre + target

    def img(self, src):
        if not src:
            return ''
        if src.startswith('assets/'):
            return self.pre + src
        m = re.match(r'https?://(?:www\.)?mka-world\.com/wp-content/uploads/(.+)$', src)
        if m:
            name = m.group(1).replace('/', '_')
            if name in IMG_FILES:
                return self.pre + 'assets/img/' + name
            # srcset truncation fallback: longest file starting with the same stem
            stem = re.sub(r'\.(jpe?g|png|webp|gif|svg)$', '', name, flags=re.I)
            cands = sorted([f for f in IMG_FILES if f.startswith(stem)], key=len)
            if cands:
                return self.pre + 'assets/img/' + cands[0]
        return src

    def fix_html(self, h):
        def rep(m):
            href = html.unescape(m.group(1))
            if href.startswith('http') and route(href):
                return f'href="{esc(self.url(href))}"'
            ext = href.startswith('http') and 'mka-world.com' not in href
            return f'href="{esc(href)}"' + (' target="_blank" rel="noopener"' if ext else '')
        return re.sub(r'href="([^"]*)"', rep, h)

# ------------------------------------------------------------------ icons
I = {
 'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
 'left': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
 'up': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>',
 'chev': '<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5"/></svg>',
 'pin': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
 'phone': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>',
 'mail': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
 'linkedin': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9h4v12H3zM9 9h3.8v1.7h.1c.5-1 1.8-2 3.8-2 4 0 4.8 2.6 4.8 6V21h-4v-5.6c0-1.3 0-3-1.9-3s-2.2 1.5-2.2 2.9V21H9z"/></svg>',
 'facebook': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M14 8h3V4h-3c-2.8 0-4.5 1.7-4.5 4.5V11H7v4h2.5v9h4v-9h3l.5-4h-3.5V8.8c0-.5.3-.8.5-.8z"/></svg>',
 'x': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.5 3h3.3l-7.2 8.2L22 21h-6.6l-5.2-6.7L4.3 21H1l7.7-8.8L.8 3h6.8l4.7 6.2zm-1.2 16h1.8L6.8 4.9H4.9z"/></svg>',
 'quote': '<svg viewBox="0 0 48 48" fill="currentColor" aria-hidden="true"><path d="M20 10C11 13 6 20 6 29v9h14V24h-7c0-5 3-8 8-10zm22 0c-9 3-14 10-14 19v9h14V24h-7c0-5 3-8 8-10z"/></svg>',
 'person': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg>',
 'lead': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2 4 7v10l8 5 8-5V7z"/><path d="M12 22V12M4 7l8 5 8-5"/></svg>',
 'team': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="8" r="3.2"/><circle cx="17" cy="9" r="2.6"/><path d="M2.5 20c0-3.6 3-6 6.5-6s6.5 2.4 6.5 6M15 14.2c3 .1 6.5 1.8 6.5 5.8"/></svg>',
 'chart': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-7"/></svg>',
 'gem': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12l4 6-10 12L2 9z"/><path d="M2 9h20M12 21 8 9l4-6 4 6z"/></svg>',
 'coins': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="9" cy="7" rx="6" ry="3"/><path d="M3 7v5c0 1.7 2.7 3 6 3s6-1.3 6-3V7"/><path d="M9 15v2c0 1.7 2.7 3 6 3s6-1.3 6-3v-5c0-1.7-2.7-3-6-3"/></svg>',
 'users': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="7" r="3.5"/><path d="M5 21v-1a7 7 0 0 1 14 0v1"/><path d="m16 3 2 2 3-3"/></svg>',
 'calendar': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4.5" width="18" height="17" rx="2.5"/><path d="M3 10h18M8 2.5v4M16 2.5v4"/></svg>',
 'screen': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4M10 8.5v5l4.5-2.5z"/></svg>',
 'book': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v17H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 21.5A2.5 2.5 0 0 1 6.5 19H20v3H6.5"/></svg>',
 'download': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12M6 11l6 6 6-6M4 21h16"/></svg>',
 'doc': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/></svg>',
 'play': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.72l-12-7.5A1 1 0 0 0 7 4.5z"/></svg>',
}

DIAMOND = '''<svg class="intro__diamond" viewBox="0 0 58 100" aria-hidden="true">
<polygon fill="#0B5CA2" points="29.1,0 17.3,20.7 29.1,35.3" style="animation-delay:.05s"/>
<polygon fill="#249BD3" points="28.9,0 40.7,20.7 28.9,35.3" style="animation-delay:.12s"/>
<polygon fill="#BAD6F0" points="0.2,50 17.3,20.7 29.1,35.3" style="animation-delay:.19s"/>
<polygon fill="#71B4E0" points="57.8,50 40.7,20.7 28.9,35.3" style="animation-delay:.26s"/>
<polygon fill="#71B4E0" points="0.2,50 29.1,35.3 29.1,50" style="animation-delay:.33s"/>
<polygon fill="#BAD6F0" points="57.8,50 28.9,35.3 28.9,50" style="animation-delay:.4s"/>
<polygon fill="#BAD6F0" points="0.2,50 29.1,64.7 29.1,50" style="animation-delay:.47s"/>
<polygon fill="#71B4E0" points="57.8,50 28.9,64.7 28.9,50" style="animation-delay:.54s"/>
<polygon fill="#71B4E0" points="0.2,50 17.3,79.3 29.1,64.7" style="animation-delay:.61s"/>
<polygon fill="#BAD6F0" points="57.8,50 40.7,79.3 28.9,64.7" style="animation-delay:.68s"/>
<polygon fill="#249BD3" points="29.1,100 17.3,79.3 29.1,64.7" style="animation-delay:.75s"/>
<polygon fill="#0B5CA2" points="28.9,100 40.7,79.3 28.9,64.7" style="animation-delay:.82s"/>
</svg>'''

LOGO_COLOR = 'assets/img/2022_05_mka-logo-color.svg'
LOGO_WHITE = 'assets/img/2023_02_40y-New-Correction-WHITE-Small.png'
IMG_MOUNTAIN = 'assets/img/2022_07_MKA-background-mountain2.jpg'
IMG_BURST = 'assets/img/2022_07_MKA-background-resources1.jpg'
IMG_SWIRL = 'assets/img/2022_06_MKA-background-warm-swirl.jpg'
IMG_MAP = 'assets/img/2022_06_MKA-locations-map.jpg'

# ------------------------------------------------------------------ site data
home = load('home')
services_d = load('services')

# Service categories, in the order of the live services page
CATS = []  # [{key,title,items:[{title,href,slug,summary}]}]
cat_keys = {'LEADERSHIP DEVELOPMENT': 'leadership-development', 'INDIVIDUAL PERFORMANCE': 'individual-performance', 'TEAM PERFORMANCE & CULTURE': 'team-performance'}
services_intro = []
cur = None
for s in services_d['sections'][1:]:
    for b in s:
        if b['t'] == 'heading' and b['text'].upper() in cat_keys and not b['href']:
            cur = {'key': cat_keys[b['text'].upper()], 'title': titlecase(b['text']), 'items': []}
            CATS.append(cur)
        elif b['t'] == 'heading' and b['tag'] == 'div' and cur is None:
            services_intro.append(b['text'])
        elif b['t'] == 'heading' and b['href'] and cur is not None:
            slug = route(b['href']).split('/')[1][:-5]
            cur['items'].append({'title': titlecase(b['text']).replace(' - ', ' – '), 'slug': slug, 'summary': '', 'extra': []})
        elif b['t'] == 'text' and cur and cur['items']:
            cur['items'][-1]['summary'] = plain(b['html'])
        elif b['t'] == 'button' and cur and cur['items'] and b['text'].lower() != 'learn more':
            cur['items'][-1]['extra'].append(b)
SERVICE_INDEX = {it['slug']: (c, it) for c in CATS for it in c['items']}
# the "You and Me Business Model" page exists on the live site but is not on the services index
EXTRA_SERVICE = ['you-and-me-business-model']
NAV_SERVICES = {
    'Individual Performance': ['mission-control-productivity-accomplishment-program', 'top-performer-curriculum-the-path-to-power', 'foundations-for-high-performance', 'coaching-for-entrepreneurs-business-owners', 'consultative-selling'],
    'Leadership Development': ['being-a-leader-and-the-effective-exercise-of-leadership', 'senior-leader-and-executive-development', 'leadership-management-coaching'],
    'Team Performance & Culture': ['integrity-assessment-for-maximizing-performance', 'communication-transforming-organizational-culture', 'strategic-visioning-execution', 'secrets-to-successful-remote-teaming'],
}

# Team, from the Our Team page (order, title, location)
team_d = load('our-team')
TEAM = []
team_intro = ''
for s in team_d['sections'][1:]:
    i = 0
    while i < len(s):
        b = s[i]
        if b['t'] == 'heading' and b['tag'] == 'div' and not TEAM and b['href'] and 'our-team/' not in (b['href'] or ''):
            team_intro = b['text']
        if b['t'] == 'image' and b['href'] and '/our-team/' in b['href']:
            name = s[i + 1]['text']; role = s[i + 2]['text']; loc = s[i + 3]['text']
            TEAM.append({'name': name, 'role': role, 'loc': loc.replace('Austin TX', 'Austin, TX'), 'img': b['src'], 'slug': route(b['href']).split('/')[1][:-5]})
            i += 4; continue
        if b['t'] == 'cta':
            team_cta = b
        i += 1
TEAM_BY_SLUG = {t['slug']: t for t in TEAM}

# Offices, from the Contact page
contact_d = load('contact')
OFFICES = []  # (region, city, [names])
HQ_HTML = ''
contact_note = ''
region = None
for b in contact_d['sections'][1]:
    if b['t'] == 'heading' and b['text'].startswith('Offices'):
        region = b['text'].replace('Offices - ', '')
    elif b['t'] == 'heading' and b['tag'] == 'h2' and region:
        OFFICES.append([region, b['text'].replace(' - ', ' – '), []])
    elif b['t'] == 'heading' and b['tag'] == 'div' and OFFICES:
        OFFICES[-1][2].append(b['text'])
    elif b['t'] == 'text' and not HQ_HTML:
        HQ_HTML = b['html']
    elif b['t'] == 'text':
        contact_note = b['html']


def person_slug(name):
    n = name.lower().replace("'", '')
    for t in TEAM:
        tn = t['name'].lower().replace("'", '')
        if tn == n or tn.split()[-1] == n.split()[-1] and tn.split()[0][:4] == n.split()[0][:4]:
            return t['slug']
    return None

# Client references index
refs_d = load('client-references')
refs_intro = plain(refs_d['sections'][1][0]['text']) if refs_d['sections'][1] else ''
INDUSTRIES = []
for s in refs_d['sections'][2:]:
    head = [b for b in s if b['t'] == 'heading']
    if not head:
        continue
    ind = {'title': head[0]['text'], 'items': []}
    for b in s:
        if b['t'] == 'image' and b['href']:
            r = route(b['href'])
            slug = r.split('/')[1][:-5] if r else None
            name = None
            if slug:
                rd = load('client-references__' + slug)
                if rd:
                    name = rd['sections'][0][0]['text'] if rd['sections'] and rd['sections'][0] else None
            if not name:
                name = re.sub(r'[-_]', ' ', os.path.basename(urlparse(b['href']).path)).replace('.pdf', '').replace('Letter 1', '').strip() or b['alt']
            ind['items'].append({'name': name, 'logo': b['src'], 'slug': slug, 'href': None if slug else b['href']})
    INDUSTRIES.append(ind)
REF_SLUGS = {it['slug'] for ind in INDUSTRIES for it in ind['items'] if it['slug']}

# Blog posts
POSTS = []
for f in sorted(glob.glob(os.path.join(RAW_DIR, '*.html'))):
    name = os.path.basename(f)[:-5]
    raw = open(f, encoding='utf-8', errors='ignore').read()
    if '"@type":"BlogPosting"' not in raw and '"@type":"Article"' not in raw and 'single-post' not in raw:
        continue
    if 'data-elementor-type="single-post"' not in raw:
        continue
    if name.startswith('case-studies__'):
        continue
    d = load(name)
    m = re.search(r'"datePublished":"([^"]+)"', raw)
    date = m.group(1)[:10] if m else ''
    bl = blocks(d)
    title = bl[0]['text'] if bl and bl[0]['t'] == 'heading' else d['title']
    img = next((b['src'] for b in bl if b['t'] == 'image'), None)
    body = ''.join(b['html'] for b in bl if b['t'] == 'text')
    dl = next((b['href'] for b in bl if b['t'] == 'button' and 'download' in b['text'].lower()), None)
    POSTS.append({'slug': name, 'title': title, 'date': date, 'img': img, 'body': body, 'download': dl, 'desc': d['description']})
POSTS.sort(key=lambda p: p['date'], reverse=True)
POST_SLUGS.extend(p['slug'] for p in POSTS)


def fmt_date(iso):
    import datetime
    try:
        return datetime.date.fromisoformat(iso).strftime('%B %-d, %Y')
    except Exception:
        return iso


def excerpt(h, n=170):
    t = plain(h)
    t = re.sub(r'^Written (and Collaborated )?by[^.]*?(Program Leader|CEO|Partner)\s*', '', t)
    return (t[:n].rsplit(' ', 1)[0] + '…') if len(t) > n else t

# Case studies
cs_d = load('clients__case-studies')
cs_intro = plain(cs_d['sections'][1][0]['text']) if len(cs_d['sections']) > 1 else ''
CASES = []
for s in cs_d['sections'][2:3]:
    for i, b in enumerate(s):
        if b['t'] == 'heading' and b['href']:
            img = s[i + 1]['src'] if i + 1 < len(s) and s[i + 1]['t'] == 'image' else None
            CASES.append({'title': b['text'], 'pdf': b['href'], 'img': img, 'slug': None, 'summary': ''})
for slug in ['matick-chevrolet', 'accelerating-winning-performance', 'detroit-based-talent-management-firm']:
    d = load('case-studies__' + slug)
    if not d:
        continue
    bl = blocks(d)
    title = bl[0]['text']
    img = next((b['src'] for b in bl if b['t'] == 'image'), None)
    body = ''.join(b['html'] for b in bl if b['t'] == 'text')
    dl = next((b['href'] for b in bl if b['t'] == 'button'), None)
    CASES.append({'title': title, 'pdf': dl, 'img': img, 'slug': slug, 'summary': excerpt(body, 200), 'body': body})

# ------------------------------------------------------------------ layout


def nav_html(p, active):
    def a(target, label, key=None):
        cur = ' aria-current="page"' if key and key == active else ''
        return f'<a class="nav__link" href="{p.url(target)}"{cur}>{label}</a>'
    svc_cols = ''
    for cat, slugs in NAV_SERVICES.items():
        lis = ''.join(f'<li><a href="{p.url("services/" + s + ".html")}">{esc(SERVICE_INDEX[s][1]["title"])}</a></li>' for s in slugs)
        svc_cols += f'<div><h6>{esc(cat)}</h6><ul>{lis}</ul></div>'
    mob_svc = ''.join(f'<h6>{esc(cat)}</h6>' + ''.join(f'<a href="{p.url("services/" + s + ".html")}">{esc(SERVICE_INDEX[s][1]["title"])}</a>' for s in slugs) for cat, slugs in NAV_SERVICES.items())
    return f'''<header class="nav" role="banner">
  <div class="nav__bar">
    <a class="nav__logo" href="{p.url('index.html')}" aria-label="Mark Kamin &amp; Associates home"><img src="{p.img(LOGO_COLOR)}" alt="Mark Kamin &amp; Associates" width="112" height="40"></a>
    <nav aria-label="Main"><ul class="nav__menu">
      <li class="nav__item">{a('index.html', 'Home', 'home')}</li>
      <li class="nav__item">{a('about.html', 'About', 'about')}</li>
      <li class="nav__item"><button class="nav__link" type="button" aria-expanded="false"{' aria-current="page"' if active == 'services' else ''}>Services {I['chev']}</button>
        <div class="dropdown dropdown--mega">{svc_cols}
          <div class="dropdown__foot"><span>Programs for leadership development, individual performance, and team performance &amp; culture.</span><a class="link-arrow" href="{p.url('services.html')}">All services {I['arrow']}</a></div>
        </div></li>
      <li class="nav__item"><button class="nav__link" type="button" aria-expanded="false"{' aria-current="page"' if active == 'clients' else ''}>Clients {I['chev']}</button>
        <div class="dropdown"><ul><li><a href="{p.url('case-studies.html')}">Case Studies</a></li><li><a href="{p.url('client-references.html')}">Client References</a></li></ul></div></li>
      <li class="nav__item">{a('schedule.html', 'Schedule', 'schedule')}</li>
      <li class="nav__item">{a('blog.html', 'Blog', 'blog')}</li>
      <li class="nav__item">{a('team.html', 'Team', 'team')}</li>
      <li class="nav__item">{a('careers.html', 'Careers', 'careers')}</li>
      <li class="nav__item">{a('our-cause.html', 'Our Cause', 'cause')}</li>
    </ul></nav>
    <div class="nav__cta"><a class="btn btn--outline" href="{p.url('contact.html')}">Contact Us</a></div>
    <button class="nav__burger" type="button" aria-label="Open menu" aria-expanded="false"><span></span></button>
  </div>
  <div class="mobile-panel">
    <a href="{p.url('index.html')}">Home</a><a href="{p.url('about.html')}">About</a>
    <details><summary>Services {I['chev']}</summary><a href="{p.url('services.html')}">All services</a>{mob_svc}</details>
    <details><summary>Clients {I['chev']}</summary><a href="{p.url('case-studies.html')}">Case Studies</a><a href="{p.url('client-references.html')}">Client References</a></details>
    <a href="{p.url('schedule.html')}">Schedule</a><a href="{p.url('blog.html')}">Blog</a><a href="{p.url('team.html')}">Team</a><a href="{p.url('careers.html')}">Careers</a><a href="{p.url('our-cause.html')}">Our Cause</a>
    <a class="btn btn--gold" href="{p.url('contact.html')}">Contact Us</a>
  </div>
</header>'''


def footer_html(p):
    locs = ''.join(f'<a class="loc" href="{p.url("contact.html")}"><small>{"United States" if r == "United States" else "International"}</small>{esc(c)}</a>' for r, c, _ in OFFICES)
    return f'''<footer class="footer">
  <div class="wrap">
    <div class="footer__top">
      <div class="footer__brand">
        <img src="{p.img(LOGO_WHITE)}" alt="Mark Kamin &amp; Associates — celebrating 40 years of creating excellence" width="230" height="77" loading="lazy">
        <p>Since 1983, Mark Kamin &amp; Associates has been on the forefront of organizational transformation providing a unique methodology for creating high performing cultures and training business people to be extraordinarily successful.</p>
      </div>
      <div><h4>Our offices</h4><div class="locs">{locs}</div></div>
    </div>
    <div class="footer__mid">
      <div><h4>Corporate Headquarters</h4><ul><li>Houston, TX, United States</li><li><a href="https://goo.gl/maps/MKtifxJ54mxf6KyU9" target="_blank" rel="noopener">Our Offices</a></li></ul>
        <div class="footer__social"><a href="https://www.linkedin.com/company/mark-kamin-&amp;-associates/" target="_blank" rel="noopener" aria-label="Mark Kamin &amp; Associates on LinkedIn">{I['linkedin']}</a></div></div>
      <div><h4>Contact</h4><ul><li><a href="tel:+17139743992">713.974.3992</a></li><li><a href="mailto:office@mka-world.com">office@mka-world.com</a></li><li><a href="{p.url('contact.html')}">Contact form</a></li><li><a href="{p.url('careers.html')}">Career Opportunities</a></li></ul></div>
      <div class="footer__box"><h4>Free Webinar Schedules and Registration</h4><p>We offer free webinars on topics including culture, communication, leadership, productivity, and more.</p><a class="btn btn--gold btn--sm" href="{p.url('schedule.html')}">View Schedule {I['arrow']}</a></div>
    </div>
    <div class="footer__bottom"><span>© 2017-2026 Mark Kamin &amp; Associates. All Rights Reserved</span>
      <nav aria-label="Legal"><a href="{p.url('privacy-policy.html')}">Privacy Policy</a><a href="{p.url('terms-of-use.html')}">Terms of Use</a><a href="https://www.essentialit.com/" target="_blank" rel="noopener">Powered By Essential IT</a></nav></div>
  </div>
</footer>
<button class="totop" type="button" aria-label="Back to top">{I['up']}</button>'''


def layout(p, title, desc, body_html, active=None, intro=False):
    intro_html = ''
    if intro:
        intro_html = f'''<div class="intro" aria-hidden="true"><div class="intro__glow"></div><div class="intro__mark">{DIAMOND}
<div class="intro__word"><span style="animation-delay:.55s">Mark</span><span style="animation-delay:.65s">Kamin</span><span style="animation-delay:.75s">&amp;</span><span style="animation-delay:.85s">Associates</span></div>
<div class="intro__line"><i></i></div><div class="intro__tag">Creating excellence since 1983</div></div></div>'''
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc or '')}">
<meta name="theme-color" content="#1A1739">
<link rel="icon" href="{p.img('assets/img/2022_05_mka-symbol.svg')}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Mulish:wght@500;600;700;800;900&amp;family=Noto+Sans:wght@400;500;600&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="{p.pre}assets/css/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{intro_html}
{nav_html(p, active)}
<main id="main">
{body_html}
</main>
{footer_html(p)}
<script src="{p.pre}assets/js/site.js"></script>
</body>
</html>
'''


def cssimg(path):
    """Image path for use inside CSS custom properties, which resolve relative to site.css."""
    return '../img/' + os.path.basename(path)


def page_hero(p, title, crumbs, lead=None, chips=None, img=None):
    cr = ''.join(f'<a href="{p.url(h)}">{esc(t)}</a><span aria-hidden="true">/</span>' for t, h in crumbs)
    style = f' style="--phero-img:url(\'{cssimg(img)}\')"' if img else ''
    ch = ''
    if chips:
        ch = '<div class="phero__meta" data-hero=".35">' + ''.join(chips) + '</div>'
    ld = f'<p class="phero__lead" data-hero=".25">{lead}</p>' if lead else ''
    return f'''<section class="phero{' phero--img' if img else ''}"{style}>
  <div class="wrap">
    <nav class="phero__crumbs" aria-label="Breadcrumb" data-hero="0">{cr}<span>{esc(title) if len(title) < 60 else ''}</span></nav>
    <h1 data-split>{esc(title)}</h1>{ld}{ch}
  </div>
</section>'''

# inner page heroes reuse the home-hero entrance animation but not its layout; strip conflicting bits
PH_FIX = ''


def cta_band(p, title='Start a conversation', text='Contact us to start a conversation about which programs or services are a match for your commitments.'):
    return f'''<section class="section section--tight"><div class="wrap"><div class="cta-band" data-reveal>
  <div><span class="eyebrow">Work with us</span><h2>{esc(title)}</h2><p>{esc(text)}</p></div>
  <div style="display:flex;gap:12px;flex-wrap:wrap"><a class="btn btn--royal" href="{p.url('contact.html')}">Contact Us {I['arrow']}</a><a class="btn btn--outline" href="{p.url('schedule.html')}">View Schedule</a></div>
</div></div></section>'''


def render_blocks(p, bl):
    out = []
    for b in bl:
        t = b['t']
        if t == 'heading':
            if b['text'].strip().upper() in ('SHARE:', 'SHARE'):
                continue
            tag = b['tag'] if b['tag'] in ('h2', 'h3', 'h4') else 'h3'
            txt = esc(b['text'])
            if b['href']:
                txt = f'<a href="{esc(p.url(b["href"]))}">{txt}</a>'
            out.append(f'<{tag}>{txt}</{tag}>')
        elif t == 'text':
            out.append(p.fix_html(b['html']))
        elif t == 'image':
            img = f'<img src="{esc(p.img(b["src"]))}" alt="{esc(b["alt"])}" loading="lazy">'
            if b['href'] and b['href'] != '#':
                img = f'<a href="{esc(p.url(b["href"]))}">{img}</a>'
            cap = f'<figcaption>{esc(b["caption"])}</figcaption>' if b.get('caption') else ''
            out.append(f'<figure>{img}{cap}</figure>')
        elif t == 'button':
            href = b['href'] or '#'
            ext = href.startswith('http') and not route(href)
            icon = I['download'] if 'download' in b['text'].lower() or href.endswith('.pdf') else I['arrow']
            out.append(f'<p><a class="btn btn--royal" href="{esc(p.url(href))}"{" target=\"_blank\" rel=\"noopener\"" if ext else ""}>{esc(titlecase(b["text"]))} {icon}</a></p>')
        elif t == 'list':
            out.append('<ul>' + ''.join(f'<li>{"<a href=\"" + esc(p.url(i["href"])) + "\">" + esc(i["text"]) + "</a>" if i["href"] else esc(i["text"])}</li>' for i in b['items']) + '</ul>')
        elif t == 'iconbox':
            out.append(f'<h3>{esc(b["title"])}</h3>{p.fix_html(b["html"])}')
        elif t == 'accordion':
            for it in b['items']:
                out.append(f'<h2>{esc(it["title"])}</h2>{p.fix_html(it["html"])}')
        elif t == 'cta':
            out.append(f'<h3>{esc(b["title"])}</h3>{p.fix_html(b["html"])}')
            if b.get('href'):
                out.append(f'<p><a class="btn btn--royal" href="{esc(p.url(b["href"]))}">{esc(titlecase(b["button"] or "Learn more"))} {I["arrow"]}</a></p>')
        elif t == 'raw':
            if b.get('html'):
                out.append(p.fix_html(b['html']))
    return '\n'.join(out)


PAGES = {}


def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(content)
    PAGES[path] = True

# ------------------------------------------------------------------ HOME


def build_home():
    p = Page('index.html')
    secs = home['sections']
    bl = blocks(home)
    counters = [b for b in bl if b['t'] == 'counter']
    testis = next(b for b in bl if b['t'] == 'testimonials')['items']
    who_html = next(b['html'] for b in secs[8] if b['t'] == 'text')
    award_txt = next(b['html'] for b in secs[2] if b['t'] == 'text')
    deliver = []
    s4 = secs[4]
    for i, b in enumerate(s4):
        if b['t'] == 'heading' and i > 0:
            deliver.append({'title': b['text'], 'text': plain(s4[i + 1]['html']), 'href': s4[i + 2]['href']})
    res = []
    s7 = secs[7]
    for i, b in enumerate(s7):
        if b['t'] == 'heading' and i > 0:
            res.append({'title': b['text'], 'text': plain(s7[i + 1]['html']), 'btn': s7[i + 2]['text'], 'href': s7[i + 2]['href']})

    # logos for marquee + film
    logos = [it for ind in INDUSTRIES for it in ind['items'] if it['slug']]
    marquee_items = ''.join(f'<a href="{p.url("client-references/" + it["slug"] + ".html")}" aria-label="{esc(it["name"])} reference"><img src="{esc(p.img(it["logo"]))}" alt="{esc(it["name"])}" loading="lazy"></a>' for it in logos)

    faces = TEAM
    # ---- brand film scenes (copy taken from the existing site)
    def caps(*a):
        return esc(json.dumps(list(a)))
    grid_faces = (faces * 2)[:18]
    grid = ''.join(f'<div style="background-image:url(\'{p.img(f["img"])}\')"></div>' for f in grid_faces)
    film_logos = ''.join(f'<div><img src="{esc(p.img(it["logo"]))}" alt=""></div>' for it in [l for l in logos if l['name'] in ('IBM', 'ConocoPhillips', 'Goodyear Tire and Rubber Company', 'Wells Fargo Home Mortgage', 'New York Life', 'Baltimore Orioles', 'Houston Police Department', 'Roche Laboratories', 'Lucent Technologies', 'PetroChina', 'Pacific Northwest National Laboratory', 'Ashley Furniture Homestore')][:12])
    stat_scenes = ''
    for c in counters:
        stat_scenes += f'''<div class="scene" data-dur="2600" data-caps="[]"><div class="scene__bg" style="background-image:url('{p.img(IMG_BURST)}')"></div><div class="scene__shade"></div>
        <div class="scene__stat"><b data-to="{esc(c['to'])}" data-prefix="{esc(c['prefix'])}" data-suffix="{esc(c['suffix'])}">{esc(c['prefix'])}0{esc(c['suffix'])}</b><small>{esc(c['title'])}</small></div></div>'''
    cities = [c.split(' – ')[-1] for _, c, _ in OFFICES]
    film = f'''<div class="film" aria-label="Mark Kamin &amp; Associates brand film">
  <div class="film__frame">
    <div class="scene scene--mono" data-dur="3400" data-caps="{caps('Since 1983', 'Mark Kamin & Associates')}"><div class="scene__bg" style="background-image:url('{p.img(IMG_MOUNTAIN)}')"></div><div class="scene__shade"></div></div>
    <div class="scene" data-dur="4400" data-caps="{caps('has been on the forefront', 'of organizational transformation')}"><div class="scene__bg" style="background-image:url('{p.img(IMG_MOUNTAIN)}')"></div><div class="scene__shade"></div></div>
    <div class="scene" data-dur="4600" data-caps="{caps('creating high performing cultures', 'and training business people', 'to be extraordinarily successful')}"><div class="scene__grid">{grid}</div><div class="scene__shade"></div></div>
    <div class="scene" data-dur="3800" data-caps="{caps('Leadership is not what you know,', 'but who you are.')}"><div class="scene__bg" style="background-image:url('{p.img(IMG_SWIRL)}');filter:sepia(.3) hue-rotate(180deg) saturate(1.6) brightness(.55)"></div><div class="scene__shade"></div></div>
    {stat_scenes}
    <div class="scene" data-dur="3600" data-caps="[]"><div class="scene__logos">{film_logos}</div></div>
    <div class="scene" data-dur="4200" data-caps="{caps(*[' · '.join(cities[i:i + 3]) for i in range(0, len(cities), 3)])}"><div class="scene__bg" style="background-image:url('{p.img(IMG_MAP)}')"></div><div class="scene__shade"></div></div>
    <div class="scene scene--wash" data-dur="4200" data-caps="[]"><div class="scene__end"><img src="{p.img(LOGO_WHITE)}" alt=""><p>Create extraordinary results</p></div></div>
    <img class="film__brand" src="{p.img('assets/img/2022_05_mka-symbol.svg')}" alt="" aria-hidden="true">
    <div class="film__caption" aria-live="off"></div>
    <button class="film__big" type="button" aria-label="Replay brand film">{I['play']}</button>
    <div class="film__controls">
      <button class="film__btn" type="button" data-film-toggle aria-label="Play brand film">{I['play']}</button>
      <div class="film__bar" role="presentation"><i></i></div>
      <span class="film__time">0:00</span>
    </div>
  </div>
</div>'''

    stat_icons = [I['chart'], I['gem'], I['coins'], I['users']]
    stats = ''.join(f'''<div class="stat"><div class="stat__icon">{stat_icons[i % 4]}</div><div class="stat__num" data-to="{esc(c['to'])}" data-prefix="{esc(c['prefix'])}" data-suffix="{esc(c['suffix'])}">{esc(c['prefix'])}{esc(c['to'])}{esc(c['suffix'])}</div><div class="stat__label">{esc(c['title'])}</div></div>''' for i, c in enumerate(counters))

    cap_icons = [I['person'], I['lead'], I['team']]
    caps_html = ''.join(f'''<a class="cap" href="{p.url(d['href'])}" data-reveal data-delay="{i * 0.12}"><span class="cap__num">0{i + 1}</span><div class="cap__icon">{cap_icons[i]}</div><h3>{esc(d['title'])}</h3><p>{esc(d['text'])}</p><span class="link-arrow">Learn More {I['arrow']}</span></a>''' for i, d in enumerate(deliver))

    slides = ''.join(f'''<div class="slide"><figure class="quote"><div class="quote__body"><div class="quote__mark">{I['quote']}</div><blockquote>{esc(t['quote'])}</blockquote><cite><b>{esc(t['name'])}</b><span>{esc(t['title'])}</span></cite></div><div class="quote__logo">{f'<img src="{esc(p.img(t["img"]))}" alt="" loading="lazy">' if t['img'] else ''}</div></figure></div>''' for t in testis)

    res_icons = [I['screen'], I['calendar'], I['book']]
    rcards = ''.join(f'''<a class="rcard" href="{p.url(r['href'])}" data-reveal data-delay="{i * 0.1}"><div class="rcard__icon">{res_icons[i]}</div><div><h3>{esc(r['title'])}</h3><p>{esc(r['text'])}</p></div>{I['arrow']}</a>''' for i, r in enumerate(res))
    post_imgs = [x['img'] for x in POSTS if x['img']][:5]
    mosaic = ''.join(f'<div style="background-image:url(\'{p.img(u)}\')"></div>' for u in post_imgs)

    faces_html = ''.join(f'''<a class="face" href="{p.url('team/' + f['slug'] + '.html')}" data-reveal="zoom" data-delay="{(i % 8) * 0.05:.2f}"><img src="{esc(p.img(f['img']))}" alt="{esc(f['name'])}" loading="lazy"><span>{esc(f['name'])}</span></a>''' for i, f in enumerate(faces))
    pins = ''.join(f'<span class="chip">{I["pin"].replace("<svg", "<svg width=12 height=12")} {esc(c)}</span>' for _, c, _ in OFFICES)

    body = f'''
<section class="hero">
  <div class="hero__aurora" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="hero__facets" aria-hidden="true"></div>
  <div class="hero__content">
    <div class="hero__eyebrow" data-hero=".05">Leadership Training &amp; Development</div>
    <h1 data-split>Create <em>Extraordinary</em> Results</h1>
    <p class="hero__sub" data-hero=".55">Mark Kamin &amp; Associates offers an executive leadership development program for transforming people and organizations to perform at the highest level of excellence.</p>
    <div class="hero__actions" data-hero=".7"><a class="btn btn--gold" href="{p.url('services.html')}">Our Services {I['arrow']}</a><a class="btn btn--ghost" href="{p.url('about.html')}">About Us</a></div>
  </div>
  {film}
</section>

<section class="logos" aria-label="Some of our clients">
  <div class="logos__label">Fortune 500 companies, mid-market entrepreneurial organizations, government &amp; non-profits</div>
  <div class="marquee">{marquee_items}{marquee_items.replace('<a ', '<a aria-hidden="true" tabindex="-1" ')}</div>
</section>

<section class="section">
  <div class="wrap">
    <div class="award" style="--award-img:url('{cssimg(IMG_MOUNTAIN)}')" data-reveal>
      <div class="award__body">
        <span class="eyebrow" style="color:var(--gold)">Inc. Magazine Power Partner Awards</span>
        <h2>Two-Time Inc. Power Partners: <em>2025 &amp; 2026</em></h2>
        <p>Recognized by Inc. Magazine two years running for delivering transformative results as a trusted partner in organizational growth.</p>
        <a class="btn btn--gold" href="{p.url('press-release.html')}">Read More {I['arrow']}</a>
        <div class="award__more"><strong>MKA Named to the 2025 Inc. Magazine Power Partner Awards.</strong> Recognized by Inc. Magazine for delivering transformative results and being a trusted partner in organizational growth. {plain(award_txt)}</div>
      </div>
      <div class="award__badge"><div class="badge"><div><b>2×</b><span>Inc. Power</span><span style="margin-top:2px">Partner</span></div></div></div>
    </div>
  </div>
</section>

<section class="section section--soft">
  <div class="wrap">
    <div class="section-head" data-reveal><div><span class="eyebrow">Our impact</span><h2 class="h-xl">Create Extraordinary Results</h2></div><a class="btn btn--royal" href="{p.url('services.html')}">Increase Your Results {I['arrow']}</a></div>
    <div class="stats" data-reveal>{stats}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head" data-reveal><div><span class="eyebrow">What we do</span><h2 class="h-xl">We Deliver</h2><p class="lead">Breakthrough results in Leadership Development, Individual Performance, and Team Performance &amp; Culture.</p></div><a class="link-arrow" href="{p.url('services.html')}">View all services {I['arrow']}</a></div>
    <div class="grid grid-3">{caps_html}</div>
  </div>
</section>

<section class="section section--soft">
  <div class="wrap">
    <div class="section-head" data-reveal><div><span class="eyebrow">Testimonials</span><h2 class="h-xl">What Our Clients Say</h2></div><a class="link-arrow" href="{p.url('client-references.html')}">Read client references {I['arrow']}</a></div>
    <div class="slider" data-reveal>
      <div style="overflow:hidden;border-radius:32px"><div class="slider__track">{slides}</div></div>
      <div class="slider__nav"><button class="slider__arrow" type="button" data-prev aria-label="Previous testimonial">{I['left']}</button><div class="slider__dots"></div><button class="slider__arrow" type="button" data-next aria-label="Next testimonial">{I['arrow']}</button></div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap insights">
    <div class="mosaic" data-reveal="zoom">{mosaic}</div>
    <div>
      <span class="eyebrow" data-reveal>Resources</span>
      <h2 class="h-xl" data-reveal>Webinars, courses &amp; insights</h2>
      <div class="rcards">{rcards}</div>
    </div>
  </div>
</section>

<section class="section section--soft">
  <div class="wrap who">
    <div class="who__text" data-reveal>
      <span class="eyebrow">Who we are</span>
      <h2 class="h-xl">Who We Are</h2>
      {p.fix_html(who_html)}
      <div class="who__actions"><a class="btn btn--royal" href="{p.url('about.html')}">About Us {I['arrow']}</a><a class="btn btn--outline" href="{p.url('team.html')}">Meet Our Team</a></div>
    </div>
    <div class="faces">{faces_html}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="globe" style="--globe-img:url('{cssimg(IMG_MAP)}')" data-reveal>
      <div><span class="eyebrow">Offices in the United States &amp; England</span>
        <h2>The MKA <em>Global Team</em></h2>
        <div class="pins">{pins}</div>
        <a class="btn btn--gold" href="{p.url('team.html')}">Meet Our Team {I['arrow']}</a></div>
    </div>
  </div>
</section>
{cta_band(p)}
'''
    write('index.html', layout(p, home['title'], home['description'], body, 'home', intro=True))

# ------------------------------------------------------------------ ABOUT


def build_about():
    p = Page('about.html')
    d = load('about-us')
    accs = [b for b in d['sections'][1] if b['t'] == 'accordion']
    items = max(accs, key=lambda a: len(a['items']))['items']
    # prefer the longer copy of each section
    best = {}
    for a in accs:
        for it in a['items']:
            if len(it['html']) > len(best.get(it['title'], '')):
                best[it['title']] = it['html']
    ids = [re.sub(r'[^a-z0-9]+', '-', it['title'].lower()).strip('-') for it in items]
    navl = ''.join(f'<a href="#{ids[i]}"><span>0{i + 1}</span>{esc(it["title"])}</a>' for i, it in enumerate(items))
    blocks_html = ''.join(f'<section class="story__block" id="{ids[i]}" data-reveal><span class="eyebrow">0{i + 1}</span><h2>{esc(it["title"])}</h2><div class="prose">{p.fix_html(best[it["title"]])}</div>' + (f'<p><a class="btn btn--royal" href="{p.url("careers.html")}">Career Opportunities {I["arrow"]}</a></p>' if 'Career' in it['title'] else '') + '</section>' for i, it in enumerate(items))
    body = page_hero(p, 'About Us', [('Home', 'index.html')], 'Since 1983, Mark Kamin &amp; Associates has been on the forefront of organizational transformation.', img=IMG_MOUNTAIN) + f'''
<section class="section"><div class="wrap story"><nav class="story__nav" aria-label="On this page">{navl}</nav><div>{blocks_html}</div></div></section>
<section class="section section--soft"><div class="wrap"><div class="cta-band" data-reveal><div><span class="eyebrow">Join Our Team</span><h2>Join Our Team</h2><p>{esc(next(b for b in d['sections'][1] if b['t'] == 'cta')['html'])}</p></div><a class="btn btn--royal" href="{p.url('careers.html')}">Career Opportunities {I['arrow']}</a></div></div></section>'''
    write('about.html', layout(p, d['title'], d['description'], body, 'about'))

# ------------------------------------------------------------------ SERVICES


def build_services():
    p = Page('services.html')
    intro = ''.join(f'<p>{esc(t)}</p>' for t in services_intro)
    cats = ''
    for n, c in enumerate(CATS):
        cards = ''
        for i, it in enumerate(c['items']):
            extra = ''.join(f'<a class="link-arrow" href="{p.url(b["href"])}">{esc(titlecase(b["text"]))} {I["calendar"]}</a>' for b in it['extra'])
            href = p.url("services/" + it["slug"] + ".html")
            cards += f'<div class="prog" data-reveal data-delay="{(i % 3) * 0.08}"><h3><a href="{href}">{esc(it["title"])}</a></h3><p>{esc(it["summary"])}</p><div class="prog__foot"><a class="link-arrow" href="{href}">Learn More {I["arrow"]}</a>{extra}</div></div>'
        cats += f'<div class="cat" id="{c["key"]}"><div class="cat__head" data-reveal><span class="cat__num">0{n + 1}</span><h2>{esc(c["title"])}</h2></div><div class="grid grid-3">{cards}</div></div>'
    jump = ''.join(f'<a href="#{c["key"]}">{esc(c["title"])}</a>' for c in CATS)
    body = page_hero(p, 'Services', [('Home', 'index.html')], esc(services_intro[0]) if services_intro else None, img=IMG_BURST) + f'''
<section class="section"><div class="wrap">
  <div class="layout layout--narrow" style="margin-bottom:50px"><div class="prose" data-reveal>{''.join(f'<p>{esc(t)}</p>' for t in services_intro[1:])}</div></div>
  <div class="jump" data-reveal>{jump}</div>
  {cats}
</div></section>{cta_band(p)}'''
    write('services.html', layout(p, services_d['title'], services_d['description'], body, 'services'))

    all_slugs = [it['slug'] for c in CATS for it in c['items']] + EXTRA_SERVICE
    for slug in all_slugs:
        d = load('services__' + slug)
        if not d:
            print('missing service', slug); continue
        sp = Page(f'services/{slug}.html')
        bl = blocks(d)
        title = bl[0]['text'] if bl[0]['t'] == 'heading' else d['title']
        content = render_blocks(sp, bl[1:])
        cat = SERVICE_INDEX.get(slug, (None, None))[0]
        aside_lists = ''
        for c in CATS:
            lis = ''.join(f'<li><a href="{sp.url("services/" + it["slug"] + ".html")}"{" aria-current=\"page\"" if it["slug"] == slug else ""}>{esc(it["title"])} {I["arrow"].replace("<svg", "<svg width=14 height=14")}</a></li>' for it in c['items'])
            aside_lists += f'<div class="aside__card"><h4>{esc(c["title"])}</h4><ul>{lis}</ul></div>' if c is cat else ''
        if not aside_lists:
            aside_lists = '<div class="aside__card"><h4>Our programs</h4><ul>' + ''.join(f'<li><a href="{sp.url("services/" + it["slug"] + ".html")}">{esc(it["title"])}</a></li>' for c in CATS for it in c['items']) + '</ul></div>'
        extras = ''.join(f'<a class="btn btn--gold btn--sm" href="{sp.url(b["href"])}">{esc(titlecase(b["text"]))}</a> ' for b in (SERVICE_INDEX.get(slug, (None, {'extra': []}))[1]['extra']))
        chips = [f'<span class="chip">{esc(cat["title"])}</span>'] if cat else []
        body = page_hero(sp, titlecase(title), [('Home', 'index.html'), ('Services', 'services.html')], None, chips) + f'''
<section class="section"><div class="wrap layout">
  <article class="prose" data-reveal>{content}</article>
  <aside class="aside">
    <div class="aside__cta"><h4>Start a conversation</h4><p>Contact us to start a conversation about which programs or services are a match for your commitments.</p><a class="btn btn--gold btn--sm" href="{sp.url('contact.html')}">Contact Us {I['arrow']}</a> {extras}</div>
    {aside_lists}
  </aside>
</div></section>'''
        write(f'services/{slug}.html', layout(sp, d['title'], d['description'], body, 'services'))

# ------------------------------------------------------------------ TEAM


def build_team():
    p = Page('team.html')
    cards = ''.join(f'''<a class="person" href="{p.url('team/' + t['slug'] + '.html')}" data-reveal data-delay="{(i % 4) * 0.07:.2f}"><div class="person__img"><img src="{esc(p.img(t['img']))}" alt="{esc(t['name'])}" loading="lazy"></div><h3>{esc(t['name'])}</h3><p>{esc(t['role'])}</p><span class="loc-tag">{I['pin']} {esc(t['loc'])}</span></a>''' for i, t in enumerate(TEAM))
    cta = load('our-team')['sections'][-1][0]
    body = page_hero(p, 'Our Team', [('Home', 'index.html')], esc(team_intro), img=IMG_MAP) + f'''
<section class="section"><div class="wrap"><div class="team-grid">{cards}</div></div></section>
<section class="section section--soft"><div class="wrap"><div class="cta-band" data-reveal><div><span class="eyebrow">Careers</span><h2>{esc(cta['title'])}</h2><p>{esc(plain(cta['html']))}</p></div><a class="btn btn--royal" href="{p.url('careers.html')}">Career Opportunities {I['arrow']}</a></div></div></section>'''
    write('team.html', layout(p, team_d['title'], team_d['description'], body, 'team'))

    for f in sorted(glob.glob(os.path.join(JSON_DIR, 'our-team__*.json'))):
        slug = os.path.basename(f)[len('our-team__'):-5]
        d = json.load(open(f))
        sp = Page(f'team/{slug}.html')
        bl = blocks(d)
        name = bl[0]['text']
        img = next((b['src'] for b in bl if b['t'] == 'image'), None)
        role = next((b['text'] for b in bl if b['t'] == 'heading' and b['tag'] == 'div'), '')
        content = render_blocks(sp, [b for b in bl[1:] if b['t'] not in ('image',) and not (b['t'] == 'heading' and b['tag'] == 'div' and b['text'] == role)])
        t = TEAM_BY_SLUG.get(slug)
        chips = [f'<span class="chip chip--gold">{esc(role)}</span>'] if role else []
        if t:
            chips.append(f'<span class="chip">{esc(t["loc"])}</span>')
        others = [x for x in TEAM if x['slug'] != slug][:4]
        more = ''.join(f'''<a class="person" href="{sp.url('team/' + x['slug'] + '.html')}" data-reveal><div class="person__img"><img src="{esc(sp.img(x['img']))}" alt="{esc(x['name'])}" loading="lazy"></div><h3>{esc(x['name'])}</h3><p>{esc(x['role'])}</p></a>''' for x in others)
        body = page_hero(sp, name, [('Home', 'index.html'), ('Team', 'team.html')], None, chips) + f'''
<section class="section"><div class="wrap profile">
  <div class="profile__img" data-reveal="zoom">{f'<img src="{esc(sp.img(img))}" alt="{esc(name)}">' if img else ''}</div>
  <article class="prose" data-reveal>{content}<p style="margin-top:2em"><a class="btn btn--royal" href="{sp.url('contact.html')}">Contact Us {I['arrow']}</a></p></article>
</div></section>
<section class="section section--soft"><div class="wrap"><div class="section-head"><div><span class="eyebrow">Our team</span><h2 class="h-lg">Meet more of the team</h2></div><a class="link-arrow" href="{sp.url('team.html')}">View all {I['arrow']}</a></div><div class="team-grid">{more}</div></div></section>'''
        write(f'team/{slug}.html', layout(sp, d['title'], d['description'], body, 'team'))

# ------------------------------------------------------------------ CLIENT REFERENCES


def build_refs():
    p = Page('client-references.html')
    jump = ''.join(f'<a href="#{re.sub("[^a-z0-9]+", "-", ind["title"].lower())}">{esc(ind["title"])}</a>' for ind in INDUSTRIES)
    secs = ''
    for ind in INDUSTRIES:
        cards = ''
        for it in ind['items']:
            href = p.url('client-references/' + it['slug'] + '.html') if it['slug'] else it['href']
            tgt = '' if it['slug'] else ' target="_blank" rel="noopener"'
            cards += f'<a class="ref" href="{esc(href)}"{tgt} data-reveal="zoom"><div class="ref__logo"><img src="{esc(p.img(it["logo"]))}" alt="{esc(it["name"])}" loading="lazy"></div><div class="ref__name"><span>{esc(it["name"])}</span>{I["arrow"] if it["slug"] else I["doc"]}</div></a>'
        secs += f'<div class="industry" id="{re.sub("[^a-z0-9]+", "-", ind["title"].lower())}"><div class="industry__head" data-reveal><h2>{esc(ind["title"])}</h2><span>{len(ind["items"])} references</span></div><div class="ref-grid">{cards}</div></div>'
    body = page_hero(p, 'Client References', [('Home', 'index.html'), ('Clients', 'case-studies.html')], esc(refs_intro), img=IMG_BURST) + f'''
<section class="section"><div class="wrap"><div class="jump" data-reveal>{jump}</div>{secs}</div></section>{cta_band(p)}'''
    write('client-references.html', layout(p, refs_d['title'], refs_d['description'], body, 'clients'))

    ind_of = {it['slug']: ind['title'] for ind in INDUSTRIES for it in ind['items'] if it['slug']}
    for f in sorted(glob.glob(os.path.join(JSON_DIR, 'client-references__*.json'))):
        slug = os.path.basename(f)[len('client-references__'):-5]
        d = json.load(open(f))
        sp = Page(f'client-references/{slug}.html')
        bl = blocks(d)
        name = bl[0]['text']
        logo = next((b['src'] for b in bl if b['t'] == 'image'), None)
        text = ''.join(sp.fix_html(b['html']) for b in bl if b['t'] == 'text')
        sig = [b['text'] for b in bl[1:] if b['t'] == 'heading']
        rest = render_blocks(sp, [b for b in bl[1:] if b['t'] in ('button', 'list')])
        chips = [f'<span class="chip">{esc(ind_of[slug])}</span>'] if slug in ind_of else []
        body = page_hero(sp, name, [('Home', 'index.html'), ('Client References', 'client-references.html')], None, chips) + f'''
<section class="section"><div class="wrap layout">
  <article class="letter" data-reveal>{f'<img class="letter__logo" src="{esc(sp.img(logo))}" alt="{esc(name)}">' if logo else ''}<div class="prose">{text}{rest}</div>{''.join(f'<div class="letter__sig">{esc(s)}</div>' for s in sig)}</article>
  <aside class="aside"><div class="aside__cta"><h4>See more client references</h4><p>Mark Kamin &amp; Associates works with Fortune 500 Companies, mid-market entrepreneurial organizations, government agencies and non-profits.</p><a class="btn btn--gold btn--sm" href="{sp.url('client-references.html')}">All References {I['arrow']}</a></div>
  <div class="aside__card"><h4>Explore</h4><ul><li><a href="{sp.url('case-studies.html')}">Case Studies</a></li><li><a href="{sp.url('services.html')}">Services</a></li><li><a href="{sp.url('contact.html')}">Contact Us</a></li></ul></div></aside>
</div></section>'''
        write(f'client-references/{slug}.html', layout(sp, d['title'], d['description'], body, 'clients'))

# ------------------------------------------------------------------ CASE STUDIES


def build_cases():
    p = Page('case-studies.html')
    cards = ''
    for i, c in enumerate(CASES):
        href = p.url('case-studies/' + c['slug'] + '.html') if c['slug'] else c['pdf']
        tgt = '' if c['slug'] else ' target="_blank" rel="noopener"'
        label = 'Read case study' if c['slug'] else 'Download PDF'
        cards += f'<a class="post-card" href="{esc(href)}"{tgt} data-reveal data-delay="{(i % 3) * 0.08}"><div class="post-card__img"><img src="{esc(p.img(c["img"]))}" alt="" loading="lazy" style="object-position:top"></div><div class="post-card__body"><div class="post-card__date">Case Study</div><h3>{esc(c["title"])}</h3><p>{esc(c["summary"])}</p><span class="link-arrow">{label} {I["arrow"] if c["slug"] else I["download"]}</span></div></a>'
    body = page_hero(p, 'Case Studies', [('Home', 'index.html'), ('Clients', 'client-references.html')], esc(cs_intro), img=IMG_MOUNTAIN) + f'''
<section class="section"><div class="wrap"><div class="grid grid-3">{cards}</div></div></section>
<section class="section section--soft"><div class="wrap"><div class="cta-band" data-reveal><div><span class="eyebrow">Client References</span><h2>Read what our clients say</h2><p>{esc(refs_intro)}</p></div><a class="btn btn--royal" href="{p.url('client-references.html')}">Client References {I['arrow']}</a></div></div></section>'''
    write('case-studies.html', layout(p, cs_d['title'], cs_d['description'], body, 'clients'))
    for c in CASES:
        if not c['slug']:
            continue
        d = load('case-studies__' + c['slug'])
        sp = Page(f'case-studies/{c["slug"]}.html')
        dl = f'<a class="btn btn--gold btn--sm" href="{esc(c["pdf"])}" target="_blank" rel="noopener">Download {I["download"]}</a>' if c['pdf'] else ''
        body = page_hero(sp, c['title'], [('Home', 'index.html'), ('Case Studies', 'case-studies.html')], None, ['<span class="chip">Case Study</span>']) + f'''
<section class="section"><div class="wrap layout">
  <article class="prose" data-reveal>{f'<img class="content-img" src="{esc(sp.img(c["img"]))}" alt="">' if c['img'] else ''}{sp.fix_html(c['body'])}{share(sp, c['title'])}</article>
  <aside class="aside"><div class="aside__cta"><h4>Download the full case study</h4><p>{esc(c['title'])}</p>{dl}</div>
  <div class="aside__card"><h4>More case studies</h4><ul>{''.join(f'<li><a href="{esc(sp.url("case-studies/" + x["slug"] + ".html") if x["slug"] else x["pdf"])}">{esc(x["title"])}</a></li>' for x in CASES if x is not c)}</ul></div></aside>
</div></section>{cta_band(sp)}'''
        write(f'case-studies/{c["slug"]}.html', layout(sp, d['title'], d['description'], body, 'clients'))


def share(p, title):
    return f'''<div class="share">Share:
<a href="https://www.linkedin.com/sharing/share-offsite/?url=" data-share="linkedin" aria-label="Share on LinkedIn" target="_blank" rel="noopener">{I['linkedin']}</a>
<a href="https://www.facebook.com/sharer/sharer.php?u=" data-share="facebook" aria-label="Share on Facebook" target="_blank" rel="noopener">{I['facebook']}</a>
<a href="https://twitter.com/intent/tweet?url=" data-share="x" aria-label="Share on X" target="_blank" rel="noopener">{I['x']}</a></div>'''

# ------------------------------------------------------------------ BLOG


def build_blog():
    p = Page('blog.html')
    d = load('blog')
    feat = POSTS[0]
    feature = f'<a class="post-card post-card--feature" href="{p.url("blog/" + feat["slug"] + ".html")}" data-reveal><div class="post-card__img"><img src="{esc(p.img(feat["img"]))}" alt=""></div><div class="post-card__body"><div class="post-card__date">Latest · {fmt_date(feat["date"])}</div><h3>{esc(titlecase(feat["title"]))}</h3><p>{esc(excerpt(feat["body"], 260))}</p><span class="link-arrow">Read article {I["arrow"]}</span></div></a>'
    cards = ''.join(f'<a class="post-card" href="{p.url("blog/" + x["slug"] + ".html")}" data-reveal data-delay="{(i % 3) * 0.08}"><div class="post-card__img"><img src="{esc(p.img(x["img"]))}" alt="" loading="lazy"></div><div class="post-card__body"><div class="post-card__date">{fmt_date(x["date"])}</div><h3>{esc(titlecase(x["title"]))}</h3><p>{esc(excerpt(x["body"]))}</p><span class="link-arrow">Read article {I["arrow"]}</span></div></a>' for i, x in enumerate(POSTS[1:]))
    body = page_hero(p, 'The Culture, Performance, & Leadership Blog', [('Home', 'index.html')], 'Articles by our team about the latest topics impacting modern business and the application of our unique methodology to these challenges and opportunities.', img=IMG_BURST) + f'''
<section class="section"><div class="wrap">{feature}<div class="grid grid-3" style="margin-top:28px">{cards}</div></div></section>{cta_band(p)}'''
    write('blog.html', layout(p, d['title'], d['description'], body, 'blog'))
    for i, x in enumerate(POSTS):
        sp = Page(f'blog/{x["slug"]}.html')
        d = load(x['slug'])
        dl = f'<p><a class="btn btn--royal" href="{esc(x["download"])}" target="_blank" rel="noopener">Download {I["download"]}</a></p>' if x['download'] else ''
        rel = [y for y in POSTS if y is not x][:3]
        relc = ''.join(f'<a class="post-card" href="{sp.url("blog/" + y["slug"] + ".html")}" data-reveal><div class="post-card__img"><img src="{esc(sp.img(y["img"]))}" alt="" loading="lazy"></div><div class="post-card__body"><div class="post-card__date">{fmt_date(y["date"])}</div><h3>{esc(titlecase(y["title"]))}</h3><span class="link-arrow">Read article {I["arrow"]}</span></div></a>' for y in rel)
        body = page_hero(sp, titlecase(x['title']), [('Home', 'index.html'), ('Blog', 'blog.html')], None, [f'<span class="chip">{fmt_date(x["date"])}</span>']) + f'''
<section class="section"><div class="wrap layout layout--narrow">
  <article class="prose" data-reveal>{f'<img class="content-img" src="{esc(sp.img(x["img"]))}" alt="">' if x['img'] else ''}{sp.fix_html(x['body'])}{dl}{share(sp, x['title'])}</article>
</div></section>
<section class="section section--soft"><div class="wrap"><div class="section-head"><div><span class="eyebrow">Keep reading</span><h2 class="h-lg">More from the blog</h2></div><a class="link-arrow" href="{sp.url('blog.html')}">All articles {I['arrow']}</a></div><div class="grid grid-3">{relc}</div></div></section>'''
        write(f'blog/{x["slug"]}.html', layout(sp, d['title'], d['description'], body, 'blog'))

# ------------------------------------------------------------------ SCHEDULE


def build_schedule():
    from bs4 import BeautifulSoup
    p = Page('schedule.html')
    d = load('schedule')
    raw = open(os.path.join(RAW_DIR, 'schedule.html'), encoding='utf-8').read()
    soup = BeautifulSoup(raw, 'lxml')
    leaders = [o.get_text(strip=True) for o in soup.select('#event-led-filter option') if o.get_text(strip=True)]
    evs = ''
    for g in soup.select('.event-group'):
        date = g.get('data-date', '')
        m = re.match(r'(\w+), (\w+) (\d+)', date)
        for e in g.select('.single-event'):
            title_el = e.select_one('.title')
            when = title_el.find('div').get_text(' ', strip=True) if title_el.find('div') else ''
            title = title_el.find(string=True, recursive=False).strip()
            desc = Page('schedule.html').fix_html(str(e.select_one('.desc')))
            desc = re.sub(r'^<div[^>]*>|</div>$', '', desc)
            img = e.select_one('.logo img')
            src = img.get('data-src') or img.get('src') if img else None
            act = ''.join(f'<a class="btn btn--royal btn--sm" href="{esc(a["href"])}" target="_blank" rel="noopener">{esc(a.get_text(strip=True))} {I["download"]}</a> ' for a in e.select('.action a'))
            typ = e.get('data-type', '')
            evs += f'''<article class="event" data-type="{esc(typ)}" data-user="{esc(e.get('data-user', ''))}" data-reveal>
  <div class="event__date"><span>{esc(m.group(1) if m else '')}</span><b>{esc(m.group(3) if m else '')}</b><span>{esc(m.group(2) if m else date)}</span></div>
  <div><span class="chip chip--light">{'FREE WEBINAR' if typ == 'Webinar' else 'Online Course'}</span><span class="chip chip--light">{esc(e.select_one('.user').get_text(strip=True))}</span>
    <h3>{esc(title)}</h3><div class="event__when">{esc(when)}</div><div class="prose" style="font-size:.98rem">{desc}</div>{act}</div>
  <div class="event__img">{f'<img src="{esc(p.img(src))}" alt="" loading="lazy">' if src else ''}</div>
</article>'''
    opts = ''.join(f'<option>{esc(l)}</option>' for l in leaders)
    body = page_hero(p, 'Schedule for Online Courses & Free Webinars', [('Home', 'index.html')], 'We offer free webinars on topics including culture, communication, leadership, productivity, and more. Mark Kamin &amp; Associates provides world-class courses on leadership, performance, and productivity.', img=IMG_BURST) + f'''
<section class="section"><div class="wrap">
  <div class="filters" data-filters data-reveal>
    <div class="filters__group"><span class="filters__label">Type</span><div class="seg"><button type="button" data-value="" aria-pressed="true">All</button><button type="button" data-value="Webinar" aria-pressed="false">FREE WEBINAR</button><button type="button" data-value="Course" aria-pressed="false">Online Course</button></div></div>
    <div class="filters__group"><label class="filters__label" for="led">Led by</label><select id="led"><option value="">Anyone</option>{opts}</select></div>
  </div>
  {evs}
  <div class="empty">No events match these filters. <a href="{p.url('contact.html')}">Contact us</a> for upcoming dates.</div>
</div></section>{cta_band(p)}'''
    write('schedule.html', layout(p, d['title'], d['description'], body, 'schedule'))

# ------------------------------------------------------------------ CONTACT


def build_contact():
    p = Page('contact.html')
    body = page_hero(p, 'Contact', [('Home', 'index.html')], 'For information about our programs and coaching, please contact us using the form on this page or reach out to one of our consultants.') + f'''
<section class="section"><div class="wrap contact">
  <div>
    <div class="hq" data-reveal><span class="eyebrow">Corporate Headquarters</span><h2>Mark Kamin &amp; Associates</h2>
      <div class="hq__row">{I['pin']}<div>4544 Post Oak Place Dr, STE 258<br>Houston, TX 77027</div></div>
      <div class="hq__row">{I['phone']}<a href="tel:+17139743992">713.974.3992</a></div>
      <div class="hq__row">{I['mail']}<a href="mailto:office@mka-world.com">office@mka-world.com</a></div>
    </div>
    <h2 class="h-lg" data-reveal>Offices – United States</h2>
    <div class="offices">{offices_html(p, 'United States')}</div>
    <h2 class="h-lg" style="margin-top:40px" data-reveal>Offices – International</h2>
    <div class="offices">{offices_html(p, 'International')}</div>
  </div>
  <div>
    <form class="form" data-contact-form data-reveal>
      <h2>Send us a message</h2>
      <div class="prose" style="font-size:.95rem">{p.fix_html(contact_note)}</div>
      <div class="form__row"><div class="field"><label for="first">First name <i>(Required)</i></label><input id="first" name="first" autocomplete="given-name" required></div><div class="field"><label for="last">Last name <i>(Required)</i></label><input id="last" name="last" autocomplete="family-name" required></div></div>
      <div class="field"><label for="email">Email Address <i>(Required)</i></label><input id="email" name="email" type="email" autocomplete="email" required></div>
      <div class="form__row"><div class="field"><label for="phone">Phone Number</label><input id="phone" name="phone" type="tel" autocomplete="tel"></div><div class="field"><label for="company">Company Name</label><input id="company" name="company" autocomplete="organization"></div></div>
      <div class="field"><label for="industry">Industry</label><input id="industry" name="industry"></div>
      <div class="field"><label for="message">Message <i>(Required)</i></label><textarea id="message" name="message" required></textarea></div>
      <button class="btn btn--royal" type="submit">Submit {I['arrow']}</button>
      <p class="form__note">Submitting opens an email to office@mka-world.com with your message. Connect this form to the site's form handler when going live.</p>
    </form>
  </div>
</div></section>'''
    write('contact.html', layout(p, contact_d['title'], contact_d['description'], body, 'contact'))


def offices_html(p, region):
    out = ''
    for r, c, names in OFFICES:
        if r != region:
            continue
        ppl = ''.join((f'<a href="{p.url("team/" + person_slug(n) + ".html")}">{esc(n)}</a>' if person_slug(n) else f'<span>{esc(n)}</span>') for n in names)
        out += f'<div class="office" data-reveal><h3>{I["pin"]} {esc(c)}</h3>{ppl}</div>'
    return out

# ------------------------------------------------------------------ SIMPLE PAGES


def build_simple(name, path, active=None, img=None, lead=None):
    d = load(name)
    p = Page(path)
    bl = blocks(d)
    title = bl[0]['text']
    body_bl = bl[1:]
    content = render_blocks(p, body_bl)
    body = page_hero(p, titlecase(title), [('Home', 'index.html')], lead, img=img) + f'''
<section class="section"><div class="wrap layout layout--narrow"><article class="prose" data-reveal>{content}</article></div></section>{cta_band(p)}'''
    write(path, layout(p, d['title'], d['description'], body, active))


def build_cause():
    d = load('our-cause')
    p = Page('our-cause.html')
    bl = blocks(d)
    msg = bl[1]['text']
    btn = next(b for b in bl if b['t'] == 'button')
    body = page_hero(p, 'Our Cause', [('Home', 'index.html')], None) + f'''
<section class="section"><div class="wrap"><div class="cause" data-reveal>
  <div class="cause__body"><span class="eyebrow">Our Cause</span><h2>{esc(msg)}</h2><p><a class="btn btn--royal" href="{esc(btn['href'])}" target="_blank" rel="noopener">{esc(titlecase(btn['text'].title()))} {I['arrow']}</a></p></div><div></div>
</div></div></section>'''
    write('our-cause.html', layout(p, d['title'], d['description'], body, 'cause'))


build_home()
build_about()
build_services()
build_team()
build_refs()
build_cases()
build_blog()
build_schedule()
build_contact()
build_cause()
build_simple('careers', 'careers.html', 'careers', IMG_MOUNTAIN)
build_simple('press-release', 'press-release.html', None, IMG_MOUNTAIN)
build_simple('privacy-policy', 'privacy-policy.html')
build_simple('terms-of-use', 'terms-of-use.html')
print(len(PAGES), 'pages written')
