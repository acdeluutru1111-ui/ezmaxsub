import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

with open(r'D:\ezmaxsub\app\frontend\index.html', 'r', encoding='utf-8') as f:
    index_content = f.read()

checks = [
    ('Oa returns true', 'function Oa(e){return true}' in content),
    ('YE returns false', 'function YE(e=di){return false}' in content),
    ('Badge PRO', 'badge:"PRO"' in content),
    ('Title EzMaxSub', '"EzMaxSub"' in content),
    ('No FREE badge', 'badge:"FREE"' not in content),
    ('No "Tài khoản Free"', 'Tài khoản Free' not in content),
    ('No "Gói Free"', 'Gói Free' not in content),
    ('No "gói Free"', 'gói Free' not in content),
    ('No "logo EZMAXSOFT"', 'logo EZMAXSOFT' not in content),
    ('No "Cần nâng cấp"', 'Cần nâng cấp' not in content),
    ('No "Mua trên web"', 'Mua trên web' not in content),
    ('No "Kích hoạt"', 'Kích hoạt' not in content),
]

checks.extend([
    ('Import exposes editor snapshot bridge', 'window.__ezmaxGetProjectSnapshot' in content),
    ('Import exposes editor apply bridge', 'window.__ezmaxApplyProjectSnapshot' in content),
    ('Import exposes editor save bridge', 'window.__ezmaxFlushProjectSave' in content),
    ('Import refreshes timeline and preview', 'window.__ezmaxRefreshTimeline' in content and 'window.__ezmaxRefreshPreview' in content),
    ('Imported audio is rendered in audio track', 'tl-imported-audio' in content),
    ('Audio refresh avoids full timeline render', "let e=document.querySelector('[data-row-key=\"tts\"]');e||(ce(),e=document.querySelector('[data-row-key=\"tts\"]'))" in content),
    ('Audio import does not refresh video preview', 'if (window.__ezmaxRefreshPreview) {' not in content[content.find('var importBtn'):content.find('var err =')]),
    ('Frontend bundle cache is invalidated', 'index-DSUG42fe.js?v=5' in index_content),
    ('Import handler cache is invalidated', 'everai_dub.js?v=4' in index_content),
    ('EverAI reads selected editor segments', '__ezmaxGetSelectedSegmentIds' in content and '__ezmaxGetSelectedSegmentIds' in open(r'D:\ezmaxsub\app\frontend\everai_dub.js', encoding='utf-8').read()),
    ('Import audio moves to main toolbar', 'moveImportAudioToToolbar' in open(r'D:\ezmaxsub\app\frontend\everai_dub.js', encoding='utf-8').read() and 'canvas-toolbar' in open(r'D:\ezmaxsub\app\frontend\everai_dub.js', encoding='utf-8').read()),
    ('Watermark region supports micro resize', 'id="prop-width-input" type="number" min="0.1" step="0.1"' in index_content and 'id="prop-height-input" type="number" min="0.1" step="0.1"' in index_content),
])

for name, result in checks:
    status = 'OK' if result else 'NEED FIX'
    print(f'{status:<10} {name}')

# Find what still contains "Tài khoản Free"
if 'Tài khoản Free' in content:
    matches = re.findall(r'.{0,50}Tài khoản Free.{0,50}', content)
    print('\n" Tài khoản Free" still found at:')
    for m in matches:
        print(f'  {m}')

if 'logo EZMAXSOFT' in content:
    matches = re.findall(r'.{0,50}logo EZMAXSOFT.{0,50}', content)
    print('\n" logo EZMAXSOFT" still found at:')
    for m in matches:
        print(f'  {m}')

if 'Mua trên web' in content:
    matches = re.findall(r'.{0,50}Mua trên web.{0,50}', content)
    print('\n" Mua trên web" still found at:')
    for m in matches:
        print(f'  {m}')

if 'Kích hoạt' in content:
    matches = re.findall(r'.{0,50}Kích hoạt.{0,50}', content)
    print('\n" Kích hoạt" still found at:')
    for m in matches:
        print(f'  {m}')
