"""
scripts/upload_application_emojis.py
═══════════════════════════════════════════════════════════════
Lengo — Application Emoji Uploader

Uploads every emoji defined in emojis.json to the bot's Discord
Application so they work in ANY server (not just one specific guild).

Usage:
    python scripts/upload_application_emojis.py
    python scripts/upload_application_emojis.py --force   # re-upload all

What it does:
    1. Reads emoji definitions from emojis.json
    2. Checks what's already uploaded (emojis.uploaded.json)
    3. Fetches existing application emojis from Discord API
    4. Downloads each source emoji image from Discord CDN
    5. Uploads it to the Application via Discord HTTP API
    6. Saves the new IDs to emojis.uploaded.json
    7. Next bot start: NIXO_STUDIO/emojis.py auto-picks up new IDs

If this script has never been run, the bot keeps working using
the original guild emoji IDs as fallback (from emojis.json).
═══════════════════════════════════════════════════════════════
"""

import asyncio
import json
import os
import re
import sys
from pathlib import Path

import aiohttp
from dotenv import load_dotenv

load_dotenv()

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent.parent
DEFINITIONS   = BASE_DIR / "emojis.json"
UPLOADED      = BASE_DIR / "emojis.uploaded.json"
PACK_DIR      = BASE_DIR / "emoji_pack"   # Lengo black-gold pack (tools/make_emoji_pack.py)

# ── Config ─────────────────────────────────────────────────────────────────────
BOT_TOKEN  = os.getenv("DISCORD_TOKEN") or os.getenv("TOKEN", "")
CLIENT_ID  = os.getenv("CLIENT_ID", "").strip()
if not CLIENT_ID.isdigit():
    CLIENT_ID = ""   # placeholder/galat ho to bot token se auto-detect hoga       # Discord Application ID; auto-detected when blank/placeholder
API_BASE   = os.getenv("DISCORD_API_BASE", "https://discord.com/api/v10")
FORCE      = "--force" in sys.argv

# ── Helpers ────────────────────────────────────────────────────────────────────
_EMOJI_RE = re.compile(r"^<(a)?:([A-Za-z0-9_]+):(\d+)>$")


def parse_emoji(literal: str) -> dict | None:
    m = _EMOJI_RE.match(literal)
    if not m:
        return None
    return {"animated": bool(m.group(1)), "name": m.group(2), "id": m.group(3)}


def load_json(path: Path) -> dict:
    try:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[Upload] Cannot read {path.name}: {e}")
        return {}


def save_json(path: Path, data: dict):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# ── Core uploader ──────────────────────────────────────────────────────────────

async def resolve_client_id(session: aiohttp.ClientSession) -> str:
    """Resolve the application ID from the bot user when CLIENT_ID is not configured."""
    global CLIENT_ID
    if CLIENT_ID:
        return CLIENT_ID

    url = f"{API_BASE}/users/@me"
    async with session.get(url) as r:
        if r.status != 200:
            text = await r.text()
            raise RuntimeError(f"Could not auto-detect bot application ID ({r.status}): {text}")
        data = await r.json()
        detected = str(data.get("id", "")).strip()
        if not detected:
            raise RuntimeError("Discord did not return the bot user ID.")
        CLIENT_ID = detected
        print(f"[Upload] Auto-detected Application ID: {CLIENT_ID}")
        return CLIENT_ID


async def fetch_existing(session: aiohttp.ClientSession) -> dict[str, dict]:
    """Return {emoji_name: emoji_object} for existing application emojis."""
    url = f"{API_BASE}/applications/{CLIENT_ID}/emojis"
    async with session.get(url) as r:
        if r.status != 200:
            text = await r.text()
            print(f"[Upload] Failed to fetch existing emojis ({r.status}): {text}")
            print("[Upload] Check: token sahi hai? CLIENT_ID sahi (ya blank)?")
            return {}
        data = await r.json()
        items = data.get("items", [])
        return {item["name"]: item for item in items}


async def download_as_data_uri(session: aiohttp.ClientSession, emoji_id: str, animated: bool) -> str | None:
    ext = "gif" if animated else "png"
    url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}"
    async with session.get(url) as r:
        if r.status != 200:
            print(f"[Upload] CDN download failed for {emoji_id}: HTTP {r.status}")
            return None
        raw    = await r.read()
        mime   = "image/gif" if animated else "image/png"
        import base64
        b64    = base64.b64encode(raw).decode()
        return f"data:{mime};base64,{b64}"


def local_file(key: str):
    for ext in ("gif", "png"):
        p = PACK_DIR / f"{key}.{ext}"
        if p.exists():
            return p
    return None


def file_to_data_uri(path: Path) -> str:
    import base64
    mime = "image/gif" if path.suffix == ".gif" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


async def upload_emoji(session: aiohttp.ClientSession, name: str, data_uri: str) -> dict | None:
    url  = f"{API_BASE}/applications/{CLIENT_ID}/emojis"
    body = {"name": name, "image": data_uri}
    headers = {"Content-Type": "application/json"}
    for _ in range(5):
        async with session.post(url, json=body, headers=headers) as r:
            if r.status == 429:
                try:
                    wait = float((await r.json()).get("retry_after", 5))
                except Exception:
                    wait = 5
                print(f"[Upload] Rate limited, waiting {wait:.1f}s…")
                await asyncio.sleep(wait + 0.5)
                continue
            if r.status not in (200, 201):
                text = await r.text()
                print(f"[Upload] Upload failed for '{name}' ({r.status}): {text}")
                return None
            return await r.json()
    return None


async def run():
    print("═" * 55)
    print("  Lengo — Application Emoji Uploader")
    print("═" * 55)

    if not BOT_TOKEN:
        print("[Upload] ERROR: DISCORD_TOKEN not set in .env")
        sys.exit(1)
    definitions = load_json(DEFINITIONS)
    uploaded    = load_json(UPLOADED)

    headers = {
        "Authorization": f"Bot {BOT_TOKEN}",
        "User-Agent":    "NIXO_STUDIOBot/1.0 (upload script)",
    }

    async with aiohttp.ClientSession(headers=headers) as session:

        try:
            await resolve_client_id(session)
        except Exception as exc:
            print(f"[Upload] ERROR: {exc}")
            sys.exit(1)

        existing = await fetch_existing(session)
        print(f"[Upload] Found {len(existing)} existing application emoji(s).")

        seen_source: dict[str, dict] = {}   # source_id → result dict
        uploaded_count = skipped = failed = reused = 0

        for key, literal in definitions.items():
            if key.startswith("_"):
                continue

            # ── Lengo emoji pack (local file) — CDN se pehle ──
            lf = local_file(key)
            if lf:
                if not FORCE and uploaded.get(key, {}).get("id"):
                    skipped += 1
                    continue
                app_name = ("lg_" + key.lower())[:32]
                if app_name in existing:
                    ex = existing[app_name]
                    uploaded[key] = {"name": ex["name"], "id": ex["id"], "animated": bool(ex.get("animated", False))}
                    reused += 1
                    continue
                print(f"[Upload] Uploading {key} ({lf.name})…")
                created = await upload_emoji(session, app_name, file_to_data_uri(lf))
                if not created:
                    failed += 1
                    continue
                uploaded[key] = {"name": created["name"], "id": created["id"], "animated": bool(created.get("animated", False))}
                existing[created["name"]] = created
                uploaded_count += 1
                await asyncio.sleep(0.75)
                continue

            parsed = parse_emoji(literal) if isinstance(literal, str) else None
            if not parsed:
                skipped += 1
                continue

            # Already cached — skip unless --force
            if not FORCE and uploaded.get(key, {}).get("id"):
                skipped += 1
                continue

            # Same source id already processed this run — reuse result
            if parsed["id"] in seen_source:
                uploaded[key] = seen_source[parsed["id"]]
                reused += 1
                continue

            # App already has this emoji name — reuse existing
            if parsed["name"] in existing:
                ex = existing[parsed["name"]]
                result = {
                    "name":     ex["name"],
                    "id":       ex["id"],
                    "animated": bool(ex.get("animated", False)),
                }
                uploaded[key]              = result
                seen_source[parsed["id"]]  = result
                reused += 1
                continue

            # Download + upload
            print(f"[Upload] Uploading {key} ({parsed['name']})…")
            data_uri = await download_as_data_uri(session, parsed["id"], parsed["animated"])
            if not data_uri:
                failed += 1
                continue

            created = await upload_emoji(session, parsed["name"], data_uri)
            if not created:
                failed += 1
                continue

            result = {
                "name":     created["name"],
                "id":       created["id"],
                "animated": bool(created.get("animated", False)),
            }
            uploaded[key]              = result
            seen_source[parsed["id"]]  = result
            existing[created["name"]]  = created
            uploaded_count += 1

            # Rate-limit courtesy delay
            await asyncio.sleep(0.75)

    save_json(UPLOADED, uploaded)

    print("─" * 55)
    print(f"  Uploaded : {uploaded_count}")
    print(f"  Reused   : {reused}")
    print(f"  Skipped  : {skipped}")
    print(f"  Failed   : {failed}")
    print(f"  Saved    → {UPLOADED.relative_to(BASE_DIR)}")

    if failed:
        print("\n  ⚠  Some emojis failed. Bot will use original IDs as fallback.")
    else:
        print("\n  ✅  All emojis uploaded! Restart the bot to use new IDs.")
    print("═" * 55)


if __name__ == "__main__":
    asyncio.run(run())
