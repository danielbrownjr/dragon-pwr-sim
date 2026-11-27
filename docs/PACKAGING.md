# Local distribution

DPS-004 makes the simulator installable without changing the qualified fixture
API. Version 0.1.0 is the MVP acceptance candidate, not a published release.
The synthetic firmware identity is unchanged and independent of package version.

Python 3.11 is the supported and tested baseline. Build dependencies are
setuptools 79.0.1 and wheel 0.45.1, using build 1.3.0 and the existing hashed
development lock. No runtime dependencies are declared. No console script is
needed: python -m dragonpwr_sim and the existing imports remain the interface.

Build in a disposable checkout with the locked environment activated:

```sh
python -m build --no-isolation
python scripts/check_package.py
```

The verification script uses a temporary output directory, builds a source
distribution and a wheel from it, checks exact archive membership, compares
the packaged source bytes and validates the metadata. It installs the wheel
without network dependency resolution into a fresh runtime environment, runs
the installed module and embedded fixture from outside the checkout, checks
loopback HTTP identity, and verifies listener cleanup. It also executes the
exact README consumer quickstart in the installed runtime environment. The smoke process group
is terminated on timeout or failure; a synthetic grandchild-listener negative
control verifies timeout cleanup. Temporary verification
outputs are removed; the separate build command retains dist/ for local use.
The source distribution intentionally includes only the runtime source,
build metadata, README and license (plus generated distribution metadata).
Tests, private reports, development tools and repository governance stay in
the source repository. The installed wheel is platform-independent Python
code; the development lock is currently qualified on Linux x86_64 only.

The CI packaging step runs the same verification script using the existing
locked development environment. Build isolation is disabled deliberately to
prevent a separate unverified dependency resolution. No publication, upload
to a package index, tagging, release or deployment is configured.
