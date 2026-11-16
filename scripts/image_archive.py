"""Read a single-platform Docker/OCI save archive without extracting its files.

Bind the source label and ordered uncompressed layer hashes to the actual config
bytes. Engine image IDs may instead identify a reachable manifest or OCI index.
"""

import hashlib
import json
from pathlib import PurePosixPath
import re
import tarfile
import zlib

SHA = re.compile(r"sha256:[0-9a-f]{64}\Z")
INDEX_TYPES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
MANIFEST_TYPES = {
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
}
LAYER_TYPES = {
    "application/vnd.oci.image.layer.v1.tar",
    "application/vnd.oci.image.layer.v1.tar+gzip",
    "application/vnd.docker.image.rootfs.diff.tar",
    "application/vnd.docker.image.rootfs.diff.tar.gzip",
}
CONFIG_TYPES = {
    "application/vnd.oci.image.config.v1+json",
    "application/vnd.docker.container.image.v1+json",
}
MAX_BYTES = 32 * 1024**3
MAX_JSON = 4 * 1024**2


def _name(value):
    if not isinstance(value, str) or "\\" in value or ":" in value:
        raise ValueError("Unsafe image archive path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("Unsafe image archive path")
    return str(path)


def inspect_archive(path, source):
    files, documents, tags = {}, {}, set()
    total = json_bytes = 0
    options = {"fileobj": path} if hasattr(path, "read") else {"name": path}
    with tarfile.open(**options, mode="r|*") as archive:
        for member in archive:
            name = _name(member.name)
            if member.isdir():
                continue
            if not member.isfile() or name in files or len(files) >= 10000:
                raise ValueError("Expected unique regular image archive members")
            total += member.size
            if member.size < 0 or total > MAX_BYTES:
                raise ValueError("Image archive exceeds the supported size")
            raw_hash, unpacked_hash = hashlib.sha256(), hashlib.sha256()
            buffered = bytearray() if member.size <= MAX_JSON else None
            stream = archive.extractfile(member)
            first = stream.read(1024 * 1024)
            compressed = first.startswith(b"\x1f\x8b")
            inflater = zlib.decompressobj(31) if compressed else None
            unpacked_size = 0
            chunk = first
            while chunk:
                raw_hash.update(chunk)
                if buffered is not None:
                    buffered.extend(chunk)
                if inflater:
                    pending = chunk
                    while pending:
                        data = inflater.decompress(pending, 1024 * 1024)
                        unpacked_size += len(data)
                        if unpacked_size > MAX_BYTES:
                            raise ValueError("Image layer exceeds the supported size")
                        unpacked_hash.update(data)
                        pending = inflater.unconsumed_tail
                else:
                    unpacked_hash.update(chunk)
                chunk = stream.read(1024 * 1024)
            if inflater and (not inflater.eof or inflater.unused_data):
                raise ValueError("Expected one complete gzip layer")
            files[name] = {
                "digest": "sha256:" + raw_hash.hexdigest(),
                "size": member.size,
                "diff_id": "sha256:" + unpacked_hash.hexdigest(),
                "gzip": compressed,
            }
            if (
                name.startswith("blobs/sha256/")
                and files[name]["digest"] != "sha256:" + name.rsplit("/", 1)[1]
            ):
                raise ValueError("Image blob hash does not match its path")
            if buffered is not None:
                try:
                    document = json.loads(buffered)
                except ValueError, UnicodeDecodeError:
                    continue
                if isinstance(document, (dict, list)):
                    json_bytes += len(buffered)
                    if json_bytes > 32 * MAX_JSON:
                        raise ValueError("Image metadata exceeds the supported size")
                    documents[name] = document

    def document(name, kind):
        value = documents.get(_name(name))
        if not isinstance(value, kind):
            raise ValueError("Missing or invalid image metadata: " + name)
        return value

    def descriptor(row, media_types):
        if (
            not isinstance(row, dict)
            or row.get("mediaType") not in media_types
            or not SHA.fullmatch(row.get("digest", ""))
        ):
            raise ValueError("Unsupported image descriptor")
        name = "blobs/sha256/" + row["digest"][7:]
        actual = files.get(name)
        if (
            actual is None
            or type(row.get("size")) is not int
            or row["size"] != actual["size"]
            or row["digest"] != actual["digest"]
        ):
            raise ValueError("Image descriptor bytes or size differ")
        return name

    entries = document("manifest.json", list)
    if len(entries) != 1 or not isinstance(entries[0], dict):
        raise ValueError("Expected one Docker save image")
    entry = entries[0]
    config_name = _name(entry.get("Config"))
    config = document(config_name, dict)
    config_digest = files[config_name]["digest"]
    runtime = config.get("config")
    labels = runtime.get("Labels") if isinstance(runtime, dict) else None
    if (
        (config.get("os"), config.get("architecture")) != ("linux", "amd64")
        or not isinstance(labels, dict)
        or labels.get("org.opencontainers.image.revision") != source
    ):
        raise ValueError("Archive config source or platform differs")
    rootfs = config.get("rootfs", {})
    if not isinstance(rootfs, dict):
        raise ValueError("Invalid image rootfs metadata")
    diffs = rootfs.get("diff_ids")
    layers = entry.get("Layers")
    if (
        rootfs.get("type") != "layers"
        or not isinstance(diffs, list)
        or not isinstance(layers, list)
        or not layers
        or len(layers) != len(diffs)
        or any(not isinstance(d, str) or not SHA.fullmatch(d) for d in diffs)
    ):
        raise ValueError("Expected ordered image layer evidence")
    layer_names = [_name(name) for name in layers]
    for name, diff in zip(layer_names, diffs, strict=True):
        if name not in files or files[name]["diff_id"] != diff:
            raise ValueError("Image layers do not match the config's ordered DiffIDs")
    references = entry.get("RepoTags") or []
    if not isinstance(references, list):
        raise ValueError("Invalid image archive references")
    for tag in references:
        if not isinstance(tag, str) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9._/:@-]{0,255}", tag
        ):
            raise ValueError("Invalid image archive reference")
        tags.add(tag)

    identities = {config_digest}
    if "index.json" in files:
        if document("oci-layout", dict).get("imageLayoutVersion") != "1.0.0":
            raise ValueError("Unsupported OCI image layout")

        def walk(row, depth=0):
            if depth > 4:
                raise ValueError("Image index nesting exceeds the supported depth")
            name = descriptor(row, INDEX_TYPES | MANIFEST_TYPES)
            node = document(name, dict)
            identities.add(row["digest"])
            if node.get("schemaVersion") != 2:
                raise ValueError("Unsupported image manifest version")
            if node.get("mediaType", row["mediaType"]) != row["mediaType"]:
                raise ValueError("Image media type differs from its descriptor")
            platform = row.get("platform")
            if platform is not None and (
                not isinstance(platform, dict)
                or (platform.get("os"), platform.get("architecture"))
                != ("linux", "amd64")
            ):
                raise ValueError("Image descriptor platform differs from its config")
            annotation = row.get("annotations", {})
            if not isinstance(annotation, dict):
                raise ValueError("Invalid image annotations")
            for key in (
                "io.containerd.image.name",
                "org.opencontainers.image.ref.name",
            ):
                if key in annotation:
                    tag = annotation[key]
                    if not isinstance(tag, str) or not re.fullmatch(
                        r"[a-zA-Z0-9][a-zA-Z0-9._/:@-]{0,255}", tag
                    ):
                        raise ValueError("Invalid OCI image reference")
                    tags.add(tag)
            if row["mediaType"] in INDEX_TYPES:
                children = node.get("manifests")
                if not isinstance(children, list) or len(children) != 1:
                    raise ValueError(
                        "Release archives must contain one runnable platform, without attestations"
                    )
                walk(children[0], depth + 1)
                return
            if descriptor(node.get("config"), CONFIG_TYPES) != config_name:
                raise ValueError("OCI manifest config differs from Docker save config")
            rows = node.get("layers")
            if not isinstance(rows, list) or len(rows) != len(layer_names):
                raise ValueError("OCI manifest layer count differs")
            for row, expected in zip(rows, layer_names, strict=True):
                if descriptor(row, LAYER_TYPES) != expected:
                    raise ValueError("OCI layer order differs from Docker save order")
                if files[expected]["gzip"] != row["mediaType"].endswith(
                    ("+gzip", ".gzip")
                ):
                    raise ValueError("Layer compression differs from its media type")

        index = document("index.json", dict)
        roots = index.get("manifests")
        if (
            index.get("schemaVersion") != 2
            or not isinstance(roots, list)
            or len(roots) != 1
        ):
            raise ValueError("Expected one OCI release root")
        walk(roots[0])
        identities.add(files["index.json"]["digest"])
    return {
        "config_digest": config_digest,
        "engine_identity_candidates": sorted(identities),
        "diff_ids": diffs,
        "archive_tags": sorted(tags),
        "format": "oci+docker" if "index.json" in files else "docker",
    }
