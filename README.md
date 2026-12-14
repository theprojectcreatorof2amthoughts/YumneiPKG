# YumneiPKG

The official package source and repository for **Yumnei**, distributed by **YNU Systems**.

YumneiPKG is independent from the Yumnei kernel repository. It contains package recipes, built `.ypkg` archives, signed repository indexes, public trust keys, and publishing tools.

## Layout

```text
YumneiPKG/
├── packages/                  # Reviewable package recipes and payloads
│   └── base/base-files/
├── repository/
│   ├── stable/x86_64/
│   │   ├── index.json         # Generated package catalog
│   │   ├── index.json.sig     # Detached Ed25519 signature
│   │   └── packages/          # Published .ypkg archives
│   └── testing/x86_64/
├── keys/                      # Public trust keys only
├── schemas/
├── tools/repoctl.py
└── docs/
```

## Build and sign

Python 3.10+ is required. OpenSSL 3.x is required for Ed25519 signatures.

```sh
python3 tools/repoctl.py build --channel stable --arch x86_64
python3 tools/repoctl.py sign repository/stable/x86_64/index.json \
  --private-key /secure/path/yumnei-repo-ed25519.pem
python3 tools/repoctl.py verify repository/stable/x86_64/index.json \
  --public-key keys/yumnei-repo-ed25519.pub
```

**Never commit private signing keys.** Production signatures must use a protected release key. The public key is the trust anchor bundled with Yumnei's native `ypt` client.

## Package contract

A `.ypkg` is a gzip-compressed tar archive containing `YUMNEI-PACKAGE.json` and `payload/`. Its manifest lists package name/version, architecture, dependencies, install paths, file modes, and SHA-256 checksums. See [PACKAGE_FORMAT.md](docs/PACKAGE_FORMAT.md).

Repository indexes are signed with Ed25519 and contain SHA-256 hashes and sizes for every archive. HTTPS protects transport; signature verification authenticates repository metadata.

## Client configuration

A Yumnei installation will configure `/etc/ypt/repos.d/stable.conf`. The native `ypt` client will fetch and verify the signed index, resolve dependencies, download and verify archives, and install them through Yumnei's package-management service.

Canonical development repository: https://github.com/theprojectcreatorof2amthoughts/YumneiPKG

## Status

This repository establishes the recipe, archive, index, and signature workflow. It is not yet a complete live package catalog. The initial package is `base-files`; more packages should be added as reviewed Yumnei-native recipes.

Packages target Yumnei's own ABI and filesystem layout: `/exf`, `/ess`, `/etc`, and related system paths. Do not assume Linux-specific paths or ABI compatibility.
