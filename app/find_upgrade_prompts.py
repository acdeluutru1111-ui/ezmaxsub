import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find remaining upgrade prompts
patterns = [
    r'Nâng cấp để.{0,50}',
    r'nâng cấp để.{0,50}',
    r'logo EZMAXSOFT.{0,50}',
    r'có logo.{0,50}',
    r'watermark.{0,50}',
    r'max_output_duration.{0,50}',
]

print('=== Remaining Upgrade Prompts ===')
for pattern in patterns:
    matches = re.findall(pattern, content, re.IGNORECASE)
    for m in matches[:2]:
        print(f'[{pattern}]:')
        print(f'  {m[:100]}')
        print()
