"""Write a fictional Codex ChatGPT-login auth.json (unsigned JWTs, fake ids)."""
import base64
import json
import sys
import time


def b64(obj):
    raw = json.dumps(obj, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


claims = {
    "email": "evidence@example.com",
    "exp": int(time.time()) + 30 * 86400,
    "https://api.openai.com/auth": {
        "chatgpt_account_id": "acc-evidence-fake",
        "chatgpt_plan_type": "plus",
        "chatgpt_user_id": "user-evidence-fake",
    },
}
jwt = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}.sig"
auth = {
    "auth_mode": "chatgpt",
    "OPENAI_API_KEY": None,
    "tokens": {
        "id_token": jwt,
        "access_token": "eyJCHATGPTACCESSFAKE." + b64(claims) + ".sig",
        "refresh_token": "rt-evidence-fake",
        "account_id": "acc-evidence-fake",
    },
    "last_refresh": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
}
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(auth, f, indent=2)
