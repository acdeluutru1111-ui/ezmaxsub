import re

with open(r'D:\ezmaxsub\app\frontend\assets\index-DSUG42fe.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find "Tài khoản Free" text
pattern = r'Tài khoản Free.{0,50}'
matches = re.findall(pattern, content)
for m in matches:
    print('"Tài khoản Free":')
    print(m[:100])
    print()

# Find where account title is set
pattern = r'.{0,30}textContent=r\?r\.title.{0,50}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('Account title:')
    print(m[:100])
    print()

# Find the function that sets account title
pattern = r'.{0,30}title:"Tài khoản Free".{0,50}'
matches = re.findall(pattern, content)
for m in matches[:3]:
    print('Account title object:')
    print(m[:100])
    print()
