#!/bin/sh
# AMENDMENT-1 copy of validator_env.sh with the artifact-pinned Python env. Native validator run: Dafny 4.11.0 arm64, Z3 4.12.1 as `z3`, .NET 8.0.425 for `dafny run` and the AST helper.
R=../..
S=$R/cache/src
W=$R/cache/datasets/zenodo-23326759-dafnycert/image/rootfs/workspace
cd "$W" || exit 2
exec /usr/bin/env -i HOME="$HOME" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 \
  DOTNET_ROOT="$S/dotnet-sdk-8.0.425/sdk" \
  PATH="$S/dafny-4.11.0/dafny:$S/dafny-4.11.0/z3path:$S/dotnet-sdk-8.0.425/sdk:/usr/bin:/bin" \
  "$R/projects/dafnycert-missed-weak-specs/environment/validator-a1/.venv/bin/python" scripts/validate_spec_certificate.py "$@"
