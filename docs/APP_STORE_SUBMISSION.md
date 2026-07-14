# 🍎 Publishing SpilloverLab to the Mac App Store

A start-to-finish walkthrough. Everything here happens **on your Mac** with your
Apple Developer account. Budget ~45 minutes the first time; minutes afterwards.

---

## 0. Prerequisites

- An active Apple Developer Program membership
- Xcode installed from the App Store (needed once, for certificate management),
  or at minimum the Command Line Tools: `xcode-select --install`
- [Transporter](https://apps.apple.com/app/transporter/id1450874784) (free, for uploading builds)
- This repo cloned locally with Python 3.10+ and `pip install -e .` working

## 1. Register the App ID

1. Go to [developer.apple.com/account](https://developer.apple.com/account) → **Certificates, Identifiers & Profiles** → **Identifiers** → **+**
2. Choose **App IDs** → **App**, description `SpilloverLab`, Bundle ID **explicit**, e.g. `com.yourlastname.spilloverlab`
3. No capabilities need to be enabled. Register.

## 2. Create the two distribution certificates

In Xcode: **Settings → Accounts →** *your Apple ID* **→ Manage Certificates → +** and create:

- **Apple Distribution** (signs the app)
- **Mac Installer Distribution** (signs the `.pkg`)

They land in your Keychain automatically. Check their exact names with:

```bash
security find-identity -v -p codesigning
```

## 3. Create the provisioning profile

1. Portal → **Profiles** → **+** → under *Distribution* pick **Mac App Store Connect**
2. Select your App ID, then your Apple Distribution certificate
3. Name it `SpilloverLab AppStore`, download, and save it into the repo as:
   `packaging/macos/SpilloverLab_AppStore.provisionprofile`

## 4. Fill in the placeholders

Three files contain `CHANGE-ME` / `TEAMID` / `XXXXXXXXXX` markers
(your 10-character Team ID is shown at the top-right of the developer portal):

| File | What to edit |
|---|---|
| `packaging/macos/SpilloverLab.spec` | `BUNDLE_ID` |
| `packaging/macos/entitlements.plist` | `TEAMID` (twice) and the bundle ID |
| `packaging/macos/build_appstore.sh` | `TEAM_ID`, `BUNDLE_ID`, the two certificate names |

## 5. Build, sign, package

```bash
bash packaging/macos/build_appstore.sh
```

The script builds `SpilloverLab.app` with PyInstaller, embeds the provisioning
profile, signs every library and executable inside-out with the sandbox
entitlements, verifies the signature, and produces a signed
`dist/SpilloverLab.pkg`.

> ℹ️ A Mac App Store–signed app is **not meant to launch directly** from
> `dist/` on your own machine — that's normal. To test the app itself, keep
> using `python run_app.py`. To test the exact store build, use TestFlight
> after uploading.

## 6. Create the App Store Connect listing

[appstoreconnect.apple.com](https://appstoreconnect.apple.com) → **My Apps → + → New App**:

- **Platform**: macOS · **Name**: `SpilloverLab` (if taken, e.g. `SpilloverLab — Market Analytics`)
- **Bundle ID**: the one you registered · **SKU**: `spilloverlab-001`
- **Pricing**: Free · **Availability**: all territories

Ready-to-paste metadata:

**Subtitle** (≤30 chars)
```
Market spillover analytics
```

**Keywords** (≤100 chars)
```
finance,volatility,spillover,econometrics,VAR,risk,markets,connectedness,contagion
```

**Description**
```
When one market moves, how hard do the others follow — and who is driving whom?

SpilloverLab measures volatility spillovers and connectedness across financial
markets using the Diebold–Yilmaz framework, the workhorse methodology of the
empirical literature on financial contagion.

Load a CSV of daily prices or returns (equities, commodities, FX, crypto —
anything), and SpilloverLab estimates a vector autoregression, computes the
generalized forecast-error variance decomposition, and reports:

• The full connectedness table — how much of each market's risk is imported
  from every other market, with directional TO, FROM and NET measures
• A spillover network — a directed map of who transmits shocks and who
  receives them
• Rolling dynamics — the total connectedness index through time, so crisis
  episodes stand out immediately
• One headline number — the share of system risk that is cross-market

Designed for students, researchers and analysts. Includes a bundled demo panel
so you can explore the method before loading your own data. All computation is
local: your data never leaves your Mac.
```

**Support URL**: your GitHub repo URL
**Privacy Policy URL**: link to `PRIVACY.md` in your repo, e.g.
`https://github.com/<your-username>/spillover-lab/blob/main/PRIVACY.md`

**App Privacy** section: click *Get Started* and select **Data Not Collected**
(the app makes no network connections and collects nothing — see PRIVACY.md).

**Screenshots**: macOS listings accept 1280×800, 1440×900, 2560×1600 or
2880×1800 PNGs. The images in `docs/screenshots/` are exactly 1280×800 and can
be uploaded as-is. For crisper Retina shots, re-run the app on your Mac and
capture with `Cmd+Shift+4` + `Space`, then resize to 2560×1600.

## 7. Upload and submit

1. Open **Transporter**, sign in, drag in `dist/SpilloverLab.pkg`, click **Deliver**
2. Wait ~10–30 min for processing, then in App Store Connect select the build
   under your app's version page
3. In *Review notes*, help the reviewer reach the value fast:
   ```
   No account needed. To see the app working immediately:
   click "Load demo panel" in the sidebar, then "Run analysis".
   ```
4. **Submit for Review**. First reviews typically take 1–3 days.

## 8. If the build gets rejected (common first-attempt fixes)

- **"Invalid signature / missing sandbox"** → re-check that step 3d of the
  script signed the bundle with `entitlements.plist`, and that the
  `application-identifier` entitlement exactly matches `TEAMID.bundleID`.
- **"App sandbox not enabled on nested executable"** → a helper binary was
  missed; re-run the script (it signs `Contents/MacOS` and `Frameworks`
  executables with the inherit entitlements).
- **Profile mismatch** → the embedded `.provisionprofile` must be built for the
  same App ID and Apple Distribution certificate you sign with.
- Anything else: Apple's rejection messages quote the offending file path —
  sign that path manually with the same certificate and rebuild the pkg.

---

*Sanity check before every submission:* `codesign --verify --strict --verbose=2 dist/SpilloverLab.app` and `pkgutil --check-signature dist/SpilloverLab.pkg` must both pass.
