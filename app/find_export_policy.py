import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the function that checks export policy and shows watermark warning
pattern = r'function of\([^)]*\)\{[^}]+\}'
matches = re.findall(pattern, content)
for m in matches:
    if 'watermark' in m or 'logo' in m or 'Free' in m:
        print('of function:')
        print(m[:200])
        print()

# Find where of is called
pattern = r'.{0,30}of\(e\.export_policy\).{0,50}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('of called:')
    print(m[:100])
    print()

# Find the function that renders export warning
pattern = r'.{0,30}watermark_profile.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('watermark_profile:')
    print(m[:120])
    print()
