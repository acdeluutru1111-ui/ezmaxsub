import re

with open(r'D:\ezmaxsub\app\backend\transcript_processor\node_helper.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the translate function and what it sends
# Look for the resolveEzmaxBearer function and how it builds the request
print("=== resolveEzmaxBearer ===")
bearer_matches = re.findall(r'.{0,100}resolveEzmaxBearer.{0,200}', content)
for m in bearer_matches[:3]:
    print(f'  {m}')

print("\n=== Bearer token construction ===")
# Find where bearer token is constructed
bearer_construct = re.findall(r'Bearer.{0,100}', content)
for m in bearer_construct[:5]:
    print(f'  {m}')

print("\n=== What's sent to translate endpoint ===")
# Find fetch/post calls near translate
translate_calls = re.findall(r'.{0,50}translate.{0,200}', content, re.IGNORECASE)
for m in translate_calls[:10]:
    if 'fetch' in m.lower() or 'post' in m.lower() or 'url' in m.lower() or 'header' in m.lower():
        print(f'  {m[:150]}')

print("\n=== Machine ID usage ===")
machine_matches = re.findall(r'.{0,50}machineId.{0,100}', content)
for m in machine_matches[:5]:
    print(f'  {m}')
