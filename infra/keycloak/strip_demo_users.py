"""Realm file for servers: the realm without the local demo users (SCRUM-240).

The realm file in import/ creates demo@ and admin@bizpartnercheck.local for local
development; their passwords are in the README, and admin@ is a platform admin. On a
server anyone can reach they must never exist, so compose.deploy.yml runs this script
before Keycloak starts and gives Keycloak only its output.

    python strip_demo_users.py <folder with realm files> <output folder>

Removed: every user with a password (people). Kept: the service accounts of the
API clients, which the backend needs. Real users register themselves (/register).
"""

import json
import sys
from pathlib import Path


def without_demo_users(realm: dict) -> dict:
    users = realm.get("users") or []
    kept = [u for u in users if u.get("serviceAccountClientId")]
    return {**realm, "users": kept}


def main(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for old in target.glob("*.json"):
        old.unlink()
    for path in sorted(source.glob("*.json")):
        realm = json.loads(path.read_text(encoding="utf-8"))
        removed = len(realm.get("users") or []) - len(
            without_demo_users(realm)["users"]
        )
        (target / path.name).write_text(
            json.dumps(without_demo_users(realm), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"{path.name}: {removed} demo user(s) left out")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
