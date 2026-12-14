# Package recipes

Each package lives under a category directory and contains a `package.json`
plus its payload files. The recipe's `files` array is the complete list of
files to place in the archive.

Initial categories:

- `base/` — essential system identity and filesystem configuration.
- `system/` — init, shell, process tools, storage and device utilities.
- `networking/` — network configuration, Ethernet/Wi-Fi tools and firmware.
- `development/` — Y_, Y++, Shay, compilers, headers and build tools.
- `applications/` — end-user applications.

A package must target Yumnei's native ABI and filesystem. Avoid assuming a
Linux kernel, Linux syscall ABI, FHS paths, or POSIX shell availability unless
the package explicitly provides that runtime as a dependency.
