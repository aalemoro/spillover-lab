# -*- mode: python ; coding: utf-8 -*-
#
# PyInstaller spec for the macOS app bundle of SpilloverLab:
#
#     pyinstaller --noconfirm packaging/macos/SpilloverLab.spec
#
# builds dist/SpilloverLab.app from run_app.py, with the demo panel and the
# window icon inside it. packaging/macos/build_appstore.sh runs this, then
# signs and packages the bundle for the Mac App Store.
#
# Before a store build, set BUNDLE_ID to the App ID registered in the
# developer portal (docs/APP_STORE_SUBMISSION.md, steps 1 and 4).
import os

BUNDLE_ID = "com.CHANGE-ME.spilloverlab"
VERSION = "0.1.0"

ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))

a = Analysis(
    [os.path.join(ROOT, "run_app.py")],
    pathex=[os.path.join(ROOT, "src")],
    datas=[
        (os.path.join(ROOT, "src", "spilloverlab", "app", "assets"), "spilloverlab/app/assets"),
    ],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SpilloverLab",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="SpilloverLab")

app = BUNDLE(
    coll,
    name="SpilloverLab.app",
    icon=os.path.join(ROOT, "assets", "icon.icns"),
    bundle_identifier=BUNDLE_ID,
    version=VERSION,
    info_plist={
        "CFBundleDisplayName": "SpilloverLab",
        "CFBundleVersion": VERSION,
        "LSApplicationCategoryType": "public.app-category.finance",
        "NSHighResolutionCapable": True,
        # The app has no network code and no encryption of its own.
        "ITSAppUsesNonExemptEncryption": False,
    },
)
