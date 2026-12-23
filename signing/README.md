# Signing

One key signs every release. It is **not in this repository**: this repo is public, so a committed
keystore is a published private key, and anyone holding it could sign an update that installs over
the owner's app.

| | |
| --- | --- |
| Keystore | `shadow-glass-release.jks` (held by the owner, outside git) |
| Alias | `shadowglass` |
| Key | RSA 4096, valid 10,000 days |
| Store and key password | the same secret, in the owner's vault |
| First build signed with it | V2, Shadow Glass |

C22 and everything before it were signed with an earlier key that no longer exists. A build signed
with the current key does not install over C22; the old pack has to be uninstalled first.

## Signing a pack

    zipalign -f -p 4 unsigned.apk aligned.apk
    apksigner sign --ks "$KEYSTORE" --ks-key-alias shadowglass \
        --ks-pass env:KS_PASS --key-pass env:KS_PASS \
        --min-sdk-version 21 --out signed.apk aligned.apk
    apksigner verify --print-certs signed.apk

The password comes from the environment, never from the command line, a file, or this repository.
`--min-sdk-version 21` is forced so apksigner writes v1 and v2 as well as v3; without it the tool
reports only the schemes the manifest's minSdk asks for.

`.gitignore` refuses `*.jks`, `*.keystore` and `*.p12`, so a keystore cannot be added by accident;
committing one deliberately would take `git add -f`, which is the point.

## CI

CI generates a throwaway keystore for its own gates (`ci.jks`, password `cipass`, both in the
workflow) and never signs a release. If a workflow ever has to sign one, the keystore and its
password belong in GitHub Actions secrets, never in the tree.

## Before you ship

The gates run on the signed APK, not the unsigned one: signature, alignment, manifest, resource
table. `iconsgen gate <apk>`.
