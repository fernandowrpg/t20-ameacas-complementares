"""Monta as extensões Firefox (MV2, .xpi) e Chrome (MV3, .zip) a partir de extensao/."""
import json, os, shutil, sys, zipfile
from PIL import Image, ImageDraw, ImageFont
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(B, 'extensao'); DIST = os.path.join(B, 'dist')
for n in (16, 48, 96, 128):
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=n // 6, fill=(143, 16, 16), outline=(242, 193, 78), width=max(1, n // 24))
    try: f = ImageFont.truetype('arialbd.ttf', int(n * 0.38))
    except OSError: f = ImageFont.load_default()
    d.text((n / 2, n / 2), 'T20', font=f, fill='white', anchor='mm'); im.save(os.path.join(SRC, 'icon%d.png' % n))
base = json.load(open(os.path.join(SRC, 'manifest.json'), encoding='utf-8'))
ff = dict(base); ff['icons'] = {'48': 'icon48.png', '96': 'icon96.png'}
ch = {k: v for k, v in base.items() if k not in ('browser_specific_settings', 'web_accessible_resources')}
ch.update(manifest_version=3, icons={'16': 'icon16.png', '48': 'icon48.png', '128': 'icon128.png'},
          web_accessible_resources=[{'resources': ['data.js', 'page.js'], 'matches': ['https://app.roll20.net/*']}])
files = ['content.js', 'page.js', 'data.js']
shutil.rmtree(DIST, ignore_errors=True)
for nome, man, icons, ext in (('firefox', ff, [48, 96], 'xpi'), ('chrome', ch, [16, 48, 128], 'zip')):
    d = os.path.join(DIST, nome); os.makedirs(d)
    json.dump(man, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    for f in files + ['icon%d.png' % i for i in icons]: shutil.copy(os.path.join(SRC, f), d)
    out = os.path.join(DIST, 'ameacas-t20-roll20-%s-%s.%s' % (nome, man['version'], ext))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(d)): z.write(os.path.join(d, f), f)
    print(out, os.path.getsize(out))
