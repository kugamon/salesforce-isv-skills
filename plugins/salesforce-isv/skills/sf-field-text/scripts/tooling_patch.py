#!/usr/bin/env python3
"""Prepare Tooling API updates of field Help Text and Descriptions.

The route for a few fields (references/saving.md). For each field, read its
definition first (GET tooling/sobjects/CustomField/<Id>) and save the result
as a .json file in one folder. This script then writes, for every field whose
New Help Text and New Description differ from what it holds:

  <out>/<FullName>.patch.json   the PATCH body: FullName and the whole
                                Metadata with only inlineHelpText and
                                description changed, and every empty (null)
                                value removed at every level
  <out>/batch-01.json, ...      composite/batch request bodies of up to 25
                                PATCH subrequests each, with haltOnError

    python3 -I tooling_patch.py --inventory inv.xlsx --config cfg.json --get ./get --out ./patch --api-version 62.0

Send each batch with POST composite/batch, one at a time, and read the
fields back before sending the next. A field the API refuses (roll-up
summary fields have been refused) is saved through the Metadata API route or
on the field's edit page in Setup instead.
"""

import argparse
import copy
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftlib  # noqa: E402


def drop_nulls(value):
    """The value with every None removed, in dicts and lists, at every level."""
    if isinstance(value, dict):
        return {k: drop_nulls(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [drop_nulls(v) for v in value if v is not None]
    return value


def load_get(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list) and data and isinstance(data[0], dict) and "text" in data[0]:
        text = data[0]["text"]
        data = json.loads(text[text.index("{"):])
    return data


def key(full_name, config):
    obj, _, field = full_name.partition(".")
    return ftlib.strip_ns(obj, config).lower(), ftlib.strip_ns(field, config).lower()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--inventory", required=True)
    p.add_argument("--config")
    p.add_argument("--get", required=True, help="folder of saved GET tooling/sobjects/CustomField/<Id> results")
    p.add_argument("--out", required=True, help="an empty folder for the PATCH bodies and batches")
    p.add_argument("--api-version", required=True, help="for the subrequest URLs, for example 62.0")
    args = p.parse_args()
    config = ftlib.load_config(args.config)
    if os.path.exists(args.out) and os.listdir(args.out):
        sys.exit(f"{args.out} isn't empty; use a new folder")
    rows = {}
    for r in ftlib.read_inventory(args.inventory):
        if r.get("Object API Name") and r.get("Field API Name"):
            rows[key(r["Object API Name"] + "." + r["Field API Name"], config)] = r
    over = [r["_row"] for r in rows.values()
            if len(r.get("New Help Text", "")) > ftlib.HELP_LIMIT
            or len(r.get("New Description", "")) > ftlib.DESC_LIMIT]
    if over:
        sys.exit(f"stopped, nothing written: rows over the limits: {over}")
    os.makedirs(args.out, exist_ok=True)
    requests, unmatched, same = [], [], 0
    for path in sorted(glob.glob(os.path.join(args.get, "*.json"))):
        got = load_get(path)
        if "Metadata" not in got or "FullName" not in got or "Id" not in got:
            unmatched.append((os.path.basename(path), "not a CustomField GET result with Id, FullName and Metadata"))
            continue
        r = rows.get(key(got["FullName"], config))
        if not r:
            unmatched.append((os.path.basename(path), "no inventory row for " + got["FullName"]))
            continue
        g, h = r.get("New Help Text", ""), r.get("New Description", "")
        if not g or not h:
            unmatched.append((os.path.basename(path), "New Help Text or New Description is blank"))
            continue
        meta = got["Metadata"]
        if ftlib.norm(meta.get("inlineHelpText")) == ftlib.norm(g) and ftlib.norm(meta.get("description")) == ftlib.norm(h):
            same += 1
            continue
        if meta.get("type") == "Summary":
            unmatched.append((os.path.basename(path), "roll-up summary field: use the Metadata API route or Setup"))
            continue
        new = drop_nulls(copy.deepcopy(meta))
        new["inlineHelpText"], new["description"] = g, h
        body = {"FullName": got["FullName"], "Metadata": new}
        with open(os.path.join(args.out, got["FullName"] + ".patch.json"), "w", encoding="utf-8") as handle:
            json.dump(body, handle, indent=2, ensure_ascii=False)
        requests.append({"method": "PATCH",
                         "url": f"v{args.api_version}/tooling/sobjects/CustomField/{got['Id']}",
                         "richInput": body})
    for n in range(0, len(requests), 25):
        with open(os.path.join(args.out, f"batch-{n // 25 + 1:02d}.json"), "w", encoding="utf-8") as handle:
            json.dump({"haltOnError": True, "batchRequests": requests[n:n + 25]}, handle, indent=2, ensure_ascii=False)
    print(f"PATCH bodies: {len(requests)} in {(len(requests) + 24) // 25} batches | already right: {same} | "
          f"not prepared: {len(unmatched)}")
    for u in unmatched:
        print("  %s: %s" % u)
    return 1 if unmatched else 0


if __name__ == "__main__":
    sys.exit(main())
