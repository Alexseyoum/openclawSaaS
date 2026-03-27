#!/usr/bin/env python3
import os
import sys
import json
import base64
import secrets
from datetime import datetime, timezone

import psycopg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


DATABASE_URL = os.environ["TESFA_DATABASE_URL"]
MASTER_KEY_HEX = os.environ["TESFA_VAULT_MASTER_KEY"]
KEY_VERSION = os.environ.get("TESFA_VAULT_KEY_VERSION", "v1")

MASTER_KEY = bytes.fromhex(MASTER_KEY_HEX)
if len(MASTER_KEY) != 32:
    raise RuntimeError("TESFA_VAULT_MASTER_KEY must be 32 bytes encoded as 64 hex chars")


def encrypt_secret(plaintext: str) -> str:
    aesgcm = AESGCM(MASTER_KEY)
    nonce = secrets.token_bytes(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("ascii")


def decrypt_secret(payload_b64: str) -> str:
    raw = base64.b64decode(payload_b64.encode("ascii"))
    nonce = raw[:12]
    ciphertext = raw[12:]
    aesgcm = AESGCM(MASTER_KEY)
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")


def upsert_user(cur, telegram_user_id: str, display_name: str | None):
    cur.execute(
        """
        insert into tesfa_agent.users (telegram_user_id, display_name)
        values (%s, %s)
        on conflict (telegram_user_id)
        do update set display_name = excluded.display_name, updated_at = now()
        returning id, telegram_user_id, display_name
        """,
        (telegram_user_id, display_name),
    )
    return cur.fetchone()


def upsert_linked_account(cur, user_id: str, provider: str, external_account_id: str | None, account_label: str | None):
    cur.execute(
        """
        select id
        from tesfa_agent.linked_accounts
        where user_id = %s and provider = %s and coalesce(external_account_id, '') = coalesce(%s, '')
        """,
        (user_id, provider, external_account_id),
    )
    row = cur.fetchone()
    if row:
        cur.execute(
            """
            update tesfa_agent.linked_accounts
            set account_label = %s, status = 'active', updated_at = now()
            where id = %s
            returning id, user_id, provider, external_account_id, account_label, status
            """,
            (account_label, row["id"]),
        )
        return cur.fetchone()

    cur.execute(
        """
        insert into tesfa_agent.linked_accounts (user_id, provider, external_account_id, account_label)
        values (%s, %s, %s, %s)
        returning id, user_id, provider, external_account_id, account_label, status
        """,
        (user_id, provider, external_account_id, account_label),
    )
    return cur.fetchone()


def store_secret(cur, linked_account_id: str, secret_type: str, plaintext: str, expires_at: str | None):
    ciphertext = encrypt_secret(plaintext)
    cur.execute(
        """
        insert into tesfa_agent.secrets (linked_account_id, secret_type, ciphertext, key_version, expires_at)
        values (%s, %s, %s, %s, %s)
        returning id, linked_account_id, secret_type, key_version, created_at
        """,
        (linked_account_id, secret_type, ciphertext, KEY_VERSION, expires_at),
    )
    return cur.fetchone()


def get_active_secret(cur, telegram_user_id: str, provider: str, secret_type: str = "access_token"):
    cur.execute(
        """
        select
          s.id as secret_id,
          s.ciphertext,
          s.key_version,
          la.id as linked_account_id,
          la.account_label,
          la.external_account_id
        from tesfa_agent.secrets s
        join tesfa_agent.linked_accounts la on la.id = s.linked_account_id
        join tesfa_agent.users u on u.id = la.user_id
        where u.telegram_user_id = %s
          and la.provider = %s
          and s.secret_type = %s
          and la.status = 'active'
          and s.revoked_at is null
        order by s.created_at desc
        limit 1
        """,
        (telegram_user_id, provider, secret_type),
    )
    row = cur.fetchone()
    if not row:
        return None

    cur.execute(
        "update tesfa_agent.secrets set last_used_at = now() where id = %s",
        (row["secret_id"],),
    )

    return {
        "status": "ok",
        "provider": provider,
        "linked_account_id": row["linked_account_id"],
        "account_label": row["account_label"],
        "external_account_id": row["external_account_id"],
        "token": decrypt_secret(row["ciphertext"]),
    }


def connect_provider(provider: str, telegram_user_id: str, display_name: str, account_label: str, token: str, external_account_id: str | None):
    with psycopg.connect(DATABASE_URL, row_factory=psycopg.rows.dict_row) as conn:
        with conn.cursor() as cur:
            user = upsert_user(cur, telegram_user_id, display_name)
            linked = upsert_linked_account(cur, user["id"], provider, external_account_id, account_label)
            secret = store_secret(cur, linked["id"], "access_token", token, None)
            conn.commit()
            return {
                "status": "ok",
                "provider": provider,
                "user": user,
                "linked_account": linked,
                "secret": {
                    "id": secret["id"],
                    "secret_type": secret["secret_type"],
                    "key_version": secret["key_version"],
                    "created_at": secret["created_at"].isoformat() if hasattr(secret["created_at"], "isoformat") else str(secret["created_at"]),
                },
            }


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: vault_helper.py <connect_github|connect_vercel|connect_x|get_token> ...")

    cmd = sys.argv[1]

    if cmd in {"connect_github", "connect_vercel", "connect_x"}:
        if len(sys.argv) < 6:
            raise SystemExit("usage: vault_helper.py connect_github|connect_vercel|connect_x <telegram_user_id> <display_name> <account_label> <token> [external_account_id]")

        if cmd == "connect_github":
            provider = "github"
        elif cmd == "connect_vercel":
            provider = "vercel"
        else:
            provider = "x"
        telegram_user_id = sys.argv[2]
        display_name = sys.argv[3]
        account_label = sys.argv[4]
        token = sys.argv[5]
        external_account_id = sys.argv[6] if len(sys.argv) > 6 else None

        result = connect_provider(provider, telegram_user_id, display_name, account_label, token, external_account_id)
        print(json.dumps(result, default=str, indent=2))
        return

    if cmd == "get_token":
        if len(sys.argv) < 4:
            raise SystemExit("usage: vault_helper.py get_token <telegram_user_id> <provider>")

        telegram_user_id = sys.argv[2]
        provider = sys.argv[3]

        with psycopg.connect(DATABASE_URL, row_factory=psycopg.rows.dict_row) as conn:
            with conn.cursor() as cur:
                result = get_active_secret(cur, telegram_user_id, provider)
                conn.commit()

        if not result:
            print(json.dumps({"status": "not_found"}, indent=2))
            return

        print(json.dumps(result, indent=2, default=str))
        return

    raise SystemExit(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
