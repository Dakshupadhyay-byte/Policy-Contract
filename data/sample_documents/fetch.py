"""Fetch the pinned third-party PDFs for local evaluation without redistributing them."""
from __future__ import annotations

import hashlib
from pathlib import Path

import httpx

SOURCES = {
    "pima-sick-leave.pdf": ("https://mail.pima.edu/administration/human-resources/employee-handbook/docs/sick-leave.pdf", "2347d6861185b25316b0808387a836742e9bbafccd6e3d1de96d575caa384166"),
    "mozilla-privacy-policy.pdf": ("https://www.mozilla.org/en-US/privacy-policy.pdf", "c3de1ac73194510f521cb3a94dbca9686c65151d426c752f2bad7bafbfb40272"),
}

for filename, (url, digest) in SOURCES.items():
    path = Path(__file__).with_name(filename)
    if path.exists():
        content = path.read_bytes()
    else:
        response = httpx.get(url, follow_redirects=True, timeout=60)
        response.raise_for_status()
        content = response.content
    if not content.startswith(b"%PDF-") or hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"{filename}: source changed; review and update dataset before evaluation")
    if not path.exists():
        path.write_bytes(content)
    print(f"Verified {filename}")
