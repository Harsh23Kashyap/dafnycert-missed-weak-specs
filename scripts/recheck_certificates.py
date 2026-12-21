"""Portable launcher for the artifact certificate validator; historical wrappers stay unchanged."""
import argparse
import json
import os
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
CACHE = PACKAGE.parents[1] / "cache"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=CACHE / "datasets/zenodo-23326759-dafnycert/image/rootfs/workspace")
    parser.add_argument("--tools", type=Path, default=CACHE / "src")
    parser.add_argument("--python", type=Path, default=PACKAGE / "environment/validator-a1/.venv/bin/python")
    parser.add_argument("--check", action="store_true", help="check paths only; do not execute the validator")
    parser.add_argument("validator_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    workspace, tools = (p.expanduser().resolve() for p in (args.workspace, args.tools))
    # Resolving the executable symlink would bypass its virtual environment.
    python = Path(os.path.abspath(args.python.expanduser()))
    script = workspace / "scripts/validate_spec_certificate.py"
    dafny = tools / "dafny-4.11.0/dafny"
    z3 = tools / "dafny-4.11.0/z3path"
    dotnet = tools / "dotnet-sdk-8.0.425/sdk"
    missing = []
    if not script.is_file():
        missing.append(str(script))
    for path in (python, dafny / "dafny", z3 / "z3", dotnet / "dotnet"):
        if not path.is_file() or not os.access(path, os.X_OK):
            missing.append(str(path))
    if missing:
        parser.exit(2, "Missing validator inputs or executables:\n" + "\n".join(missing) + "\n")
    validator_args = args.validator_args
    if validator_args[:1] == ["--"]:
        validator_args = validator_args[1:]
    if args.check:
        print(json.dumps({"paths_checked_only": True, "workspace": str(workspace), "python": str(python),
                          "dafny_directory": str(dafny), "z3_directory": str(z3), "dotnet_root": str(dotnet)}))
        return
    if not validator_args:
        parser.error("pass the artifact validator arguments after --")
    env = {"HOME": os.environ.get("HOME", str(Path.home())), "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
           "DOTNET_NOLOGO": "1", "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_ROOT": str(dotnet),
           "PATH": os.pathsep.join(map(str, (dafny, z3, dotnet))) + ":/usr/bin:/bin"}
    os.chdir(workspace)
    os.execve(python, [str(python), str(script), *validator_args], env)


if __name__ == "__main__":
    main()
