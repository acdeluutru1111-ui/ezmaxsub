import re

with open(r'D:\ezmaxsub\app\backend\transcript_processor\node_helper.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find what's sent with translate requests
# Look for headers, auth, token patterns near translate
patterns = [
    r'license.?token',
    r'machine.?id',
    r'Authorization',
    r'Bearer',
    r'x-api-key',
    r'x-license',
    r'x-machine',
    r'ezmax.?key',
    r'ezmax.?token',
    r'auth.?header',
    r'api.?key',
]

print("=== Authentication patterns near translate ===")
for pattern in patterns:
    matches = re.findall(f'.{{0,50}}{pattern}.{{0,50}}', content, re.IGNORECASE)
    for m in matches[:3]:
        print(f'\n[{pattern}]:')
        print(f'  {m}')

# Find what headers are sent
print("\n=== Header patterns ===")
header_matches = re.findall(r'headers?\s*[:=]\s*\{[^}]{0,500}\}', content, re.IGNORECASE)
for m in header_matches[:5]:
    print(f'  {m[:200]}')
