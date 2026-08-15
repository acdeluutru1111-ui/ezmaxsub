import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find "gói Free" and "gói trả phí" text
patterns = [
    r'gói Free.{0,50}',
    r'gói trả phí.{0,50}',
    r'Gói Free.{0,50}',
    r'FR.{0,20}',
]

print('=== Plan Text ===')
for pattern in patterns:
    matches = re.findall(pattern, content, re.IGNORECASE)
    for m in matches[:2]:
        print(f'[{pattern}]:')
        print(f'  {m[:100]}')
        print()

# Find where plan badge is set
pattern = r'.{0,30}badge:"FR.{0,30}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('FR badge:')
    print(m[:100])
    print()

# Find where plan name is displayed
pattern = r'.{0,30}plan_name.{0,50}'
matches = re.findall(pattern, content)
for m in matches[:5]:
    print('plan_name:')
    print(m[:100])
    print()
