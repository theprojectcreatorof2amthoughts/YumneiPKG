# Yumnei package format: YPKG v1

A YPKG v1 archive is a gzip-compressed tar file (`.ypkg`) containing `YUMNEI-PACKAGE.json` and `payload/<install-path>`.

Manifest fields: `format=yumnei-ypkg`, `format_version=1`, package `name`, `version`, `architecture` (`x86_64` or `any`), `description`, `dependencies`, and a non-empty `files` array. Each file record contains a root-relative `path`, SHA-256 digest, and Unix permission `mode`.

Paths are relative to the Yumnei root. Examples: `exf/...`, `ess/bin/...`, `ess/lib/...`, `ess/share/...`, `etc/...`, `boot/...`. Absolute paths, dot/parent components, backslashes, duplicate paths, links, devices, FIFOs, unlisted archive entries, and checksum mismatches are invalid.

V1 packages are declarative. Maintainer scripts are not executed. Installation must never write outside the selected Yumnei root filesystem. Dependencies are package names; version constraints are reserved for a future format revision.

SHA-256 detects archive changes relative to a trusted index. The index is authenticated with an Ed25519 detached signature. HTTPS is required for transport but does not replace signature verification.
