"""Extract ordered content blocks from downloaded MKA Elementor pages into JSON."""
import json, os, re, sys
from bs4 import BeautifulSoup, NavigableString

RAW, OUT = sys.argv[1], sys.argv[2]
KEEP_TAGS = {'p','br','strong','b','em','i','u','a','ul','ol','li','h2','h3','h4','h5','h6','blockquote','span','sup','sub'}

def clean_html(el):
    """Return simplified inner HTML keeping basic formatting only."""
    el = BeautifulSoup(str(el), 'lxml')
    for t in el(['script','style','noscript','iframe','form','svg','img']):
        t.decompose()
    for t in el.find_all(True):
        if t.name in ('html','body'):
            continue
        if t.name not in KEEP_TAGS:
            t.unwrap(); continue
        attrs = {}
        if t.name == 'a' and t.get('href'):
            attrs['href'] = t['href']
        t.attrs = attrs
        if t.name == 'span':
            t.unwrap()
    body = el.body or el
    h = ''.join(str(c) for c in body.contents).strip()
    h = re.sub(r'(<p>\s*(&nbsp;|\xa0)?\s*</p>)', '', h)
    return h

def txt(el):
    return re.sub(r'\s+', ' ', el.get_text(' ', strip=True)).strip() if el else ''

def img_src(img):
    if not img: return None
    for k in ('data-src','src'):
        v = img.get(k)
        if v and not v.startswith('data:'):
            return v
    ss = img.get('srcset') or img.get('data-srcset')
    if ss: return ss.split(',')[-1].strip().split(' ')[0]
    return None

def widget_block(w):
    wt = w.get('data-widget_type','').split('.')[0]
    c = w.select_one('.elementor-widget-container') or w
    if wt == 'heading':
        h = c.find(re.compile('^h[1-6]$|^p$|^div$|^span$'))
        a = c.find('a')
        t = txt(c)
        if not t: return None
        return {'t':'heading','tag':(h.name if h else 'h2'),'text':t,'href':a['href'] if a and a.get('href') else None}
    if wt in ('text-editor','theme-post-content'):
        h = clean_html(c)
        return {'t':'text','html':h} if txt(c) else None
    if wt in ('image','theme-post-featured-image'):
        img = c.find('img'); a = c.find('a')
        s = img_src(img)
        if not s: return None
        cap = c.find('figcaption')
        return {'t':'image','src':s,'alt':img.get('alt',''),'href':a['href'] if a and a.get('href') else None,'caption':txt(cap) or None}
    if wt == 'button':
        a = c.find('a') or c.find('button')
        t = txt(c)
        if not t: return None
        return {'t':'button','text':t,'href':a.get('href') if a else None}
    if wt == 'icon-list':
        items=[]
        for li in c.select('li'):
            a=li.find('a'); items.append({'text':txt(li),'href':a['href'] if a and a.get('href') else None})
        items=[i for i in items if i['text']]
        return {'t':'list','items':items} if items else None
    if wt == 'icon-box':
        return {'t':'iconbox','title':txt(c.select_one('.elementor-icon-box-title')),'html':clean_html(c.select_one('.elementor-icon-box-description') or '')}
    if wt == 'call-to-action':
        bg = c.select_one('.elementor-cta__bg')
        m = re.search(r'url\(["\']?([^"\')]+)', bg.get('style','')) if bg else None
        btn = c.select_one('.elementor-cta__button')
        return {'t':'cta','title':txt(c.select_one('.elementor-cta__title')),'html':clean_html(c.select_one('.elementor-cta__description') or ''),
                'button':txt(btn) or None,'href':(btn.get('href') if btn else None) or (c.find('a') or {}).get('href'),'img':m.group(1) if m else None}
    if wt == 'counter':
        n = c.select_one('.elementor-counter-number')
        return {'t':'counter','prefix':txt(c.select_one('.elementor-counter-number-prefix')),'to':n.get('data-to-value') if n else '',
                'suffix':txt(c.select_one('.elementor-counter-number-suffix')),'title':txt(c.select_one('.elementor-counter-title'))}
    if wt == 'testimonial-carousel':
        items=[]
        for s in c.select('.swiper-slide'):
            if 'swiper-slide-duplicate' in s.get('class',[]): continue
            items.append({'quote':txt(s.select_one('.elementor-testimonial__text')),'name':txt(s.select_one('.elementor-testimonial__name')),'title':txt(s.select_one('.elementor-testimonial__title')),'img':img_src(s.find('img'))})
        seen=set(); uniq=[]
        for i in items:
            if i['quote'] and i['quote'] not in seen: seen.add(i['quote']); uniq.append(i)
        return {'t':'testimonials','items':uniq}
    if wt in ('toggle','accordion'):
        items=[]
        for it in c.select('.elementor-toggle-item, .elementor-accordion-item'):
            items.append({'title':txt(it.select_one('.elementor-tab-title')),'html':clean_html(it.select_one('.elementor-tab-content') or '')})
        return {'t':'accordion','items':items}
    if wt in ('posts','archive-posts'):
        items=[]
        for art in c.select('article'):
            a=art.select_one('.elementor-post__title a') or art.find('a')
            items.append({'title':txt(art.select_one('.elementor-post__title')),'href':a['href'] if a else None,'img':img_src(art.find('img')),
                          'excerpt':txt(art.select_one('.elementor-post__excerpt')),'date':txt(art.select_one('.elementor-post-date'))})
        return {'t':'posts','items':items}
    if wt in ('html','shortcode'):
        t = txt(c)
        imgs=[img_src(i) for i in c.find_all('img')]
        return {'t':'raw','text':t,'imgs':[i for i in imgs if i],'html':clean_html(c)} if (t or imgs) else None
    return None

def extract(path):
    soup = BeautifulSoup(open(path, encoding='utf-8', errors='ignore').read(), 'lxml')
    title = txt(soup.title)
    desc = (soup.find('meta', attrs={'name':'description'}) or {}).get('content','')
    ogimg = (soup.find('meta', attrs={'property':'og:image'}) or {}).get('content')
    docs = soup.select('[data-elementor-type="wp-page"], [data-elementor-type="single-post"], [data-elementor-type="single-page"], [data-elementor-type="archive"], [data-elementor-type="single"], [data-elementor-type="section"]')
    sections = []
    for d in docs:
        tops = d.find_all(lambda t: t.name in ('section','div') and t.get('data-element_type') in ('section','container') , recursive=False)
        if not tops:
            tops = [d]
        for top in tops:
            blocks = []
            for w in top.select('[data-widget_type]'):
                if w.find_parent(attrs={'data-widget_type':True}): continue
                b = widget_block(w)
                if b: blocks.append(b)
            if blocks:
                sections.append(blocks)
    # fallback for plain WP content (no elementor doc)
    if not sections:
        main = soup.select_one('.entry-content, main, article')
        if main:
            sections = [[{'t':'text','html':clean_html(main)}]]
    return {'title':title,'description':desc,'og_image':ogimg,'sections':sections}

os.makedirs(OUT, exist_ok=True)
for f in sorted(os.listdir(RAW)):
    if not f.endswith('.html'): continue
    data = extract(os.path.join(RAW, f))
    json.dump(data, open(os.path.join(OUT, f[:-5]+'.json'),'w'), indent=1, ensure_ascii=False)
    print(f[:-5], len(data['sections']), sum(len(s) for s in data['sections']))
