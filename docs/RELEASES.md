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
