import os
import shutil
from datetime import date, datetime

from cryptography.fernet import Fernet
from flask import current_app


def _sqlite_path():
    uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
    if not uri.startswith("sqlite:///"):
        return None
    return uri.replace("sqlite:///", "", 1)


def _backup_key():
    configured = current_app.config.get("BACKUP_KEY")
    if configured:
        return configured.encode()
    key_path = os.path.join(current_app.instance_path, "backup.key")
    if os.path.exists(key_path):
        with open(key_path, "rb") as src:
            return src.read().strip()
    key = Fernet.generate_key()
    with open(key_path, "wb") as dst:
        dst.write(key)
    return key


def create_encrypted_backup():
    db_path = _sqlite_path()
    if not db_path or not os.path.exists(db_path):
        return None
    backup_dir = os.path.join(current_app.instance_path, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    encrypted_path = os.path.join(backup_dir, f"patisserie_{stamp}.db.enc")
    temp_path = encrypted_path + ".tmp"
    raw_copy = encrypted_path + ".raw"
    shutil.copy2(db_path, raw_copy)
    with open(raw_copy, "rb") as src:
        encrypted = Fernet(_backup_key()).encrypt(src.read())
    with open(temp_path, "wb") as dst:
        dst.write(encrypted)
    os.replace(temp_path, encrypted_path)
    os.remove(raw_copy)
    return encrypted_path


def daily_backup_if_needed():
    marker = os.path.join(current_app.instance_path, "last_backup.txt")
    today = date.today().isoformat()
    if os.path.exists(marker):
        with open(marker, "r", encoding="utf-8") as src:
            if src.read().strip() == today:
                return None
    path = create_encrypted_backup()
    if path:
        with open(marker, "w", encoding="utf-8") as dst:
            dst.write(today)
    return path
