import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find where ez-upgrade-cta is shown/hidden
pattern = r'.{0,50}ez-upgrade-cta.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:5]:
    print('ez-upgrade-cta:')
    print(m[:120])
    print()

# Find where export-upgrade-btn is shown/hidden
pattern = r'.{0,50}export-upgrade-btn.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:5]:
    print('export-upgrade-btn:')
    print(m[:120])
    print()

# Find the function that toggles upgrade visibility
pattern = r'.{0,30}classList\.toggle.{0,50}hidden.{0,50}'
matches = re.findall(pattern, content)
for m in matches[:5]:
    if 'upgrade' in m.lower() or 'export' in m.lower():
        print('Toggle hidden:')
        print(m[:120])
        print()
