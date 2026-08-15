import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find upgrade/plan related messages
patterns = [
    r'Cần nâng cấp.{0,50}',
    r'Nâng cấp.{0,50}',
    r'gói Free.{0,50}',
    r'gói trả phí.{0,50}',
    r'export-subs-btn.{0,100}',
    r'ez-upgrade-cta.{0,100}',
    r'account-plans.{0,100}',
    r'account-buy-btn.{0,100}',
]

print('=== Upgrade UI Elements ===')
for pattern in patterns:
    matches = re.findall(pattern, content, re.IGNORECASE)
    for m in matches[:2]:
        print(f'[{pattern}]:')
        print(f'  {m[:100]}')
        print()
