"""Builds the profile's pictures into assets/ and writes README.md.

Run from anywhere:  python tools/build.py
Needs Windows with Edge, Node 22+ and Pillow. All words and numbers are at the top of this file.

How it stays smooth on slow devices: a browser redraws the whole picture for every frame in which
anything in an animated SVG moves. So the heavy parts (background, logo, text) are one ready-made bitmap,
and movement comes in short bursts on the beat, with stillness in between.
"""
import base64
import io
import json
import subprocess
import tempfile
from html import escape
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TOOLS, OUT = ROOT / 'tools', ROOT / 'assets'
WORK = Path(tempfile.mkdtemp(prefix='profile-'))

# ---------------------------------------------------------------- words
SITE = 'https://moekoworks.vercel.app'
OWNER = 'https://github.com/PastelSalt'
NEWS = [  # newest first; dates as on the portfolio
    ('2026.12.22', 'New: TeleMoe, privacy-first analytics'),
    ('2026.11.18', 'New project: Tsumugi'),
    ('2026.10.24', 'New project: Aqua Iro Archive'),
    ('2026.10.23', 'New project: Himawari Studio'),
    ('2026.10.05', 'PMI Project Management Ready®'),
]
TOOLBOX = [('TypeScript', '#2a9ef9'), ('React', '#7ecef3'), ('Next.js', '#2e2a36'), ('Astro', '#be8af0'),
           ('Node.js', '#5fbf7f'), ('Express', '#858a9c'), ('PostgreSQL', '#1c7fd6'), ('MongoDB', '#2e7d4f'),
           ('Neon', '#35c59a'), ('Vercel', '#1e1a24'), ('GSAP', '#8fd14f'), ('Flutter', '#2a9ef9'),
           ('Kotlin', '#7a4bc2'), ('Rust', '#c96f3b'), ('Laravel', '#f2545b'), ('C', '#5d6fa8')]
ABOUT = [
    ('who', 'WHO', 'Kyle Zoleta', 'Making things as Moeko Works'),
    ('makes', 'MAKES', 'Creative websites', 'Backends · Mobile apps · Desktop tools'),
    ('focus', 'FOCUS', 'Systems', 'Analysis · Integration · Operations'),
]
NUMBERS = [('PROJECTS', '07'), ('CERTIFICATIONS', '22'), ('SINCE', '2026')]  # snapshot of the portfolio
WORKS = [  # file, repo, kind, title, words, stack, status, status colour
    ('telemoe.png', 'telemoe', 'LIBRARY', 'TeleMoe',
     'Privacy-first analytics that lives inside your own app, in your own database.', 'TypeScript · PostgreSQL · MongoDB', 'v0.1.0', '#2e7d4f'),
    ('tsumugi.png', 'tsumugi-webapp', 'WEB PLATFORM', 'Tsumugi',
     'Follows every piece of work from why it started to what it became.', 'React · Express · Flutter', 'In development', '#946200'),
    ('himawari.png', 'himawari-c', 'VISUAL NOVEL MAKER', 'Himawari Studio',
     'Write your story, watch it play as you type, export a small native game.', 'C · TypeScript', 'Beta', '#946200'),
    ('voxera.png', 'voxera', 'SURVEY PLATFORM', 'Voxera',
     'Anonymous surveys by link or code. Results stay hidden until it closes.', 'Laravel · React', 'Live', '#2e7d4f'),
    ('aqua.jpg', 'aqua-iro-archive', 'FAN ARCHIVE', 'Aqua Iro Archive',
     'An unofficial bilingual archive of Minato Aqua’s six years, 2018–2024.', 'Astro · Preact · Neon', 'Live', '#2e7d4f'),
    ('kotoha.jpg', 'kotoha-fansite', 'FAN SITE', 'Kotoha Fan Site',
     'An unofficial scrapbook with countdown, discography and credited fan art.', 'JavaScript · Vercel', 'Live', '#2e7d4f'),
    ('hanon.jpg', 'hanon-fansite', 'FAN SITE', 'Hanon Fan Site',
     'Kotoha’s blue ripple-scrapbook sister: countdown, news and fan art.', 'JavaScript · Vercel', 'Live', '#2e7d4f'),
    ('flower.png', 'flower-ribbon', 'DESKTOP APP', 'Flower Ribbon',
     'Hide private files inside an ordinary photo, locked with a password.', 'Rust · Tauri', 'v1.2.0', '#2e7d4f'),
]
BUTTONS = [('portfolio', 'Visit the portfolio', SITE, True), ('contact', 'Send a message', f'{SITE}/contact', False),
           ('linkedin', 'LinkedIn', 'https://www.linkedin.com/in/kyle-zoleta-moekoworks/', False),
           ('youtube', 'YouTube', 'https://www.youtube.com/@moekoworks-channel', False)]

# ---------------------------------------------------------------- drawing
font = base64.b64encode((TOOLS / 'fonts/fredoka-latin-wght-normal.woff2').read_bytes()).decode()
CSS = ('@font-face{font-family:F;src:url(data:font/woff2;base64,' + font + ') format("woff2");font-weight:300 700}'
       '*{box-sizing:border-box;margin:0;padding:0}body{background:transparent;font-family:F,"Segoe UI",sans-serif;color:#2e2a36}'
       '#x{position:relative;display:inline-block;overflow:hidden;vertical-align:top}.abs{position:absolute}'
       '.label{font-size:12px;font-weight:700;letter-spacing:.18em;color:#b42a6c;text-transform:uppercase}')
uri = lambda p: Path(p).as_uri()
brand = lambda name: uri(TOOLS / 'brand' / name)
jobs = []


def sprite(name, body, width=900, css=''):
    page = WORK / f'{name}.html'
    page.write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}{css}</style><body>{body}', encoding='utf-8')
    jobs.append({'name': name, 'url': page.as_uri(), 'out': str(WORK / f'{name}.png').replace('\\', '/'), 'width': width})


def header(name, w, h, phone):
    words = ''.join(f'<div class="abs giant" style="left:{x}px;top:{y}px">{t}</div>' for t, x, y in
                    ([('MOEKO', -20, -30), ('WORKS', 90, h - 150)] if phone else [('MOEKO', -30, -55), ('WORKS', 360, h - 130)]))
    dots = ''.join(f'<div class="abs dots" style="left:{x}px;top:{y}px"></div>' for x, y in [(w - 250, 20), (30, h - 170)])
    top = ('<div class="abs small" style="left:30px;top:26px">NO.00 — MOEKO WORKS</div>'
           f'<div class="abs small" style="left:30px;bottom:26px">PH · GMT+8</div>'
           f'<div class="abs small" style="right:30px;bottom:26px">SCROLL ✿</div>')
    meta = '<div class="meta"><b>EST.</b> 2026 <i>·</i> PORTFOLIO <i>·</i> PROJECTS <b>07</b></div>'
    lead = 'Creative websites,<br>and the systems<br>behind them.' if phone else 'Creative websites, and the systems behind them.'
    title = (f'<div class="abs title" style="top:calc(50% + {26 if phone else 4}px)">{meta}<img src="{brand("moekoworks-logo.svg")}" '
             f'style="display:block;width:{400 if phone else 660}px;margin:{18 if phone else 10}px auto {16 if phone else 6}px">'
             f'<div class="card"><div class="by">A portfolio by <b>Kyle Zoleta</b></div><div class="lead">{lead}</div></div></div>')
    sprite(name, f'''<div id="x" style="width:{w}px;height:{h}px;border-radius:28px;background:linear-gradient(130deg,#ffeaf6,#fdfbff 45%,#e6f4ff)">
<img class="abs" src="{brand('wash-pink.svg')}" style="left:-140px;top:-170px;width:560px;opacity:.9">
<img class="abs" src="{brand('wash-blue.svg')}" style="right:-170px;bottom:-190px;width:580px;opacity:.9">
{words}{dots}<div class="abs" style="inset:14px;border:1.5px solid rgba(180,42,108,.16);border-radius:18px"></div>{top}{title}</div>''', w,
           css='.giant{font-size:%dpx;font-weight:700;line-height:1;letter-spacing:.02em;color:transparent;-webkit-text-stroke:2px rgba(233,83,153,.13);transform:rotate(-8deg);white-space:nowrap}'
               '.dots{width:230px;height:150px;background:radial-gradient(circle,rgba(233,83,153,.28) 2px,transparent 2.6px) 0 0/15px 15px;-webkit-mask:radial-gradient(closest-side,#000,transparent)}'
               '.small{font-size:11px;font-weight:700;letter-spacing:.2em;color:#77727f}'
               '.title{left:0;right:0;transform:translateY(-50%%);text-align:center}.meta{font-size:12px;font-weight:700;letter-spacing:.2em;color:#77727f}'
               '.meta b{color:#d63f86}.meta i{margin:0 8px;font-style:normal;color:#cdd0dc}'
               '.card{display:inline-block;background:rgba(255,255,255,.88);border-radius:22px;padding:14px 30px 16px;box-shadow:0 12px 26px -16px rgba(143,31,85,.45)}'
               '.by{font-size:%dpx}.by b{color:#b42a6c}.lead{font-size:%dpx;font-weight:700;line-height:1.3;margin-top:4px}'
               % ((150, 19, 27) if phone else (210, 18, 24)))


def flower(name, file, size):
    sprite(name, f'<div id="x" style="width:{size}px;height:{size}px"><img src="{brand(file)}" style="width:100%;height:100%;object-fit:contain"></div>')


def badge(name):
    text = 'CREATIVE WEBSITES ✿ MOEKO WORKS ✿ PORTFOLIO ✿ '
    sprite(name, f'''<div id="x" style="width:112px;height:112px"><svg width="112" height="112" viewBox="0 0 112 112">
<circle cx="56" cy="56" r="54" fill="#fff" stroke="#1e1a24" stroke-width="2.5"/><circle cx="56" cy="56" r="33" fill="none" stroke="#1e1a24" stroke-width="1.5"/>
<path id="c" d="M56 13a43 43 0 1 1-.01 0" fill="none"/>
<text font-family="F" font-size="10.2" font-weight="700" fill="#2e2a36"><textPath href="#c" textLength="268" lengthAdjust="spacing">{text}</textPath></text></svg>
<img class="abs" src="{brand('flower-o.svg')}" style="left:33px;top:33px;width:46px;height:46px;object-fit:contain"></div>''')


def news_row(name, w, date, text, n, total, phone):
    body = (f'<span class="d">{date}</span><span class="s">/</span><span class="t">{escape(text)}</span>' if not phone else
            f'<span class="t">{escape(text)}</span>')
    count = '' if phone else f'<span class="n">{n:02d} / {total:02d}</span>'
    sprite(name, f'<div id="x" style="width:{w - 138}px;height:56px">{body}{count}</div>', w,
           css='#x{display:flex;align-items:center;white-space:nowrap;color:#fff}.d{font-weight:700;font-size:17px;letter-spacing:.04em}'
               '.s{color:#f49cc5;margin:0 12px}.t{font-size:17px}.n{margin-left:auto;font-size:13px;letter-spacing:.14em;color:#a9adbd}')


CHIP = 156  # width of one tool, px


def chips(name):
    items = ''.join(f'<span><i style="background:{c}"></i>{t}</span>' for t, c in TOOLBOX)
    sprite(name, f'<div id="x" style="display:inline-flex;gap:12px;padding:6px 12px 10px 0;white-space:nowrap">{items}</div>', 3000,
           css='span{display:inline-flex;align-items:center;justify-content:center;width:%dpx;gap:9px;background:#fff;border-radius:12px;padding:10px 0;font-size:19px;font-weight:600;'
               'border:1.5px solid #e4e6ee;box-shadow:0 4px 0 #efd2f8}i{width:13px;height:13px;border-radius:50%%}' % CHIP)


def card(name, inner, w=420, h=150):
    sprite(name, f'<div id="x" style="width:{w}px;height:{h}px;padding:4px 7px 12px"><div class="c">{inner}</div></div>', w,
           css='.c{position:relative;height:100%;background:#fffdfe;border-radius:24px;padding:20px 24px;border:1.5px solid #f3e3ee;'
               'box-shadow:0 8px 16px -10px rgba(143,31,85,.35);background-image:radial-gradient(circle,#ffd3ee 1.2px,transparent 1.6px);'
               'background-size:16px 16px;background-position:100% 0}.h{font-size:28px;font-weight:700;margin-top:10px}'
               '.p{font-size:15.5px;color:#5d5869;margin-top:6px}.row{display:flex;justify-content:space-between;align-items:baseline;'
               'border-bottom:1.5px dashed #e4e6ee;padding:1px 0}.row:last-child{border:0}.row span{font-size:11px;font-weight:700;letter-spacing:.14em;color:#5d5869}'
               '.row b{font-size:20px}')


def work(name, n, file, kind, title, words, stack, status, colour):
    sprite(name, f'''<div id="x" style="width:420px;height:386px;padding:5px 7px 13px"><div class="c">
<div class="shot{" fit" if file.startswith("tsumugi") else ""}"><img src="{uri(TOOLS / 'shots' / file)}"><span class="no">No.{n:02d}</span></div>
<div class="b"><div class="label">{kind}</div><div class="t">{title}</div><div class="p">{words}</div>
<div class="foot"><span class="stack">{stack}</span><span class="st" style="color:{colour}"><i style="background:{colour}"></i>{status}</span></div></div></div></div>''', 420,
           css='.c{height:100%;display:flex;flex-direction:column;background:#fffdfe;border:2.5px solid #1e1a24;border-radius:22px;overflow:hidden;box-shadow:4px 5px 0 #e2a8f2}'
               '.shot{position:relative;height:210px;border-bottom:2.5px solid #1e1a24;background:#f6f7fb}.shot img{width:100%;height:100%;object-fit:cover;display:block}.shot.fit img{object-fit:contain}'
               '.no{position:absolute;left:12px;top:12px;background:#fff;border-radius:99px;padding:3px 12px;font-size:12px;font-weight:700;border:1.5px solid #1e1a24}'
               '.b{flex:1;display:flex;flex-direction:column;padding:11px 18px 10px}.t{font-size:25px;font-weight:700;margin-top:2px}'
               '.p{font-size:14.5px;line-height:1.4;color:#5d5869;margin-top:4px}.foot{margin-top:auto;display:flex;justify-content:space-between;align-items:center}'
               '.stack{font-size:12px;font-weight:600;color:#77727f}.st{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;letter-spacing:.08em;'
               'text-transform:uppercase;border:1.5px solid #e4e6ee;border-radius:99px;padding:3px 10px;background:#fff}.st i{width:7px;height:7px;border-radius:50%}')


def title(name, n, small, big):
    sprite(name, f'''<div id="x" style="width:860px;padding:2px 0 6px"><div class="bar"><div class="label">NO.{n:02d} <em></em> {small}</div>
<div class="big">{big}</div></div></div>''', 880,
           css='.bar{position:relative;background:#fffdfe;border-radius:22px;border:1.5px solid #f3e3ee;padding:16px 28px 18px;overflow:hidden}'
               '.bar::after{content:"✿ ✿ ✿";position:absolute;right:26px;top:26px;font-size:30px;letter-spacing:14px;color:#ffd3ee}'
               'em{display:inline-block;width:38px;height:1.5px;background:#f49cc5;vertical-align:middle;margin:0 8px}'
               '.big{display:inline-block;font-size:40px;font-weight:700;letter-spacing:.18em;margin-top:4px;line-height:1.15;border-bottom:5px solid #ffb4e3}')


def button(name, text, primary):
    sprite(name, f'<div id="x" style="padding:4px 7px 9px 3px"><span style="background:{"#ffb4e3" if primary else "#fff"}">{text}</span></div>', 500,
           css='span{display:inline-block;font-size:17px;font-weight:700;border:2.5px solid #1e1a24;border-radius:99px;padding:10px 24px;box-shadow:3px 4px 0 #e2a8f2;white-space:nowrap}')


# ---------------------------------------------------------------- sprites
HEAD = {'header': (880, 392, False), 'header-phone': (440, 500, True)}
for key, (w, h, phone) in HEAD.items():
    header(key, w, h, phone)
flower('fl-pink', 'flower-pink.svg', 74)
flower('fl-purple', 'flower-purple.svg', 56)
flower('fl-white', 'flower-o.svg', 38)
badge('badge')
NEWSW = {'news': (880, False), 'news-phone': (440, True)}
for key, (w, phone) in NEWSW.items():
    for i, (date, text) in enumerate(NEWS):
        news_row(f'{key}-{i}', w, date, text, i + 1, len(NEWS), phone)
    sprite(f'{key}-pill', '<div id="x" style="width:84px;height:30px;border-radius:99px;background:#fff;text-align:center;line-height:30px;'
                          'font-size:11px;font-weight:700;letter-spacing:.2em">NEWS</div>')
chips('chips')
for key, small, big, words in ABOUT:
    card(key, f'<div class="label">✿ {small}</div><div class="h">{big}</div><div class="p">{words}</div>')
card('numbers', '<div class="label" style="margin:-5px 0 2px">✿ NUMBERS</div>' + ''.join(f'<div class="row"><span>{a}</span><b>{b}</b></div>' for a, b in NUMBERS))
for i, item in enumerate(WORKS, 1):
    work(f'work-{item[1]}', i, item[0], *item[2:])
for i, (small, big) in enumerate([('PROFILE', 'ABOUT'), ('PROJECTS', 'WORKS'), ('TOOLS', 'TOOLBOX'), ('CONTACT', 'SAY HELLO')], 1):
    title(f'title-{i}', i, small, big)
for key, text, _, primary in BUTTONS:
    button(f'btn-{key}', text, primary)

(WORK / 'jobs.json').write_text(json.dumps(jobs), encoding='utf-8')
subprocess.run(['node', str(TOOLS / 'render.mjs'), str(WORK / 'jobs.json')], check=True)
size = {j['name']: (j['w'], j['h']) for j in json.loads((WORK / 'jobs.json').read_text(encoding='utf-8'))}

# ---------------------------------------------------------------- assembly
OUT.mkdir(exist_ok=True)


def webp(name, quality=82):
    picture = Image.open(WORK / f'{name}.png').convert('RGBA')  # drawn at twice the CSS size
    buffer = io.BytesIO()
    picture.save(buffer, 'WEBP', quality=quality, method=6)
    return buffer.getvalue()


def image(name, x=0, y=0, quality=82):
    w, h = size[name]
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/webp;base64,{base64.b64encode(webp(name, quality)).decode()}"/>'


def svg(file, w, h, css, body, label):
    (OUT / file).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
        f'<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>', encoding='utf-8')


def placed(name, cx, cy, cls, delay=0.0):
    w, h = size[name]
    return f'<g transform="translate({cx} {cy})"><g class="{cls}" style="animation-delay:{delay}s">{image(name, -w / 2, -h / 2)}</g></g>'


def twinkle(x, y, s, colour, delay):
    return (f'<g transform="translate({x} {y}) scale({s})"><path class="tw" style="animation-delay:{delay}s" fill="{colour}" '
            'd="M0-10C1.5-3 3-1.500 10 0C3 1.500 1.500 3 0 10C-1.500 3-3 1.500-10 0C-3-1.500-1.500-3 0-10Z"/></g>')


# One tempo, as on the portfolio: 500 ms to a beat. Everything moves inside the first second and a bit of each
# 4 s bar, then the picture rests. The badge takes an eighth of a turn each bar.
turn = ''.join(f'{i * 12.5}%{{transform:rotate({i * 45}deg)}}{i * 12.5 + 1.75}%{{transform:rotate({(i + 1) * 45}deg)}}' for i in range(8))
HEAD_CSS = ('.bob{animation:bob 4s cubic-bezier(.34,1.56,.64,1) infinite both}'
            '@keyframes bob{0%{transform:none}8%{transform:translateY(-9px) rotate(16deg)}20%,100%{transform:none}}'
            f'.spin{{animation:spin 32s cubic-bezier(.34,1.56,.64,1) infinite}}@keyframes spin{{{turn}100%{{transform:rotate(360deg)}}}}'
            '.tw{animation:tw 4s ease-in-out infinite both}@keyframes tw{0%{opacity:.9}8%{opacity:.15}18%,100%{opacity:.9}}')
for key, (w, h, phone) in HEAD.items():
    if phone:
        deco = (placed('fl-pink', 46, 84, 'bob') + placed('fl-purple', 392, 402, 'bob', .12) + placed('fl-white', 56, 420, 'bob', .24)
                + placed('badge', w - 62, 58, 'spin') + twinkle(402, 190, 1, '#e95399', 0) + twinkle(70, 300, .8, '#e95399', .12)
                + twinkle(402, 300, .7, '#2a9ef9', .24))
    else:
        deco = (placed('fl-pink', 70, 236, 'bob') + placed('fl-purple', 808, 270, 'bob', .12) + placed('fl-white', 132, 324, 'bob', .24)
                + placed('badge', w - 78, 76, 'spin') + twinkle(182, 62, 1.1, '#e95399', 0) + twinkle(700, 112, 1, '#fff', .12)
                + twinkle(112, 128, .8, '#2a9ef9', .24) + twinkle(770, 190, .7, '#e95399', .36))
    svg(f'{key}.svg', w, h, HEAD_CSS, image(key, quality=80) + deco,
        'Moeko Works. A portfolio by Kyle Zoleta: creative websites, and the systems behind them.')

n, beat = len(NEWS), 3.5  # seconds each item stays, slide included
steps = ''.join(f'{i * 100 / n:.2f}%,{(i + 1) * 100 / n - 14 / n:.2f}%{{transform:translateY({-56 * i}px)}}' for i in range(n))
NEWS_CSS = f'.roll{{animation:roll {n * beat}s cubic-bezier(.65,0,.35,1) infinite}}@keyframes roll{{{steps}100%{{transform:translateY({-56 * n}px)}}}}'
for key, (w, phone) in NEWSW.items():
    rows = ''.join(image(f'{key}-{i % n}', 0, 56 * i, 92) for i in range(n + 1))  # the first row again, so the loop has no jump
    svg(f'{key}.svg', w, 56, NEWS_CSS,
        f'<rect width="{w}" height="56" rx="16" fill="#2e2a36"/>{image(f"{key}-pill", 16, 13, 92)}'
        f'<svg x="118" y="0" width="{w - 138}" height="56" overflow="hidden"><g class="roll">{rows}</g></svg>',
        'News: ' + '; '.join(f'{d} {t}' for d, t in NEWS))

cw, ch = size['chips']
hold, count = 2.0, len(TOOLBOX)  # seconds per place: a short glide, then still
glide = ''.join(f'{i * 100 / count:.3f}%,{(i + .7) * 100 / count:.3f}%{{transform:translateX({-i * (CHIP + 12)}px)}}' for i in range(count))
run = f'.run{{animation:run {count * hold}s cubic-bezier(.65,0,.35,1) infinite}}@keyframes run{{{glide}100%{{transform:translateX({-cw}px)}}}}'
strip = image('chips', 0, 0, 90)
for file, w in [('toolbox.svg', 860), ('toolbox-phone.svg', 440)]:
    # The strip is drawn once and used twice; the second copy covers the gap as the first leaves.
    body = f'<defs><g id="s">{strip}</g></defs><g class="run"><use href="#s"/><use href="#s" x="{cw}"/></g>'
    if cw < w:
        raise SystemExit('The toolbox strip is narrower than the picture; add more tools.')
    svg(file, w, ch, run, body, 'Toolbox: ' + ', '.join(t for t, _ in TOOLBOX))

for name in size:
    if name.startswith(('work-', 'title-', 'btn-')) or name in {'who', 'makes', 'focus', 'numbers'}:
        (OUT / f'{name}.webp').write_bytes(webp(name, 84))

# ---------------------------------------------------------------- the page
def responsive(name, alt, href):
    # Every <picture> sits inside a link, so GitHub does not add its own link between <source> and <img>.
    return (f'<a href="{href}"><picture><source media="(max-width: 600px)" srcset="assets/{name}-phone.svg">'
            f'<img src="assets/{name}.svg" width="100%" alt="{escape(alt)}"></picture></a>')


def pic(file, alt, width, href=None):
    tag = f'<img src="assets/{file}" width="{width}" alt="{escape(alt)}">'
    return f'<a href="{href}">{tag}</a>' if href else tag


cards = [pic(f'{k}.webp', f'{small.title()}: {big}. {words}', 406) for k, small, big, words in ABOUT]
cards.append(pic('numbers.webp', ', '.join(f'{a.title()} {b}' for a, b in NUMBERS), 406))
works = [pic(f'work-{repo}.webp', f'{name}: {words} {stack}. {status}.', 406, f'{OWNER}/{repo}')
         for _, repo, _, name, words, stack, status, _ in WORKS]
buttons = [f'<a href="{url}"><img src="assets/btn-{key}.webp" height="54" alt="{escape(text)}"></a>' for key, text, url, _ in BUTTONS]
heading = lambda i, text: f'<p align="center"><img src="assets/title-{i}.webp" width="860" alt="{text}"></p>'
block = lambda items: '<p align="center">\n' + '\n'.join(items) + '\n</p>'

readme = '\n\n'.join([
    responsive('header', 'Moeko Works: a portfolio by Kyle Zoleta. Creative websites, and the systems behind them.', SITE),
    responsive('news', 'News: ' + '; '.join(f'{d} {t}' for d, t in NEWS), f'{SITE}/#news'),
    heading(1, 'About'), block(cards),
    heading(2, 'Works'), block(works),
    heading(3, 'Toolbox'), responsive('toolbox', 'Toolbox: ' + ', '.join(t for t, _ in TOOLBOX), SITE),
    heading(4, 'Say hello'), block(buttons),
    '<p align="center"><sub>✿ Made as Moeko Works. The fan sites and the archive are unofficial and not affiliated with the talents or their agencies.</sub></p>',
]) + '\n'
(ROOT / 'README.md').write_text(readme, encoding='utf-8', newline='\n')

total = sum(f.stat().st_size for f in OUT.iterdir())
print(f'{len(list(OUT.iterdir()))} pictures, {total / 1024:.0f} KB in all')
for f in sorted(OUT.glob('*.svg')):
    print(f'  {f.name} {f.stat().st_size / 1024:.0f} KB')
