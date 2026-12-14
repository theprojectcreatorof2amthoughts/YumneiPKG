# Yumnei package repository protocol

For base URL `B`, channel `C`, architecture `A`:

- `B/repository/C/A/index.json`
- `B/repository/C/A/index.json.sig`
- `B/repository/C/A/packages/<archive>`

The index is JSON with `format=yumnei-repository`, `format_version=1`, channel, architecture, generation timestamp, and a packages array. Each package entry has name, version, architecture, description, dependencies, relative archive path, SHA-256, and byte size.

## Client algorithm

1. Fetch index and detached signature over HTTPS.
2. Verify Ed25519 against a locally trusted public key.
3. Validate index format, channel, architecture, and package records.
4. Resolve dependencies and reject dependency cycles.
5. Download selected archives and verify size and SHA-256.
6. Validate each YPKG manifest and payload before installation.
7. Install through Yumnei's package service into the mounted root.
8. Record ownership/version in the package database.

Reject unsigned indexes, unknown keys, invalid signatures, mismatched architecture, traversal paths, invalid checksums, and dependency cycles. Normal upgrades must not silently downgrade installed packages.

The repository is static-file friendly and can be hosted by any HTTPS server preserving this directory layout. GitHub is the canonical source repository; a release workflow can publish `repository/` to a static host.
