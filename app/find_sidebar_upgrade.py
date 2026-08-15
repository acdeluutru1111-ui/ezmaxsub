import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find sidebar upgrade button
patterns = [
    r'sidebar-tab.{0,50}',
    r'Nâng cấp.{0,50}button',
    r'upgrade.*?btn.{0,50}',
    r'ez-upgrade.{0,50}',
]

print('=== Sidebar Upgrade Elements ===')
for pattern in patterns:
    matches = re.findall(pattern, content, re.IGNORECASE)
    for m in matches[:2]:
        print(f'[{pattern}]:')
        print(f'  {m[:100]}')
        print()

# Find the function that shows upgrade in sidebar
pattern = r'.{0,30}Nâng cấp.{0,30}'
matches = re.findall(pattern, content)
for m in matches[:5]:
    if 'sidebar' in m.lower() or 'tab' in m.lower() or 'button' in m.lower():
        print('Sidebar upgrade:')
        print(m[:100])
        print()
