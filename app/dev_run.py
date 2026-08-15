import os
import sys

os.environ["EZMAXSUB_LICENSE_DEV_PLAN"] = "monthly"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Disable session token enforcement for dev mode (no Tauri shell)
from backend.core import security
security._REQUIRE_TOKEN = False

# Disable frozen flag so dev override works (IS_FROZEN blocks _dev_override)
from backend.core import license
license.IS_FROZEN = False

# Fake shell attestation so export_policy grants "paid" tier (no duration/watermark limits)
from backend.core import shell_attest
shell_attest.export_authority = lambda: True
shell_attest.is_attested = lambda: True

# Fake manifest digest so Node pipeline trusts the export grant
_manifest_hash = shell_attest._local_manifest_sha256()
shell_attest.attested_manifest_sha256 = lambda: _manifest_hash

# Provide dummy license token so export_grant.mint() can seal grants without a real Ed25519 token
from backend.services import export_grant
export_grant.license_token = lambda: 'dev-override-dummy-token-for-testing'

# Skip runtime binary integrity check (no Tauri shell = no attested hashes)
from backend.core import node_bridge
node_bridge.assert_pipeline_integrity = lambda *a, **kw: node_bridge._LockedFiles()

from main_patched import main

if __name__ == "__main__":
    main()
