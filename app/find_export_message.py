import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the function that generates export message
pattern = r'watermark_profile!==null\?`Xuất video.{0,100}'
matches = re.findall(pattern, content)
for m in matches:
    print('Export message with watermark:')
    print(m[:150])
    print()

# Find the function that generates export message without watermark
pattern = r'`Xuất video tối đa.{0,50}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('Export message:')
    print(m[:100])
    print()

# Find the complete function
pattern = r'return e\?e\.tier==="free"\|\|.{0,200}'
matches = re.findall(pattern, content)
for m in matches:
    print('Complete function:')
    print(m[:200])
    print()
