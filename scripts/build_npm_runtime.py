"""Build the npm runtime package for the current platform using managed CPython."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
PYTHON_VERSION = "3.12.16"
GRAPHIFY_VERSION = "0.9.127"


def output(command):
    return subprocess.check_output(command, text=True).strip()


def build(wheel: Path, package: Path, uv: str) -> None:
    launcher = json.loads((ROOT / "npm" / "package.json").read_text(encoding="utf-8"))
    platform, arch = output(["node", "-p", "process.platform + ' ' + process.arch"]).split()
    name = f"@nithin-naubad/ctxloop-runtime-{platform}-{arch}"
    version = launcher["optionalDependencies"][name]
    if version != launcher["version"] or not wheel.name.startswith(f"ctxloop-{version}-"):
        raise ValueError("The wheel, launcher and runtime must use the same version.")

    interpreter = Path(output([uv, "python", "find", "--managed-python", PYTHON_VERSION])).resolve()
    prefix = Path(output([str(interpreter), "-I", "-c", "import sys; print(sys.base_prefix)"]))
    site_packages = Path(output([
        str(interpreter), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))",
    ]))
    package.mkdir(parents=True)
    bundled = package / "python"
    shutil.copytree(prefix, bundled, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    target = bundled / site_packages.relative_to(prefix)
    subprocess.run([
        uv, "pip", "install", "--python", str(interpreter), "--target", str(target),
        "--only-binary", ":all:", str(wheel), f"graphifyy=={GRAPHIFY_VERSION}",
    ], check=True)
    (bundled / "ctxloop-npm-runtime").touch()
    executable = bundled / interpreter.relative_to(prefix)
    if output([str(executable), "-I", "-m", "ctxloop", "--version"]) != f"ctxloop {version}":
        raise RuntimeError("The bundled launcher returned the wrong version.")

    manifest = {
        "name": name,
        "version": version,
        "description": f"Bundled CtxLoop runtime for {platform} {arch}",
        "license": launcher["license"],
        "repository": launcher["repository"],
        "os": [platform],
        "cpu": [arch],
        "files": ["python"],
        "ctxloopExecutable": executable.relative_to(package).as_posix(),
        "publishConfig": {"access": "public"},
    }
    if platform == "linux":
        manifest["libc"] = ["glibc"]
    (package / "package.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for name in ("LICENSE", "NOTICE"):
        shutil.copyfile(ROOT / name, package / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("--uv", default="uv")
    args = parser.parse_args()
    build(args.wheel.resolve(), args.package.resolve(), args.uv)
