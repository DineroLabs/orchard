"""Build the standalone source bundle from the archived registry and the two Dinero patches."""
import argparse
import hashlib
import io
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parent
REGISTRY = "dinero-rust-sources.tar.gz"
UPSTREAM_SHA256 = "b1361e409f6b82780c70a419a3e5c8886f393ebba2ebe5aecf83a09208d28b87"
MEMBERS = (REGISTRY, "orchard.patch", "halo2_proofs.patch", "Cargo.lock")

def pack(output):
    if hashlib.sha256((ROOT / REGISTRY).read_bytes()).hexdigest() != UPSTREAM_SHA256:
        raise ValueError("wrong registry source archive")
    # The registry is already compressed. USTAR without mtimes/owners makes
    # the outer bytes independent of zlib, the checkout path and platform.
    with tarfile.open(output, "w", format=tarfile.USTAR_FORMAT) as bundle:
        for name in MEMBERS:
            data = (ROOT / name).read_bytes()
            member = tarfile.TarInfo(name)
            member.size = len(data)
            member.mode = 0o644
            bundle.addfile(member, io.BytesIO(data))
    print(hashlib.sha256(output.read_bytes()).hexdigest(), output.name, sep="  ")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    pack(parser.parse_args().output)
