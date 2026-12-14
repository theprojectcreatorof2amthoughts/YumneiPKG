# Repository release process

1. Review package recipe changes and run the repository validation workflow.
2. Build the stable index from the reviewed package tree.
3. Sign the index with the protected Ed25519 release key. The private key must
   be held outside Git and outside pull-request jobs.
4. Verify the detached signature and every archive using the public key pinned
   by Yumnei.
5. Publish the generated `repository/` directory to an HTTPS static host.
6. Test the published index and download URLs from a clean Yumnei installation.

The current CI intentionally uses an ephemeral key only to test signing and
verification. It does not publish a trusted production index. A release
workflow should be enabled only after the project owner configures a protected
signing secret and commits the corresponding public key.

Recommended Pages URL:
`https://theprojectcreatorof2amthoughts.github.io/YumneiPKG/`

The native package client must never trust an unsigned index just because it
was fetched from GitHub Pages or another HTTPS host.

## Enable GitHub Pages publishing

1. Generate an Ed25519 private key offline with OpenSSL and derive its public key.
2. Commit only the PEM public key as `keys/yumnei-repo-ed25519.pub`.
3. Add the base64-encoded private PEM as the repository Actions secret `YUMNEI_REPO_SIGNING_KEY_B64`.
4. Enable GitHub Pages with GitHub Actions as the source.
5. Publish a GitHub Release (or manually run the publishing workflow after configuration).

The publishing workflow checks that the secret's public key exactly matches the committed public key, builds the stable index, signs and verifies it, then publishes the `repository/` tree beneath the Pages `/repository/` path. The stable package source configuration points to that HTTPS Pages endpoint.
