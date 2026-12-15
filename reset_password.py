"""Offline account recovery for the local database owner."""

from getpass import getpass
import app, secrets

name = input("Local username: ")
rows = app.query("select id from users where name=?", name)
if not rows:
    raise SystemExit("Unknown user")
pw = getpass("New password: ")
if not 12 <= len(pw) <= 128 or pw != getpass("Confirm: "):
    raise SystemExit("Password length or confirmation failed")
app.query(
    "update users set password=?,version=version+1 where name=?",
    app.hashed(pw, secrets.token_hex(16)),
    name,
)
app.log(rows[0], "Offline password reset by local operator")
