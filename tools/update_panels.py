#!/usr/bin/env python3
"""Look for new panels in the community DTB repositories.

Adds unknown panels to panels.db, then copies panels.db into InfoSystem.sh.
Existing lines are never changed or removed. Standard library only.
"""
import hashlib
import os
import re
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "panels.db")
SCRIPT = os.path.join(ROOT, "InfoSystem.sh")

# The first repository that knows a panel gives its name
SOURCES = [
    "https://github.com/lcdyk0517/arkos4clone",
    "https://github.com/southoz/dArkOSRE-R36",
    "https://github.com/AeolusUX/R36S-DTB",
]
GENERIC = re.compile(r"for linux based on|ODROID-GO|^Rockchip RK3326", re.I)


def parse_dtb(data):
    """Return the root node as (name, properties, children)."""
    if len(data) < 40 or struct.unpack(">I", data[:4])[0] != 0xD00DFEED:
        raise ValueError("not a DTB")
    pos, strings = struct.unpack(">II", data[8:16])
    root, stack = None, []
    while True:
        token = struct.unpack(">I", data[pos:pos + 4])[0]
        pos += 4
        if token == 1:
            end = data.index(b"\0", pos)
            node = (data[pos:end].decode("ascii", "replace"), {}, [])
            pos = (end + 4) & ~3
            if stack:
                stack[-1][2].append(node)
            else:
                root = node
            stack.append(node)
        elif token == 2:
            stack.pop()
        elif token == 3:
            size, off = struct.unpack(">II", data[pos:pos + 8])
            pos += 8
            start = strings + off
            key = data[start:data.index(b"\0", start)].decode("ascii", "replace")
            stack[-1][1][key] = data[pos:pos + size]
            pos = (pos + size + 3) & ~3
        elif token == 9:
            return root
        elif token != 4:
            raise ValueError("bad token")


def walk(node):
    yield node
    for child in node[2]:
        yield from walk(child)


def text(value):
    return value.split(b"\0")[0].decode("ascii", "replace").strip()


def u32(value, index=0):
    return struct.unpack(">I", value[index * 4:index * 4 + 4])[0]


def read_panel(path):
    """Return (sequence, reset, resolution, model), or None without a panel."""
    with open(path, "rb") as handle:
        root = parse_dtb(handle.read())
    nodes = list(walk(root))
    panel = next((n for n in nodes if n[1].get("panel-init-sequence")
                  and text(n[1].get("status", b"okay")) in ("okay", "ok")), None)
    if panel is None:
        return None
    reset = "none"
    gpio = panel[1].get("reset-gpios", panel[1].get("reset-gpio", b""))
    if len(gpio) >= 8:
        for node in nodes:
            if re.match(r"gpio\d+@", node[0]) and node[1].get("phandle") == gpio[:4]:
                reset = "%s:%d" % (node[0].split("@")[0], u32(gpio, 1))
        if reset == "none":
            return None
    timings = next((c for c in panel[2] if c[0] == "display-timings"), None)
    if timings is None or not timings[2]:
        return None
    native = timings[1].get("native-mode")
    mode = next((t for t in timings[2] if native and t[1].get("phandle") == native),
                timings[2][0])
    res = "%dx%d" % (u32(mode[1]["hactive"]), u32(mode[1]["vactive"]))
    return panel[1]["panel-init-sequence"].hex(), reset, res, text(root[1].get("model", b""))


def make_name(path, model):
    """Readable name from the file path and the DTB model."""
    base = re.sub(r"^rk\d+-|-linux$", "", os.path.basename(path).split(".dtb")[0])
    folder = os.path.basename(os.path.dirname(path))
    number = re.search(r"panel(\d+)", base)
    number = " Panel " + number.group(1) if number else ""
    kind = re.match(r"r36s-type(\d+)-", base)
    if kind:
        name = "R36S Clone Type" + kind.group(1) + number
    elif base.startswith("r36s-sauce"):
        name = "R36S Soy Sauce" + number
    elif re.match(r"r36s-panel\d+", base):
        name = "Original R36S" + number
    elif model and not GENERIC.search(model):
        name = re.sub(r"^Game ?Console ", "", model)
        if number and number.lower() not in name.lower():
            name += number
    elif re.search(r"\d", folder) and not re.fullmatch(r"[\d.]+", folder):
        name = re.sub(r"\b20\d\d-\d\d-\d\d\b|_20\d{6}|-20\d{6}", "", folder)
        if name.lower().startswith("panel"):
            name = "R36S " + name
        elif "/soysauce/" in path:
            name = "Soy Sauce " + name
    else:
        name = base.upper()
    name = re.sub(r"[^A-Za-z0-9 ./+()_-]", " ", name)
    return re.sub(r" +", " ", name).strip()[:36].strip() or "New panel"


def signature(seq, reset, res):
    # Very short sequences are generic: resolution is needed to tell them apart
    return (seq, reset, res if len(seq) <= 32 else "")


def main():
    with open(DB, encoding="ascii") as handle:
        lines = handle.read().splitlines()
    ids, known = {}, set()
    seqs = {}
    for line in lines:
        part = line.split("|")
        if part[0] == "S":
            seqs[part[1]] = part[2]
            ids.setdefault(part[2], part[1])
    for line in lines:
        part = line.split("|")
        if part[0] == "P":
            known.add(signature(seqs[part[1]], part[2], part[3]))

    added, new_lines, failed = [], [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for url in SOURCES:
            repo = os.path.join(tmp, url.rsplit("/", 1)[1])
            git = ["git", "-C", repo]
            try:
                subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none",
                                "--no-checkout", url, repo], check=True, timeout=600)
                subprocess.run(git + ["sparse-checkout", "set", "--no-cone", "*.dtb"],
                               check=True, timeout=60)
                subprocess.run(git + ["checkout", "-q"], check=True, timeout=600)
            except (subprocess.SubprocessError, OSError) as error:
                print("WARNING: %s skipped (%s)" % (url, error), file=sys.stderr)
                failed += 1
                continue
            paths = sorted(os.path.join(d, f) for d, _, files in os.walk(repo)
                           if ".git" not in d.split(os.sep) for f in files if f.endswith(".dtb"))
            print("%s: %d DTB" % (url, len(paths)))
            for path in paths:
                if os.path.islink(path):
                    continue
                try:
                    found = read_panel(path)
                except (ValueError, KeyError, IndexError, struct.error) as error:
                    print("WARNING: %s: %s" % (path, error), file=sys.stderr)
                    continue
                if not found:
                    continue
                seq, reset, res, model = found
                if signature(seq, reset, res) in known:
                    continue
                known.add(signature(seq, reset, res))
                if seq not in ids:
                    ids[seq] = "p_" + hashlib.sha1(seq.encode()).hexdigest()[:8]
                    new_lines.append("S|%s|%s" % (ids[seq], seq))
                name = make_name(path, model)
                new_lines.append("P|%s|%s|%s|%s" % (ids[seq], reset, res, name))
                added.append("%s (%s, reset %s)" % (name, res, reset))
    if failed == len(SOURCES):
        sys.exit("No source could be read")

    lines = [l for l in lines if l != "#END"] + new_lines
    with open(DB, "w", encoding="ascii") as handle:
        handle.write("\n".join(lines) + "\n#END\n")

    # Offline copy inside the script
    data = "\n".join(l for l in lines if l[:2] in ("S|", "P|"))
    with open(SCRIPT, encoding="utf-8", newline="") as handle:
        script = handle.read()
    script, count = re.subn(r"(<<'PANEL_DB'\n).*?(\nPANEL_DB\n)",
                            lambda m: m.group(1) + data + m.group(2), script, flags=re.S)
    if count != 1:
        sys.exit("Panel block not found in InfoSystem.sh")
    with open(SCRIPT, "w", encoding="utf-8", newline="") as handle:
        handle.write(script)

    print("%d new panel(s)" % len(added))
    for item in added:
        print("- " + item)


if __name__ == "__main__":
    main()
