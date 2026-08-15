import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the export-upgrade-btn handling
pattern = r'.{0,30}export-upgrade-btn.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('export-upgrade-btn:')
    print(m[:120])
    print()

# Find the ez-upgrade-cta handling
pattern = r'.{0,30}ez-upgrade-cta.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('ez-upgrade-cta:')
    print(m[:120])
    print()

# Find the function that handles upgrade button click
pattern = r'function bT\(\)\{[^}]+\}'
matches = re.findall(pattern, content)
for m in matches:
    print('bT function:')
    print(m[:200])
    print()
