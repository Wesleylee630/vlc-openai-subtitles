# Security policy

The current release is maintained on main. Check the latest version before filing a report.

## Reporting

Use GitHub's private vulnerability reporting option in the Security tab if offered. Otherwise open a minimal issue requesting a private contact channel. Keep technical details out of public issues until a fix is available. Never include keys, account information, private media, full paths, logs, cache folders or the usage database. Reproduce with synthetic media when possible. Revoke an exposed key with its provider promptly.

## Trust boundaries

Install only reviewed releases. Check the installer archive digest against its release notes. Use an individual OpenAI key with restricted permissions where possible. Do not disable system security controls. Keep macOS, Python and VLC updated. Use trusted local media and model files. File permissions do not protect against software running as the same user.

The runtime accepts a local file and uses a restricted set of media containers. Network translation uses a fixed HTTPS endpoint, disables redirects, checks input and response bounds, and accounts for retry attempts. The source installer pins the Python wheels for CPython 3.12 on Apple Silicon. Runtime packages and model weights are not redistributed.

## Maintainer checks

Run `python3 -IB scan.py` against the Git index before committing. Run `python3 -IB scan.py --history` against fetched history. GitHub Actions repeats the scan and runs offline guard tests on public pushes and pull requests using read-only checkout. Pattern checks can miss secrets. Always inspect the file list, commit identities and release assets before publishing.

When changing dependencies, check each exact distribution version against OSV and PyPI advisories, inspect licenses, regenerate wheel hashes, install in a clean environment and run the offline tests. No vulnerability database can guarantee a package is safe.
