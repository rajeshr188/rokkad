"""Build once from committed source; verify a transport archive before promotion.

Run builds on a development/build machine, never production. This tool does not
push, deploy, migrate, assert CI acceptance or handle production credentials.
"""

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "rokkad-release-artifact/1"
IMAGE_FILE = "image.tar.gz"


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def revision(value):
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError(
            "Select a full committed source SHA, not a branch or mutable tag"
        )
    if command("git", "rev-parse", value + "^{commit}") != value:
        raise ValueError("Source revision does not identify the selected commit")
    return value


def image_details(image):
    return json.loads(command("docker", "image", "inspect", image))[0]


def verify_image(details, source):
    if (details["Config"].get("Labels") or {}).get(
        "org.opencontainers.image.revision"
    ) != source:
        raise ValueError("Image revision label differs from the selected source")
    if (details.get("Os"), details.get("Architecture")) != ("linux", "amd64"):
        raise ValueError("Expected the production linux/amd64 image")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", details["Id"]):
        raise ValueError("An immutable image config digest is required")
    return details["Id"]


def build(source, destination):
    source = revision(source)
    # git archive excludes ignored/untracked files, independent of checkout state.
    # The committed .dockerignore still governs which files enter the final image.
    folder = destination.resolve() / source
    folder.mkdir(parents=True, exist_ok=False)
    tag = "rokkad:release-" + source[:12]
    archive = subprocess.Popen(
        ["git", "archive", "--format=tar", source],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    builder = None
    try:
        builder = subprocess.Popen(
            [
                "docker",
                "build",
                "--platform",
                "linux/amd64",
                "--pull",
                "--build-arg",
                "ROKKAD_REVISION=" + source,
                "--tag",
                tag,
                "--file",
                "Dockerfile",
                "-",
            ],
            cwd=ROOT,
            stdin=archive.stdout,
        )
        archive.stdout.close()
        if builder.wait() or archive.wait():
            raise ValueError("Committed-source image build failed; do not promote it")
    except BaseException:
        if builder is not None and builder.poll() is None:
            builder.kill()
            builder.wait()
        if archive.poll() is None:
            archive.kill()
        archive.wait()
        raise
    details = image_details(tag)
    image = verify_image(details, source)
    partial = folder / (IMAGE_FILE + ".partial")
    saver = subprocess.Popen(
        ["docker", "image", "save", image],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        with partial.open("xb") as target:
            with gzip.GzipFile(
                fileobj=target, mode="wb", compresslevel=1, mtime=0
            ) as compressed:
                shutil.copyfileobj(saver.stdout, compressed, 1024 * 1024)
        saver.stdout.close()
        if saver.wait():
            raise ValueError("Image export failed")
    except BaseException:
        if saver.poll() is None:
            saver.kill()
        saver.wait()
        raise
    artifact = folder / IMAGE_FILE
    partial.rename(artifact)
    tracked = command("git", "ls-tree", "-r", "--name-only", source).splitlines()
    inputs = ["Dockerfile", ".dockerignore", "requirements.txt", "requirements.lock"]
    inputs += [
        name for name in tracked if "/migrations/" in name and name.endswith(".py")
    ]
    source_inputs = {
        name: command("git", "rev-parse", source + ":" + name) for name in inputs
    }
    manifest = {
        "profile": PROFILE,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": source,
        "source_tree": command("git", "rev-parse", source + "^{tree}"),
        "platform": "linux/amd64",
        "image_config_digest": image,
        "image_virtual_bytes": details["Size"],
        "archive_file": IMAGE_FILE,
        "archive_sha256": digest(artifact),
        "archive_bytes": artifact.stat().st_size,
        "source_git_blob_ids": source_inputs,
        "acceptance": "build-only; exact artifact startup, static, affected tests and recovery still required",
        "ci_acceptance_asserted": False,
        "deployed": False,
    }
    pending = folder / "manifest.json.partial"
    pending.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    pending.rename(folder / "manifest.json")
    return manifest


def verify(folder, *, load=False):
    folder = folder.resolve()
    manifest_path = folder / "manifest.json"
    if manifest_path.is_symlink() or manifest_path.stat().st_size > 256 * 1024:
        raise ValueError("Expected bounded regular release metadata")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source = manifest.get("source_commit", "")
    if (
        manifest.get("profile") != PROFILE
        or not re.fullmatch(r"[0-9a-f]{40}", source)
        or manifest.get("archive_file") != IMAGE_FILE
        or manifest.get("platform") != "linux/amd64"
        or not re.fullmatch(
            r"sha256:[0-9a-f]{64}", manifest.get("image_config_digest", "")
        )
    ):
        raise ValueError("Unsupported or invalid release manifest")
    artifact = folder / IMAGE_FILE
    if artifact.is_symlink() or not artifact.is_file():
        raise ValueError("Expected a regular image archive in its release directory")
    if artifact.stat().st_size != manifest.get("archive_bytes") or digest(
        artifact
    ) != manifest.get("archive_sha256"):
        raise ValueError("Release archive bytes differ from the reviewed manifest")
    if load:
        subprocess.run(
            ["docker", "image", "load", "--input", str(artifact)], check=True
        )
        if (
            verify_image(image_details(manifest["image_config_digest"]), source)
            != manifest["image_config_digest"]
        ):
            raise ValueError("Loaded image config differs from the reviewed manifest")
    return {
        "profile": PROFILE,
        "source_commit": source,
        "archive_sha256": manifest["archive_sha256"],
        "image_config_digest": manifest["image_config_digest"],
        "archive_verified": True,
        "image_loaded_and_identity_verified": load,
        "ci_acceptance_asserted": False,
        "deployed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    create = actions.add_parser("build")
    create.add_argument("--revision", required=True)
    create.add_argument("--output", type=Path, required=True)
    check = actions.add_parser("verify")
    check.add_argument("folder", type=Path)
    check.add_argument("--load", action="store_true")
    options = parser.parse_args()
    report = (
        build(options.revision, options.output)
        if options.action == "build"
        else verify(options.folder, load=options.load)
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
