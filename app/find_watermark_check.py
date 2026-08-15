import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the function that checks if watermark should be shown
pattern = r'function Ay\([^)]*\)\{[^}]+\}'
matches = re.findall(pattern, content)
for m in matches:
    if 'watermark' in m or 'tier' in m:
        print('Ay function:')
        print(m[:200])
        print()

# Find where Ay is called
pattern = r'.{0,30}Ay\(.{0,50}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('Ay called:')
    print(m[:100])
    print()

# Find the function that returns the watermark message
pattern = r'return e\?e\.tier==="free".{0,100}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('Watermark check:')
    print(m[:120])
    print()
