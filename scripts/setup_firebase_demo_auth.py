"""
CareBridge - Controlled Synthetic Firebase Auth Provisioning Utility
Creates or updates synthetic testing accounts and custom claims.
Strictly non-sensitive: does not print passwords, tokens, or private keys.
"""

import sys
import os

# Add workspace root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

SYNTHETIC_USERS = [
    {
        "uid": "synth-patient-a",
        "email": "synth.patient.a@carebridge.test",
        "display_name": "Synthetic Patient Alice",
        "claims": {
            "role": "PATIENT",
            "patient_id": "PT-SYNTH-ALICE",
        },
    },
    {
        "uid": "synth-patient-b",
        "email": "synth.patient.b@carebridge.test",
        "display_name": "Synthetic Patient Bob",
        "claims": {
            "role": "PATIENT",
            "patient_id": "PT-SYNTH-BOB",
        },
    },
    {
        "uid": "synth-coordinator-01",
        "email": "synth.coordinator@carebridge.test",
        "display_name": "Synthetic Care Coordinator",
        "claims": {
            "role": "COORDINATOR",
        },
    },
    {
        "uid": "synth-reviewer-01",
        "email": "synth.reviewer@carebridge.test",
        "display_name": "Synthetic Clinical Reviewer",
        "claims": {
            "role": "REVIEWER",
        },
    },
    {
        "uid": "synth-admin-01",
        "email": "synth.admin@carebridge.test",
        "display_name": "Synthetic System Admin",
        "claims": {
            "role": "ADMIN",
        },
    },
]


def setup_auth_users():
    from backend.app.config import get_settings
    from backend.app.integrations.firebase import init_firebase, _firebase_initialized

    settings = get_settings()
    init_firebase()

    if not _firebase_initialized:
        print("[SETUP] Firebase Admin credential not provisioned.")
        print(f"[SETUP] Expected key at: {settings.credentials_path or 'backend/serviceAccountKey.json'}")
        print("[SETUP] Skipping live cloud user provisioning until credential is provided.")
        return False

    import firebase_admin
    from firebase_admin import auth

    print(f"[SETUP] Connecting to Firebase Auth for project '{settings.FIREBASE_PROJECT_ID}'...")

    for spec in SYNTHETIC_USERS:
        uid = spec["uid"]
        email = spec["email"]
        claims = spec["claims"]
        display_name = spec["display_name"]

        try:
            user = auth.get_user(uid)
            print(f"[EXISTS] User '{uid}' ({email}) found.")
        except firebase_admin.exceptions.NotFoundError:
            # Generate a temporary, non-deterministic random password for initial creation
            import secrets
            import string
            alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
            rand_pwd = "".join(secrets.choice(alphabet) for _ in range(20))
            user = auth.create_user(
                uid=uid,
                email=email,
                display_name=display_name,
                password=rand_pwd,
                email_verified=True,
            )
            print(f"[CREATED] Synthetic user '{uid}' ({email}) registered.")
        except Exception as e:
            print(f"[ERROR] Failed checking user '{uid}': {e}")
            continue

        # Set custom claims
        try:
            auth.set_custom_user_claims(uid, claims)
            print(f"[CLAIMS] Custom claims applied for '{uid}': {claims}")
        except Exception as e:
            print(f"[ERROR] Failed setting custom claims for '{uid}': {e}")

    print("\n[SUCCESS] Synthetic authentication users and claims setup complete.")
    return True


if __name__ == "__main__":
    success = setup_auth_users()
    sys.exit(0 if success else 1)
