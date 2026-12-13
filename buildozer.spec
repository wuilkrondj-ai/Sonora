[app]
title = Sonora
package.name = sonora
package.domain = org.sonora.musica
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,mp3,wav,ogg
version = 1.0.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.permissions = READ_EXTERNAL_STORAGE,READ_MEDIA_AUDIO,WAKE_LOCK
android.api = 33
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
