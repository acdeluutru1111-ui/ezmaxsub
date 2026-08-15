import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the vT object that contains the upgrade modal
pattern = r'vT=\{title:"Cần nâng cấp"[^}]+\}'
matches = re.findall(pattern, content)
for m in matches:
    print('vT object:')
    print(m[:200])
    print()

# Find where vT is used
pattern = r'.{0,50}vT.{0,100}'
matches = re.findall(pattern, content)
for m in matches[:5]:
    if 'title' in m or 'message' in m or 'Nâng cấp' in m:
        print('vT used:')
        print(m[:150])
        print()

# Find the function that blocks SRT export
pattern = r'function.*export.*srt.*\{[^}]+\}'
matches = re.findall(pattern, content, re.IGNORECASE)
for m in matches[:3]:
    print('Export SRT function:')
    print(m[:150])
    print()
