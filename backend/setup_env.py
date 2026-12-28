from pathlib import Path
import secrets, os

os.umask(0o077)
if not Path(".env").exists():
    text = Path(".env.example").read_text()
    for key, value in dict(
        ADMIN_EMAIL="review@example.com",
        ADMIN_PASSWORD=secrets.token_urlsafe(18),
        JWT_SECRET_KEY=secrets.token_hex(32),
    ).items():
        text = text.replace(key + "=", key + "=" + value)
    with open(".env", "x") as out:
        out.write(text)
    print(
        "Created local configuration. Read admin credentials privately in backend/.env."
    )
else:
    print("Existing .env preserved.")
