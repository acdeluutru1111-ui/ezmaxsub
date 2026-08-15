import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find other upgrade/plan related elements
patterns = [
    r'account-status-badge.{0,100}',
    r'workspace_premium.{0,50}',
    r'verified.{0,50}',
    r'plan_name.{0,50}',
    r'expires_at.{0,50}',
]

print('=== Other Plan Elements ===')
for pattern in patterns:
    matches = re.findall(pattern, content, re.IGNORECASE)
    for m in matches[:2]:
        print(f'[{pattern}]:')
        print(f'  {m[:100]}')
        print()

# Find the function that updates account status badge
pattern = r'.{0,30}account-status-badge.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('Status badge:')
    print(m[:120])
    print()
