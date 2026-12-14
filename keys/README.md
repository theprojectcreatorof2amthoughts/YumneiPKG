# Repository trust keys

Only public Ed25519 keys belong in this directory. Never commit private keys,
recovery keys, or signing seeds.

The native Yumnei `ypt` client will pin an approved key here (or in its
built-in trust store). Key rotation must be delivered through a separately
authenticated Yumnei base-system update.
