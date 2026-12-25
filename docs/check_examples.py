"""Compare the tables and config blocks of the docs with the source files.

Reads the source as text and AST. It never imports the package.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "ovos_PHAL_sensors"
errors = []
counts = {}


def check(label, expected, found):
    counts[label] = counts.get(label, 0) + 1
    if expected != found:
        errors.append(f"{label}: code {expected!r}, docs {found!r}")


def page(name):
    return (ROOT / name).read_text(encoding="utf-8")


def tree(name):
    return ast.parse((PKG / name).read_text(encoding="utf-8"))


def rows(text):
    """Yield (header, cells) for each row of each markdown table."""
    header = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
        elif set(line) - set("|- "):
            yield header, cells


def bare(cell):
    return cell.strip("`")


# sensor classes: defaults of the dataclass fields, resolved through the bases
classes = {}
for path in sorted((PKG / "sensors").rglob("*.py")):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ClassDef):
            fields = {s.target.id: s.value.value for s in node.body
                      if isinstance(s, ast.AnnAssign) and isinstance(s.value, ast.Constant)}
            procs = [c.args[0].value for c in ast.walk(node)
                     if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "_find_proc"]
            classes[node.name] = ([b.id for b in node.bases if isinstance(b, ast.Name)],
                                  fields, procs, path.stem)


def field(cls, name):
    bases, fields = classes[cls][:2]
    if name in fields:
        return fields[name]
    for base in bases:
        if base in classes:
            value = field(base, name)
            if value is not None:
                return value
    return None


def rate(cls):
    if field(cls, "_once"):
        return "once"
    return "15 min" if field(cls, "_slow") else "each cycle"


assert "15 * 60" in (PKG / "device.py").read_text(), "slow interval changed"

# config keys and defaults
init = tree("__init__.py")
defaults, flag_keys = {}, {}
for node in ast.walk(init):
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "self.config.get":
        key = node.args[0].value
        defaults[key] = ast.literal_eval(node.args[1]) if len(node.args) > 1 else None
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "OVOSDevice":
        for kw in node.keywords:
            flag_keys[kw.arg] = kw.value.args[0].value
defaults["mqtt_config"] = {}
defaults["standalone"] = None
assert 'conf.get("standalone")' in (PKG / "__main__.py").read_text()


def shown(value):
    return "not set" if value is None else f"`{json.dumps(value)}`"


documented = set()
for name in ("readme.md", "docs/configuration.md"):
    for header, cells in rows(page(name)):
        if header[:2] == ["Key", "Default"]:
            key = bare(cells[0])
            check(f"{name} key {key}", shown(defaults.get(key, "unknown key")), cells[1])
            if name != "readme.md":
                documented.add(key)
check("set of config keys", sorted(defaults), sorted(documented))

# mqtt_config keys and defaults, from the field list in the comments of device.py.
# The list has no use_tls and no default for host: those are not compared.
fields = dict(re.findall(r"^\s*# (\w+): (?:str|Optional\[\w+\])(?: = (\S+))?$",
                         (PKG / "device.py").read_text(encoding="utf-8"), re.M))
table = {bare(c[0]): c[1] for h, c in rows(page("docs/home-assistant.md"))
         if h[:2] == ["Key", "Default"]}
check("mqtt_config keys", sorted(fields), sorted(set(table) - {"use_tls"}))
for key, default in fields.items():
    if not default:
        print(f"not compared: default of mqtt_config key {key}")
        continue
    value = ast.literal_eval(default)
    check(f"mqtt_config default of {key}", "not set" if value is None else f"`{value}`", table.get(key))
print("not compared: mqtt_config key use_tls")

# config blocks
for name in ["readme.md"] + [f"docs/{p.name}" for p in sorted((ROOT / "docs").glob("*.md"))]:
    for n, block in enumerate(re.findall(r"```json\n(.*?)```", page(name), re.S)):
        conf = json.loads(block)["PHAL"]["ovos-PHAL-sensors"]
        check(f"{name} block {n} unknown keys", [], sorted(set(conf) - set(defaults) - {"enabled"}))
        if name == "docs/configuration.md" and n == 0:
            check("default block", {k: v for k, v in defaults.items() if v is not None}, conf)

# sensor tables, one section for each group flag
device = next(n for n in ast.walk(init) if isinstance(n, ast.ClassDef) and n.name == "OVOSDevice")
prop = next(n for n in device.body if isinstance(n, ast.FunctionDef) and n.name == "sensors")
groups = {}
for node in prop.body:
    if isinstance(node, ast.If):
        attr = re.search(r"self\.(\w+)", ast.unparse(node.test)).group(1)
        found = [c.func.id for c in ast.walk(node) if isinstance(c, ast.Call)
                 and getattr(c.func, "id", None) in classes]
        if found:
            groups[flag_keys[attr]] = found
for flag, module in (("bluetooth_sensors", "blue"), ("wifi_sensors", "wifiscan")):
    groups[flag] = [c for c, v in classes.items() if v[3] == module and v[0]
                    and field(c, "unique_id") is not None]

sections = dict(re.findall(r"^## [^\n]*\(`(\w+)`\)\n(.*?)(?=^## |^---$)",
                           page("docs/sensors.md"), re.S | re.M))
check("sensor sections", sorted(groups), sorted(sections))
for flag, expected in groups.items():
    table = [(h, c) for h, c in rows(sections.get(flag, "")) if h[:2] == ["Id", "Class"]]
    check(f"classes of {flag}", sorted(expected), sorted(bare(c[1]) for _, c in table))
    group = re.search(r"Group `(\w+)`", sections.get(flag, ""))
    for header, cells in table:
        cls = bare(cells[1])
        if cls not in classes:
            continue
        check(f"rate of {cls}", rate(cls), cells[3])
        if flag not in ("bluetooth_sensors", "wifi_sensors"):
            check(f"id of {cls}", field(cls, "unique_id"), bare(cells[0]))
            check(f"group of {cls}", field(cls, "device_name"), group and group.group(1))
        if header[2] == "Process":
            check(f"process of {cls}", classes[cls][2], re.findall(r"`([^`]+)`", cells[2]))

# throttle state values
states = {n.value.value for c in ast.walk(tree("sensors/throttle.py"))
          if isinstance(c, ast.ClassDef) and c.name == "ThrottleStateSensor"
          for f in c.body if isinstance(f, ast.FunctionDef) and f.name == "value"
          for n in ast.walk(f) if isinstance(n, ast.Return)}
listed = set()
for line in sections["rpi_sensors"].split("The values of `throttle_state`:")[1].splitlines():
    if line.startswith("- "):
        listed.update(re.findall(r"`([^`]+)`", line.split(":")[0]))
check("throttle states", sorted(states), sorted(listed))

# bus message fields and types
logger = next(n for n in ast.walk(tree("loggers/base.py"))
              if isinstance(n, ast.ClassDef) and n.name == "MessageBusLogger")
keys = [k.value for d in ast.walk(logger) if isinstance(d, ast.Dict) for k in d.keys]
types = [c.args[0].value for c in ast.walk(logger)
         if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "Message"]
bus = list(rows(page("docs/bus-messages.md")))
check("bus fields", sorted(set(keys)), sorted(bare(c[0]) for h, c in bus if h[0] == "Field"))
check("bus types", sorted(types), sorted(bare(c[0]) for h, c in bus if h[0] == "Message type"))

# extras, entry point and command
project = tomllib.loads(page("pyproject.toml"))["project"]
extras = {k: v for k, v in project["optional-dependencies"].items()}
table = {bare(c[0]): c[2] for h, c in rows(page("readme.md")) if h[0] == "Extra"}
check("extras", sorted(extras), sorted(table))
for extra, packages in extras.items():
    if extra != "extras":
        check(f"package of {extra}", [re.split(r"[<>=]", p)[0] for p in packages],
              [bare(table.get(extra, ""))])
check("entry point", ["ovos-PHAL-sensors"], list(project["entry-points"]["opm.phal"]))
check("command", ["ovos-sensors"], list(project["scripts"]))

for error in errors:
    print(error)
print(f"compared: {sum(counts.values())}, differences: {len(errors)}")
sys.exit(1 if errors else 0)
