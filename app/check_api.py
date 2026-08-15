import re

with open(r'D:\ezmaxsub\app\backend\transcript_processor\node_helper.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Find potential URLs
urls = re.findall(r'https?://[^\s"\'`\)]+', content)
print("=== URLs found ===")
for url in set(urls):
    print(f'  {url}')

# Find potential API key patterns
api_keys = re.findall(r'(?:sk-|key|api_key|apikey|token|secret)[^\s"\'`\)]{10,}', content, re.IGNORECASE)
print("\n=== API Key patterns ===")
for key in set(api_keys):
    print(f'  {key[:80]}...')

# Find model names
models = re.findall(r'(?:gpt-4|gpt-3|claude|gemini|deepseek|qwen|llama|mistral|openai|anthropic)[^\s"\'`\)]*', content, re.IGNORECASE)
print("\n=== Model names ===")
for model in set(models):
    print(f'  {model}')

# Find translate/translation related strings
translate = re.findall(r'translat[^\s"\'`\)]{0,30}', content, re.IGNORECASE)
print("\n=== Translation related ===")
for t in set(translate):
    print(f'  {t}')
