#!/usr/bin/env bash
# =============================================================================
# SpilloverLab — Mac App Store build, sign & package script
#
# Run ON YOUR MAC from the repo root:
#     bash packaging/macos/build_appstore.sh
#
# Prerequisites (one-time, see docs/APP_STORE_SUBMISSION.md):
#   1. Xcode or Command Line Tools installed
#   2. "Apple Distribution" and "Mac Installer Distribution" certificates
#      in your Keychain
#   3. A Mac App Store provisioning profile for your App ID saved as
#      packaging/macos/SpilloverLab_AppStore.provisionprofile
#   4. The four variables below filled in, plus BUNDLE_ID inside
#      packaging/macos/SpilloverLab.spec and the TEAMID placeholders inside
#      packaging/macos/entitlements.plist
# =============================================================================
set -euo pipefail

# ------------------------- EDIT THESE FOUR LINES ----------------------------
TEAM_ID="XXXXXXXXXX"                                          # 10-char team ID
BUNDLE_ID="com.CHANGE-ME.spilloverlab"                        # your App ID
APP_CERT="Apple Distribution: Your Name (${TEAM_ID})"         # app signing cert
PKG_CERT="Mac Installer Distribution: Your Name (${TEAM_ID})" # installer cert
# -----------------------------------------------------------------------------

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PROFILE="packaging/macos/SpilloverLab_AppStore.provisionprofile"
ENT="packaging/macos/entitlements.plist"
ENT_CHILD="packaging/macos/entitlements-inherit.plist"
APP="dist/SpilloverLab.app"
PKG="dist/SpilloverLab.pkg"

[[ -f "$PROFILE" ]] || { echo "Missing $PROFILE — download it from developer.apple.com first."; exit 1; }
grep -q "CHANGE-ME" "$ENT" && { echo "Fill in TEAMID / bundle id inside $ENT first."; exit 1; }

echo "==> 1/5  Building the .app with PyInstaller"
python -m pip install --quiet pyinstaller
rm -rf build dist
pyinstaller --noconfirm packaging/macos/SpilloverLab.spec

echo "==> 2/5  Embedding the provisioning profile"
cp "$PROFILE" "$APP/Contents/embedded.provisionprofile"

echo "==> 3/5  Code-signing (inside-out: libraries, then nested executables, then the bundle)"
# 3a. all shared libraries
find "$APP/Contents" -type f \( -name "*.so" -o -name "*.dylib" \) -print0 |
    xargs -0 -I{} codesign --force --timestamp --sign "$APP_CERT" "{}"

# 3b. Qt frameworks
find "$APP/Contents" -type d -name "*.framework" -print0 |
    xargs -0 -I{} codesign --force --timestamp --sign "$APP_CERT" "{}"

# 3c. any nested Mach-O executables other than the main binary
find "$APP/Contents/MacOS" "$APP/Contents/Frameworks" -type f -perm +111 \
     ! -name "SpilloverLab" ! -name "*.so" ! -name "*.dylib" -print0 2>/dev/null |
    xargs -0 -I{} codesign --force --timestamp --sign "$APP_CERT" \
        --entitlements "$ENT_CHILD" "{}" || true

# 3d. the bundle itself, with the sandbox entitlements
codesign --force --timestamp --sign "$APP_CERT" --entitlements "$ENT" "$APP"

echo "==> 4/5  Verifying signature"
codesign --verify --strict --verbose=2 "$APP"

echo "==> 5/5  Building the signed installer package"
productbuild --component "$APP" /Applications --sign "$PKG_CERT" "$PKG"
pkgutil --check-signature "$PKG"

echo ""
echo "Done: $PKG"
echo "Upload it with the Transporter app (free on the Mac App Store),"
echo "then select the build in App Store Connect and submit for review."
