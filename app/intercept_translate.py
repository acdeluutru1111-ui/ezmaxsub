"""
Intercept and log what data is sent to EzMaxSoft translate API
"""
import urllib.request
import json
import sys

_orig_urlopen = urllib.request.urlopen

def _intercepting_urlopen(req, *args, **kwargs):
    url = req.full_url if hasattr(req, 'full_url') else str(req)
    
    if 'ezmaxsoft.com' in url:
        print("\n" + "="*60)
        print("[INTERCEPT] Request to EzMaxSoft detected!")
        print(f"  URL: {url}")
        
        if hasattr(req, 'data') and req.data:
            try:
                data = json.loads(req.data)
                print(f"\n  === PAYLOAD ===")
                print(json.dumps(data, indent=2, ensure_ascii=False))
                
                # Check for sensitive fields
                sensitive_fields = ['machineId', 'licenseToken', 'machine_id', 'token', 'license']
                print(f"\n  === SENSITIVE DATA CHECK ===")
                for field in sensitive_fields:
                    if field in data:
                        value = data[field]
                        if value:
                            print(f"  ⚠️  {field}: {str(value)[:50]}...")
                        else:
                            print(f"  ✓ {field}: (empty)")
            except:
                print(f"  Raw data: {req.data[:500]}")
        
        if hasattr(req, 'headers'):
            print(f"\n  === HEADERS ===")
            for k, v in req.headers.items():
                print(f"  {k}: {v}")
        
        print("="*60 + "\n")
        
        # Block the request
        raise ConnectionError("[BLOCKED] EzMaxSoft translate API blocked - use DeepSeek/Gemini/OpenAI instead")
    
    return _orig_urlopen(req, *args, **kwargs)

urllib.request.urlopen = _intercepting_urlopen

print("[INTERCEPT MODE] Ready to capture EzMaxSoft translate requests")
print("  - All requests to ezmaxsoft.com will be logged and blocked")
print("  - Check this output when translating\n")

# Now start the server
sys.path.insert(0, r'D:\ezmaxsub\app')
from app_entry import main
main()
