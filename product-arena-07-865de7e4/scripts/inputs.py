"""Deliver exactly the inputs recorded by Tectonic --makefile-rules.

The output directory gets a copy of every text/asset input plus a new
delivery-manifest.json. A source-tree manifest is never created or replaced.
Unsupported or ambiguous Makefile syntax fails closed for manual review.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path


MANIFEST_NAME = "delivery-manifest.json"


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def recorded_inputs(root, deps_file=None, omit_prefixes=()):
    """Parse Tectonic's Makefile and return project-relative names plus omissions.

    Paths outside the project are rejected unless they match an explicit
    omit-prefix (for example an installed system-font directory that must not
    be redistributed). Returning relative POSIX names prevents an absolute
    recorded path from escaping the delivery directory.
    """
    root = Path(root).resolve()
    path = Path(deps_file) if deps_file is not None else root / "deps.mk"
    prefixes = [Path(prefix).resolve() for prefix in omit_prefixes]
    raw = path.read_text(encoding="utf-8").replace("\\\r\n", "\\\n")
    if ":" not in raw:
        raise ValueError("Unrecognised deps.mk (no colon): " + raw[:120])
    # Tectonic puts each prerequisite on its own continuation line:
    #   targets : first.input \
    #     /path/with spaces.ttf \
    #     nested/part.tex
    # Splitting on the continuation preserves spaces inside a path, which
    # naive Makefile whitespace splitting would corrupt.
    _, prerequisites = raw.split(":", 1)
    items = [part.strip() for part in re.split(r"\\\n[ \t]*", prerequisites)]
    names = []
    omitted = []
    for item in items:
        if not item:
            continue
        if "\n" in item or item.endswith("\\"):
            raise ValueError("Unsupported multi-rule or malformed deps.mk entry: " + item)
        target = (root / item).resolve()
        inside = target != root and root in target.parents
        if not inside:
            if any(target == prefix or prefix in target.parents for prefix in prefixes):
                if item not in omitted:
                    omitted.append(item)
                continue
            raise ValueError("Recorded input escapes the project: " + item)
        if not target.is_file():
            raise ValueError(
                "Recorded input is not a file: %s "
                "(for Tectonic --outdir builds, re-record inputs without --outdir; "
                "unsupported escaped Makefile syntax must be inspected manually)"
                % item
            )
        relative = target.relative_to(root).as_posix()
        if relative == MANIFEST_NAME:
            raise ValueError("Project input collides with " + MANIFEST_NAME)
        if relative not in names:
            names.append(relative)
    if not names:
        raise ValueError("No project inputs to deliver in deps.mk")
    return root, names, omitted


def deliver(root, dest, deps_file=None, omit_prefixes=()):
    """Copy recorded inputs and write delivery-manifest.json inside dest."""
    root, names, omitted = recorded_inputs(root, deps_file, omit_prefixes)
    dest = Path(dest).resolve()
    if dest == root:
        raise ValueError("Destination must be a new directory, not the project root")
    if dest.exists():
        if not dest.is_dir() or any(dest.iterdir()):
            raise ValueError("Destination must be a new or empty directory: " + str(dest))
    paths = {}
    for item in names:
        source = root / item
        digest = _sha256(source)
        target = dest / item
        if target == dest / MANIFEST_NAME:
            raise ValueError("Project input collides with " + MANIFEST_NAME)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if _sha256(target) != digest:
            raise ValueError("Copy digest mismatch: " + item)
        paths[item] = digest
    manifest = {
        "schema": "latex-delivery-manifest/v1",
        "generated_by": "scripts/inputs.py",
        "recorded_in": str(deps_file) if deps_file is not None else "deps.mk",
        "files": paths,
        "omitted_inputs": omitted,
    }
    destination_manifest = dest / MANIFEST_NAME
    if destination_manifest.exists():
        raise ValueError("Destination already contains " + MANIFEST_NAME)
    destination_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", help="Tectonic project root (base for relative input names)")
    parser.add_argument("dest", help="New or empty delivery directory")
    parser.add_argument("--deps-file", help="Recorded Makefile (default: ROOT/deps.mk)")
    parser.add_argument("--omit-prefix", action="append", default=[],
                        help="Explicitly omit external inputs under this path (for example a system font directory)")
    args = parser.parse_args(argv)
    try:
        paths = deliver(args.root, args.dest, args.deps_file, args.omit_prefix)
    except (OSError, ValueError) as error:
        print("inputs.py: " + str(error), file=sys.stderr)
        return 2
    print(json.dumps(paths, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
