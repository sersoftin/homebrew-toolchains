# Homebrew Toolchains

Personal tap for development and cross-compilation toolchains.

## LLVM-MinGW UCRT

Official prebuilt universal macOS distribution of LLVM-MinGW. It contains Clang,
LLD, libc++, MinGW-w64 headers and libraries, and UCRT support for Windows targets.

Install after publishing the repository:

    brew install sersoftin/toolchains/llvm-mingw

Test Windows x86/x64 DLL compilation and inspect the PE headers and exports:

    brew test llvm-mingw

Only the target-prefixed tools, such as `i686-w64-mingw32-clang++` and
`x86_64-w64-mingw32-ar`, are linked into Homebrew's bin, so no PATH setup is
needed. The unprefixed clang, clangd, lldb and LLVM tools stay in
`$(brew --prefix llvm-mingw)/libexec/bin`: they build for macOS without its
SDK and would shadow Apple's. Conflicts with `mingw-w64`, which installs the
same prefixed names for GCC.

## Automatic updates

The workflow checks the latest stable upstream release daily. On a new version,
it validates the upstream asset URL and SHA-256 metadata, installs and tests the
candidate formula on ARM64 and Intel macOS, and pushes only the updated formula
to the default branch after both tests pass. The check job uses Ubuntu; unchanged
scheduled runs skip the macOS jobs. A manual workflow run tests even if the
version has not changed.

Only the publishing job receives write permissions. No personal access token is
required. A branch protection rule may require a PR-based publishing process
instead of a direct push. Scheduled GitHub workflows in public repositories can
be disabled after 60 days of inactivity.

Test the updater:

    python3 -m unittest discover -s tests -v

Check the latest upstream release locally (rewrites the formula if newer):

    python3 scripts/update_formula.py

Install an update after publication:

    brew update
    brew upgrade llvm-mingw

Tests compile and inspect DLLs, not run them on Windows. SHA-256 integrity checks
do not establish the security of the upstream software.

Upstream: https://github.com/mstorsjo/llvm-mingw
