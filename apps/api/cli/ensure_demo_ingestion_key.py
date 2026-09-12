"""Provision a local-only ingestion credential for the live demo simulator.

The raw key stays in .local (ignored by Git); apps/api/.env receives only
its hash. A separate demo hash means existing integrations keep working.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.security import generate_api_key, hash_api_key


KEY_NAME = "DEMO_INGESTION_API_KEY_HASH"


def read_assignment(path: Path, name: str) -> str | None:
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{name}="):
            return line.partition("=")[2].strip()
    return None


def upsert_assignment(path: Path, name: str, value: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    replaced = False
    output = []
    for line in lines:
        if line.startswith(f"{name}="):
            output.append(f"{name}={value}")
            replaced = True
        else:
            output.append(line)
    if not replaced:
        output.append(f"{name}={value}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(output) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo credential simulator cục bộ nếu chưa có")
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    args = parser.parse_args()

    raw = args.key_file.read_text(encoding="utf-8").strip() if args.key_file.exists() else ""
    configured_hash = read_assignment(args.env_file, KEY_NAME)
    if not raw:
        raw = generate_api_key()
        args.key_file.parent.mkdir(parents=True, exist_ok=True)
        args.key_file.write_text(raw + "\n", encoding="utf-8")
    if not configured_hash:
        upsert_assignment(args.env_file, KEY_NAME, hash_api_key(raw))

    # Do not print either the raw key or its hash: both are credentials.
    print("Local live-demo credential is ready.")


if __name__ == "__main__":
    main()
