[app]

title = حمو أفلام
package.name = hamo
package.domain = org.hamo

source.dir = .
source.include_exts = py,png,jpg,kv,json,ttf
version = 1.0

requirements = python3,kivy==2.2.1,pyjnius,android,yt-dlp,certifi,charset-normalizer==2.1.1,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = armeabi-v7a, arm64-v8a

p4a.branch = v2024.01.21
android.accept_sdk_license = True

[buildozer]

log_level = 2
warn_on_root = 1
