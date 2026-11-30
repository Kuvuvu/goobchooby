[app]

# App display name
title = Goopy's 5-Week Program

# Lowercase letters/numbers only, no spaces
package.name = goopys5weekprogram

# Reverse domain format (e.g., org.yourname)
package.domain = org.example

# Folder where main.py is located
source.dir = .

# File types to include inside the APK
source.include_exts = py,png,jpg,kv,atlas,ttf

# App version
version = 7

# Comma-separated Python dependencies (add any extra libraries your app imports)
requirements = python3==3.13.16,hostpython3==3.13.16,kivy

# Supported orientations: portrait, landscape, or all
orientation = portrait
fullscreen = 0

# Android target settings
android.minapi = 24
android.ndk = 28c
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True

# Uncomment if your app needs internet access
# android.permissions = INTERNET

[buildozer]

# 2 = full verbose logs for easier GitHub Actions debugging
log_level = 2

# Prevents interactive prompts if run inside a root container
warn_on_root = 0
