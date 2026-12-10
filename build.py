"""Builds the Beit Hend site: python build.py
Edit pages in src/pages/*.html and shared parts below; this writes the .html files in this folder."""
import re, glob, os

# Your live address, e.g. 'https://beithend.com' (used for link previews on WhatsApp/social). Leave '' until known.
SITE_URL = 'https://www.beiteg.com'
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ======================= CONTACT DETAILS (fill in once — used on Contact, Stay and the footer) =======================
CONTACT = {
  'phone':          '',                      # e.g. '+20 100 000 0000'
  'whatsapp':       '',                      # e.g. '201000000000'  (country code + number, no + or spaces)
  'email':          'hello@beiteg.com',      # general enquiries
  'events_email':   'events@beiteg.com',     # events & collaborations
  'address':        'Cairo, Egypt',          # full street address; use <br> for a new line
  'map_query':      'Cairo, Egypt',          # what Google Maps should show (address or place name / coordinates)
  'instagram':      '',                      # full link, e.g. 'https://instagram.com/beithend'
}

# ======================= GUEST INFORMATION (Stay page) — drafts marked DRAFT need confirming =======================
GUEST = {
  'price_from': '',                      # e.g. '3,500'  -> "From EGP 3,500 a night"
  'checkin':    '',                      # e.g. '3:00 pm'
  'checkout':   '',                      # e.g. '12:00 pm'
  'room_amenities': [                    # DRAFT — based on the room renders; confirm
    'Linen bedding and soft robes', 'En-suite bathroom with rain shower', 'Smart TV', 'Reading lamps and a quiet desk corner',
    'Air conditioning', 'Free Wi-Fi'],
  'house_amenities': [                   # DRAFT — confirm
    'Outdoor pool and sun loungers', 'Garden with hammocks and shaded corners', 'Fireplace terrace', 'Garden gym',
    'Breakfast every morning', 'Mint tea on arrival'],
  'rules': [                             # DRAFT — confirm or replace
    'Quiet hours from 11 pm to 8 am', 'No smoking indoors', 'A valid ID or passport for every guest at check-in',
    'Please treat the house as a home; it is shared with other guests'],
  'reviews': [                           # add real reviews when you have them: ('quote', 'Name, City', 'Source')
  ],
}

# key, English, Arabic, file, landing photo, unused, photo position   — order = menu order
PAGES = [
  ('house',   'The house',   'البيت',      'house.html',   'fireplace-terrace.jpg',     '', 'center'),
  ('rooms',   'Rooms',       'الأوض',      'rooms.html',   'siwa-bedroom.jpg',          '', 'center'),
  ('garden',  'The garden',  'الجنينة',    'garden.html',  'pool-and-pergola.jpg',      '', 'center'),
  ('stay',    'Stay',        'خليك عندنا', 'stay.html',    'entrance-logo.jpg',         '', 'center 62%'),
  ('about',   'About Hend',  'حكاية هند',  'about.html',   'cairo-lounge.jpg',          '', 'center'),
  ('contact', 'Contact us',  'كلّمنا',     'contact.html', 'entrance-welcome-sign.jpg', '', 'center 60%'),
]
META = {
  'index': ('Beit Hend — Boutique Hotel', 'Beit Hend is an intimate boutique hotel rooted in the feeling of home. Five rooms inspired by five corners of Egypt, a garden and a pool.'),
  'house': ('The House — Beit Hend', 'A home that is lived in, never staged. Discover Beit Hend.'),
  'rooms': ('Rooms — Beit Hend', 'Five rooms inspired by Siwa, Alexandria, Cairo, Nubia and the Delta.'),
  'garden': ('The Garden — Beit Hend', 'A garden made for slowing down: pool, pergola, fireplace terrace, hammocks and a garden gym.'),
  'stay': ('Stay — Beit Hend', 'Book your stay at Beit Hend: prices, check-in times, amenities and house rules.'),
  'about': ('About Hend — Beit Hend', 'The story of Hend and the five acts of living that shape her house.'),
  'contact': ('Contact us — Beit Hend', 'Call, WhatsApp or email Beit Hend, including events and collaborations. Address and map.'),
}

def guest_html(key):
    g = GUEST
    if key == 'price':
        return f'From EGP {g["price_from"]} a night' if g['price_from'] else 'From EGP [price] a night'
    if key == 'checkin':  return g['checkin'] or '[time]'
    if key == 'checkout': return g['checkout'] or '[time]'
    if key in ('room_amenities', 'house_amenities', 'rules'):
        return ''.join(f'<li>{x}</li>' for x in g[key])
    if key == 'reviews':
        if not g['reviews']: return ''
        items = ''.join(f'<figure class="review rv"><blockquote>“{q}”</blockquote><figcaption>{n}<span>{src}</span></figcaption></figure>' for q, n, src in g['reviews'])
        return f'<section class="reviews"><span class="label rv">Guest reviews</span><div class="reviews__grid">{items}</div></section>'
    return ''

def contact_html(key):
    c = CONTACT
    ph = 'href="#" data-ph'
    tel = f'href="tel:{re.sub(r"[^0-9+]", "", c["phone"])}"' if c['phone'] else ph
    wa = f'href="https://wa.me/{c["whatsapp"]}" target="_blank" rel="noopener"' if c['whatsapp'] else ph
    maps = f'href="https://www.google.com/maps/search/?api=1&query={c["map_query"].replace(" ", "+")}" target="_blank" rel="noopener"'
    vals = {
      'phone': c['phone'] or '[Phone number]', 'tel': tel,
      'whatsapp': ('+' + c['whatsapp']) if c['whatsapp'] else '[WhatsApp number]', 'wa': wa,
      'email': c['email'], 'mail': f'href="mailto:{c["email"]}"',
      'events_email': c['events_email'], 'events_mail': f'href="mailto:{c["events_email"]}"',
      'address': c['address'], 'maps': maps,
      'map_embed': f'https://maps.google.com/maps?q={c["map_query"].replace(" ", "+")}&z=15&output=embed',
      'instagram': f'href="{c["instagram"]}" target="_blank" rel="noopener"' if c['instagram'] else ph,
    }
    return vals[key]

ARROW = '<svg class="i" viewBox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"/></svg>'

def words(current, landing=False):
    out = []
    for i, (k, en, ar, href, *_ ) in enumerate(PAGES):
        cls = 'hero__word' + (' is-active' if (k == current or (landing and i == 0)) else '')
        d = .2 + i * .15
        out.append(f'<a class="{cls}" data-key="{k}" href="{href}" style="animation-delay:{d:.2f}s"><span class="ar">{ar}</span><span class="en">{en}</span></a>')
        if i < len(PAGES) - 1:
            out.append(f'<i class="hero__dot" style="animation-delay:{d+.08:.2f}s"></i>')
    return f'<nav class="hero__words{"" if landing else " hero__words--sm"}" id="heroWords">' + ''.join(out) + '</nav>'

def menu():
    items = ['<a href="index.html"><small>00</small>Home</a>']
    for i, (k, en, ar, href, *_ ) in enumerate(PAGES):
        items.append(f'<a href="{href}"><small>{i+1:02d}</small>{en}<span class="ar">{ar}</span></a>')
    return '\n    '.join(items)

def phero(key):
    """Slim page bar: the page starts with its content, with quick bilingual links to the other pages."""
    items = []
    for i, (k, en, ar, href, *_ ) in enumerate(PAGES):
        cur = ' aria-current="page" class="is-active"' if k == key else ''
        items.append(f'<a href="{href}"{cur}><span class="en">{en}</span><span class="ar">{ar}</span></a>')
    return '<nav class="pagebar" aria-label="Pages">' + '<i class="pagebar__dot"></i>'.join(items) + '</nav>'

def nxt(key):
    k, en, ar, href, img, sub, pos = next(p for p in PAGES if p[0] == key)
    return f'''<a class="next" href="{href}">
  <span class="next__img"><img src="assets/img/{img}" alt="" loading="lazy"></span>
  <span class="next__body"><span class="label">Next</span><span class="ar">{ar}</span><span class="title">{en}</span><span class="pill">{ARROW}</span></span>
</a>'''

FOOTER = f'''<footer class="foot">
  <div class="foot__top">
    <div class="foot__brand">
      <svg viewBox="{{{{VB:logo-beit-hend}}}}"><use href="#logo-beit-hend"/></svg><br>
      <svg class="ar" viewBox="{{{{VB:logo-ar}}}}"><use href="#logo-ar"/></svg>
      <span class="lamp" aria-hidden="true"><svg viewBox="0 0 40 60"><use href="#icon-lamp"/></svg></span>
    </div>
    <div><h4>Visit</h4><ul><li>{{{{C:address}}}}</li><li><a {{{{C:maps}}}}>Get directions</a></li></ul></div>
    <div><h4>Contact</h4><ul><li><a {{{{C:tel}}}}>{{{{C:phone}}}}</a></li><li><a {{{{C:wa}}}}>WhatsApp</a></li><li><a {{{{C:mail}}}}>{{{{C:email}}}}</a></li><li><a {{{{C:events_mail}}}}>Events &amp; collaborations</a></li></ul></div>
    <div><h4>Explore</h4><ul>{''.join(f'<li><a href="{p[3]}">{p[1]} · <span class="ar-inline">{p[2]}</span></a></li>' for p in PAGES)}</ul></div>
  </div>
  <div class="foot__bottom"><span>© 2026 Beit Hend. All rights reserved.</span><span><a {{{{C:instagram}}}}>Instagram</a></span><span>Beit Hend is the first house by BEIT</span></div>
</footer>'''

DRAWER = '''<div class="drawer" id="drawer" aria-hidden="true">
  <div class="drawer__veil" data-close></div>
  <div class="drawer__panel" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
    <button class="drawer__close" data-close aria-label="Close"><span class="x"></span></button>
    <div class="drawer__gal">
      <div class="slider" id="drawerSlider"></div>
      <div class="slider__nav" data-for="drawerSlider">
        <button class="prev" aria-label="Previous"><svg class="i" viewBox="0 0 24 24"><path d="M20 12H5M11 6l-6 6 6 6"/></svg></button>
        <span class="slider__count">1 / 3</span>
        <button class="next" aria-label="Next">''' + ARROW + '''</button>
      </div>
    </div>
    <div class="drawer__body">
      <span class="label" id="drawerRegion"></span>
      <div class="drawer__names"><h2 class="title" id="drawerTitle"></h2></div>
      <p class="lead" id="drawerText"></p>
      <p class="drawer__facts" id="drawerFacts"></p>
      <ul class="drawer__feat" id="drawerFeat"></ul>
      <a class="btn btn--solid" href="stay.html" id="drawerBook">Book this room</a>
    </div>
  </div>
</div>'''

PERIOD_SEG = 'C{a} {y} {b} {u} {c} {u}S{d} {w} {e} {w}S{f} {y} {g} {y}'
def wpath(y0):
    segs = []
    for k in range(2):
        o = k * 1440
        segs.append(PERIOD_SEG.format(a=180+o, b=270+o, c=480+o, d=780+o, e=960+o, f=1260+o, g=1440+o, y=y0, u=y0-48, w=y0+22))
    return f'M0 {y0}' + ''.join(segs) + 'L2880 140L0 140Z'
WAVE = ('<svg viewBox="0 0 2880 140" preserveAspectRatio="none" aria-hidden="true"><path class="w2" fill="currentColor" d="%s"/></svg>'
        '<svg viewBox="0 0 2880 140" preserveAspectRatio="none" aria-hidden="true"><path fill="currentColor" d="%s"/></svg>') % (wpath(60), wpath(96))

SYMS = {}
for f in sorted(glob.glob('assets/brand/*.svg')):
    n = os.path.basename(f)[:-4]; s = open(f, encoding='utf-8').read()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    SYMS[n] = (vb, s[s.find('>')+1:s.rfind('</svg>')])

layout = open('src/layout.html', encoding='utf-8').read()
files = {'index': 'index.html', **{p[0]: p[3] for p in PAGES}}
srcs = {'index': 'index.html', **{p[0]: p[3] for p in PAGES}}
for key, out in files.items():
    body = open('src/pages/' + srcs[key], encoding='utf-8').read()
    body = body.replace('{{WORDS:landing}}', words(None, landing=True))
    body = re.sub(r'\{\{PHERO:(\w+)\}\}', lambda m: phero(m.group(1)), body)
    body = re.sub(r'\{\{NEXT:(\w+)\}\}', lambda m: nxt(m.group(1)), body)
    html = layout.replace('{{BODY}}', body)
    html = html.replace('{{FOOTER}}', '' if key == 'index' else FOOTER)
    html = html.replace('{{EXTRA}}', DRAWER if key == 'rooms' else '')
    html = html.replace('{{TRACK}}', {'index':'home'}.get(key, key)).replace('{{TITLE}}', META[key][0]).replace('{{DESC}}', META[key][1]).replace('{{PAGE}}', key)
    html = html.replace('{{MENU}}', menu())
    html = re.sub(r'\{\{C:(\w+)\}\}', lambda m: contact_html(m.group(1)), html)
    html = re.sub(r'\{\{G:(\w+)\}\}', lambda m: guest_html(m.group(1)), html)
    html = html.replace('{{WAVE}}', WAVE).replace('{{OG_IMAGE}}', (SITE_URL.rstrip('/') + '/' if SITE_URL else '') + 'og-image.jpg')
    html = re.sub(r'class="deco"([^>]*><use href="#line-tray")', r'class="deco deco--spin"\1', html)
    need = sorted(set(re.findall(r'#((?:logo|art|line|icon)-[\w-]+)', html)))
    sprite = ''.join(f'<symbol id="{n}" viewBox="{SYMS[n][0]}" fill="currentColor">{SYMS[n][1]}</symbol>' for n in need)
    html = html.replace('{{SPRITE}}', sprite)
    html = re.sub(r'\{\{VB:([\w-]+)\}\}', lambda m: SYMS[m.group(1)][0], html)
    assert '{{' not in html, (key, re.findall(r'\{\{[^}]+\}\}', html)[:3])
    open(out, 'w', encoding='utf-8').write(html)
    print(f'{out:18s} {len(html)//1024:4d} KB')

# Gatherings was merged into About Hend: keep the old address working
open('gatherings.html', 'w', encoding='utf-8').write('<!DOCTYPE html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=about.html"><link rel="canonical" href="about.html"><title>About Hend — Beit Hend</title></head><body><a href="about.html">About Hend</a></body></html>')
print('gatherings.html      redirect -> about.html')
