[app]
title = حمو افلام
package.name = hamo
package.domain = org.hamo
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy==2.3.0,pyjnius,android,yt-dlp,certifi,openssl,arabic-reshaper
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
p4a.branch = develop
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
