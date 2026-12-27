#!/usr/bin/env python3
"""Gives a plugin made from this template its own name and its own four-character code.

    python scripts/new_plugin.py                              asks for the name and the code
    python scripts/new_plugin.py --name MyDelay               asks for the code only
    python scripts/new_plugin.py --name MyDelay --yes         takes the suggested code, asks nothing
    python scripts/new_plugin.py --name MyDelay --code MyDl --yes

It writes the name and the code to config.cmake, and puts the plugin in the slot of the ready-made projects in
tests/daw-projects, in place of the template's plugin, and names those projects after it. Hosts tell plugins apart by the code, so it is chosen once and
never changes after a release. Run it again only before that. Codes used by the other plugin repositories beside this
one (--siblings, default: the folder that holds this repository) are refused.
"""
import argparse
import itertools
import re
import sys
from pathlib import Path

TEMPLATE = ("NewPluginTemplate", "Tmpl")
RESERVED = {"tmpl", "expl"}   # the template's code, and the one it had before, which a released plugin owns
PROJECTS = "tests/daw-projects"
PROJECT_NAME = "Test Project"   # as the template ships them; a plugin's are "<plugin name> Test Project"


def setting(text, key):
    found = re.search(rf'^\s*set\({key}\s+"([^"]*)"\)', text, re.M)
    return found.group(1) if found else ""


def with_setting(text, key, value):
    new, count = re.subn(rf'^(\s*set\({key}\s+)"[^"]*"\)', lambda m: f'{m.group(1)}"{value}")', text, flags=re.M)
    if count != 1:
        raise ValueError(f"config.cmake: expected one {key} line, found {count}")
    return new


def taken_codes(siblings, root, name):
    """Codes of the other plugins beside this one: {code in lower case: plugin name}. A repository may keep its
    branches in folders of their own, so config.cmake is looked for one and two levels down."""
    codes = {}
    for pattern in ("*/config.cmake", "*/*/config.cmake"):
        for path in sorted(Path(siblings).glob(pattern)):
            if path.parent.resolve() == Path(root).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            other, code = setting(text, "wPLUGIN_NAME"), setting(text, "wPLUGIN_CODE")
            if code and other != name:
                codes.setdefault(code.lower(), other or path.parent.name)
    return codes


def problem(code, taken):
    """Why this code cannot be used, or an empty string."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{3}", code):
        return "a code is a letter, then three letters or digits"
    if not re.search(r"[A-Z]", code):
        return "a code needs at least one capital letter (Audio Units require it)"
    if code.lower() in RESERVED:
        return f"{code} is the template's"
    if code.lower() in taken:
        return f"{code} is already used by {taken[code.lower()]}"
    return ""


def suggest(name, taken):
    """A free code made from the name: a capital and three small characters, consonants first."""
    letters = re.sub(r"[^A-Za-z0-9]", "", name)
    start = re.search(r"[A-Za-z]", letters)
    first = start.group(0).upper() if start else "P"
    rest = letters[start.end():].lower() if start else letters
    consonants = re.sub(r"[aeiou]", "", rest)
    tries = itertools.chain(itertools.combinations(consonants, 3), itertools.combinations(rest, 3),
                            itertools.product((consonants or rest or "x")[0], "0123456789", "0123456789"),
                            itertools.product("abcdefghijklmnopqrstuvwxyz", repeat=3))
    for three in tries:
        code = first + "".join(three)
        if not problem(code, taken):
            return code
    raise ValueError("no free code left for this name")


def vst3_id(manufacturer, code):
    """The VST3 class ID that JUCE builds from the two codes, as a project file writes it."""
    return b"ABCDEF019182FAEB" + (manufacturer + code).encode("ascii").hex().upper().encode("ascii")


def retarget_cubase(data, manufacturer, old, new):
    """Same length in, same length out: a .cpr is binary and holds the length of every part. The label has the length of
    the template's name; a shorter name is padded with spaces, a longer one cut. Cubase shows the full name in the slot."""
    def label(plugin):
        size = len(TEMPLATE[0])
        return plugin[0].encode("ascii")[:size].ljust(size)

    return data.replace(vst3_id(manufacturer, old[1]), vst3_id(manufacturer, new[1])).replace(label(old), label(new))


def retarget_reaper(data, manufacturer, old, new):
    """Text: the line that starts the plugin holds its name, its file (in quotes when it has spaces) and its ID."""
    ids = [vst3_id(manufacturer, plugin[1]) for plugin in (old, new)]
    line = re.compile(rb'<VST "VST3: [^"]* \(([^"]*)\)" (?:"[^"]*"|\S+)([^\r\n]*\{)' + ids[0] + rb"\}")
    name = new[0].encode("ascii")
    file = b'"' + name + b'.vst3"' if b" " in name else name + b".vst3"
    return line.sub(lambda m: b'<VST "VST3: ' + name + b" (" + m[1] + b')" ' + file + m[2] + ids[1] + b"}", data)


def retarget_logic(data, manufacturer, old, new):
    """ProjectData in a .logicx: a twelve-byte label, then the Audio Unit's manufacturer, type and code, each
    backwards; and the code once more as a number in the plugin's saved settings. The length stays the same."""
    def part(plugin):
        name, code = plugin
        return name.encode("ascii")[:11].ljust(12, b"\0") + (code + "aufx" + manufacturer).encode("ascii")[::-1]

    def number(code):
        return b"<key>subtype</key>\n\t<integer>%d</integer>" % int.from_bytes(code.encode("ascii"), "big")

    return data.replace(part(old), part(new)).replace(number(old[1]), number(new[1]))


def retarget(path):
    """The function that changes this project file, or None for any other file."""
    if path.name == "ProjectData":
        return retarget_logic
    return {".cpr": retarget_cubase, ".rpp": retarget_reaper}.get(path.suffix.lower())


def retarget_projects(root, manufacturer, new, old=TEMPLATE):
    """Puts the new plugin in the place of the old one. Returns the project files that changed."""
    changed = []
    if tuple(old) == tuple(new):
        return changed
    for path in sorted((Path(root) / PROJECTS).rglob("*")):
        change = retarget(path)
        if not change or not path.is_file():
            continue
        before = path.read_bytes()
        after = change(before, manufacturer, old, new)
        if after != before:
            path.write_bytes(after)
            changed.append(path)
    return changed


def rename_projects(root, new, old):
    """Names the projects after the plugin. One that was given another name by hand keeps it, and nothing is
    overwritten. Returns the new paths."""
    stems = {PROJECT_NAME, f"{TEMPLATE[0]} {PROJECT_NAME}", f"{old} {PROJECT_NAME}"}
    renamed = []
    for path in sorted((Path(root) / PROJECTS).glob("*/*")):   # a .logicx is a folder; its inside keeps its names
        target = path.with_name(f"{new} {PROJECT_NAME}{path.suffix}")
        if path.stem in stems and path.suffix.lower() in (".cpr", ".rpp", ".logicx") and not target.exists():
            renamed.append(path.rename(target))
    return renamed


def ask(question, default):
    return input(f"{question} [{default}]: ").strip() or default


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name")
    parser.add_argument("--code")
    parser.add_argument("--siblings", type=Path)
    parser.add_argument("--yes", action="store_true", help="ask nothing")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    config = args.root / "config.cmake"
    with open(config, encoding="utf-8", newline="") as file:   # newline="": keep the file's own line endings
        text = file.read()
    old = (setting(text, "wPLUGIN_NAME"), setting(text, "wPLUGIN_CODE"))
    manufacturer = setting(text, "wPLUGIN_MANUFACTURER_CODE")

    name = args.name or (old[0] if args.yes else ask("Plugin name", old[0]))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]*", name):
        sys.exit(f'"{name}": a plugin name is letters, digits, spaces, - and _')
    if name == TEMPLATE[0]:
        sys.exit("The new plugin needs a name of its own (--name)")

    taken = taken_codes(args.siblings or args.root.resolve().parent, args.root, name)
    own = old[1] if not problem(old[1], taken) else ""   # a plugin that already has its own code keeps it
    code = args.code or own or suggest(name, taken)
    if not args.yes and not args.code:
        print(f"Plugin code for {name}: hosts know the plugin by it, and it never changes after a release.")
        code = ask("Enter to accept, or type another", code)
        while problem(code, taken):
            print(f"  {problem(code, taken)}")
            code = ask("Enter to accept, or type another", own or suggest(name, taken))
    if problem(code, taken):
        sys.exit(f"Plugin code {code}: {problem(code, taken)}")

    text = with_setting(with_setting(text, "wPLUGIN_NAME", name), "wPLUGIN_CODE", code)
    with open(config, "w", encoding="utf-8", newline="") as file:
        file.write(text)
    print(f"Plugin name: {name}\nPlugin code: {code} (checked against {len(taken)} codes in use beside this repository)")
    changed = retarget_projects(args.root, manufacturer, (name, code))
    if old != TEMPLATE:
        changed += retarget_projects(args.root, manufacturer, (name, code), old)
    for path in changed:
        print(f"{name} is in the slot of {path.relative_to(args.root).as_posix()}")
    for path in rename_projects(args.root, name, old[0]):
        print(f"Project named {path.relative_to(args.root).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
