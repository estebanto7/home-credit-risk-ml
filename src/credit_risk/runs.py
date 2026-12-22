"""Save expensive results once and reload them only while they are still valid."""

import hashlib
import json
from pathlib import Path

import pandas as pd

RUNS = Path(__file__).resolve().parents[2] / "models" / "runs"


def _hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def _signature(params, inputs):
    files = {Path(path).name: _hash(path) for path in inputs}
    if len(files) != len(inputs):
        raise ValueError("Two inputs share the same file name")
    return json.loads(json.dumps({"params": params, "inputs": files}, sort_keys=True))


def save_run(name, tables, params, inputs):
    """Store result tables. `inputs` lists the data, split and script files used."""
    folder = RUNS / name
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "manifest.json"
    manifest.unlink(missing_ok=True)  # an interrupted save never looks valid
    for table, data in tables.items():
        data.to_csv(folder / f"{table}.csv", index=False)
    text = json.dumps({**_signature(params, inputs), "tables": list(tables)}, indent=2)
    manifest.write_text(text, encoding="utf-8")


def load_run(name, params, inputs):
    """Return the stored tables, or fail if parameters, data or code changed."""
    folder = RUNS / name
    manifest = folder / "manifest.json"
    if not manifest.exists():
        raise FileNotFoundError(f"Run '{name}' does not exist or did not finish")
    saved, current = json.loads(manifest.read_text(encoding="utf-8")), _signature(params, inputs)
    changed = [key for key in ("params", "inputs") if saved[key] != current[key]]
    if changed:
        raise RuntimeError(f"Run '{name}' is outdated: {', '.join(changed)} changed")
    return {table: pd.read_csv(folder / f"{table}.csv") for table in saved["tables"]}
