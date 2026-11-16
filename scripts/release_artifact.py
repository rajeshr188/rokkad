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

if __package__:
    from .image_archive import inspect_archive
else:
    from image_archive import inspect_archive

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "rokkad-release-artifact/2"
IMAGE_FILE = "image.tar.gz"


def command(*args):
    return subprocess.check_output(
        args, cwd=ROOT, text=True, stderr=subprocess.PIPE
    ).strip()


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


def verify_image(details, source, graph=None):
    if (details["Config"].get("Labels") or {}).get(
        "org.opencontainers.image.revision"
    ) != source:
        raise ValueError("Image revision label differs from the selected source")
    if (details.get("Os"), details.get("Architecture")) != ("linux", "amd64"):
        raise ValueError("Expected the production linux/amd64 image")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", details["Id"]):
        raise ValueError("An immutable engine image identity is required")
    if graph is not None and (
        details["Id"] not in graph["engine_identity_candidates"]
        or details.get("RootFS", {}).get("Layers") != graph["diff_ids"]
    ):
        raise ValueError(
            "Engine identity or ordered layers differ from the verified archive graph"
        )
    return details["Id"]


def existing_image(reference):
    try:
        return image_details(reference)
    except subprocess.CalledProcessError:
        return None


def verify_target_image(details, source, graph):
    """Bind an engine-normalized identity by streaming its actual export if needed.

    Containerd may construct a new index when loading a Docker archive. Such an
    ID need not occur in the source archive; matching labels/layers alone cannot
    prove its complete runtime configuration. Re-export only this case, without
    creating a second disk archive or recompressing it.
    """
    image = verify_image(details, source)
    if details.get("RootFS", {}).get("Layers") != graph["diff_ids"]:
        raise ValueError("Loaded image layers differ from the verified archive")
    if image in graph["engine_identity_candidates"]:
        return image, False
    saver = subprocess.Popen(
        ["docker", "image", "save", "--platform=linux/amd64", image],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        target_graph = inspect_archive(saver.stdout, source)
        while saver.stdout.read(1024 * 1024):
            pass
        saver.stdout.close()
        if saver.wait():
            raise ValueError("Target image export failed during identity verification")
        if (
            target_graph["config_digest"] != graph["config_digest"]
            or target_graph["diff_ids"] != graph["diff_ids"]
        ):
            raise ValueError(
                "Target image config/layers differ from the reviewed archive"
            )
    except BaseException:
        if saver.poll() is None:
            saver.kill()
        saver.wait()
        raise
    return image, True


def build(source, destination):
    source = revision(source)
    # git archive excludes ignored/untracked files, independent of checkout state.
    # The committed .dockerignore still governs which files enter the final image.
    folder = destination.resolve() / source
    folder.mkdir(parents=True, exist_ok=False)
    tag = "rokkad:release-" + source
    if existing_image(tag) is not None:
        raise ValueError(
            "Release tag already exists; retain its artifact rather than overwrite it"
        )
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
                "--provenance=false",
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
        ["docker", "image", "save", "--platform=linux/amd64", image],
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
    graph = inspect_archive(artifact, source)
    _, builder_reexport_verified = verify_target_image(details, source, graph)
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
        "image_config_digest": graph["config_digest"],
        "builder_engine_image_id": image,
        "builder_reexport_verified": builder_reexport_verified,
        "archive_graph": graph,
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
    graph = inspect_archive(artifact, source)
    if (
        graph != manifest.get("archive_graph")
        or graph["config_digest"] != manifest["image_config_digest"]
        or not isinstance(manifest.get("builder_engine_image_id"), str)
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", manifest["builder_engine_image_id"])
    ):
        raise ValueError("Archive graph differs from the reviewed release manifest")
    loaded_identity = None
    target_reexport_verified = False
    if load:
        for reference in graph["archive_tags"]:
            existing = existing_image(reference)
            if existing is not None:
                try:
                    verify_target_image(existing, source, graph)
                except ValueError as exc:
                    raise ValueError(
                        "Refusing to overwrite occupied image reference: " + reference
                    ) from exc
        imported = subprocess.run(
            [
                "docker",
                "image",
                "load",
                "--platform=linux/amd64",
                "--input",
                str(artifact),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        imported_references = []
        for line in imported.stdout.splitlines():
            for prefix in ("Loaded image ID: ", "Loaded image: "):
                if line.startswith(prefix):
                    reference = line[len(prefix) :].strip()
                    if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/:@-]{0,255}", reference):
                        imported_references.append(reference)
        for reference in (
            imported_references
            + graph["archive_tags"]
            + graph["engine_identity_candidates"]
        ):
            details = existing_image(reference)
            if details is not None:
                loaded_identity, target_reexport_verified = verify_target_image(
                    details, source, graph
                )
                break
        if loaded_identity is None:
            raise ValueError(
                "Loaded image could not be bound to the verified archive graph"
            )
    return {
        "profile": PROFILE,
        "source_commit": source,
        "archive_sha256": manifest["archive_sha256"],
        "image_config_digest": manifest["image_config_digest"],
        "builder_engine_image_id": manifest["builder_engine_image_id"],
        "target_engine_image_id": loaded_identity,
        "target_reexport_verified": target_reexport_verified,
        "archive_graph_verified": True,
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
