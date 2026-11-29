"""Rendert die Home-Assistant-Templates gegen typische Zigbee2MQTT-Nachrichten.
    python test/test_homeassistant.py   (pip install jinja2 pyyaml)"""
import os, sys, types, yaml, jinja2

env = jinja2.Environment()
cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "homeassistant", "brunnen.yaml"),
                          encoding="utf-8"))
fails = 0

def fail(msg):
    global fails
    fails += 1
    print("FEHLER", msg)

# --- MQTT-Sensoren ----------------------------------------------------------
cases = [
    ({"action": "D=1200;S=0;T=9"},  {"Distanz": "120.0", "Sensorstatus": "OK", "Schachttemperatur": "9"}),
    ({"action": "D=2998;S=0;T=12"}, {"Distanz": "299.8", "Sensorstatus": "OK", "Schachttemperatur": "12"}),
    ({"action": "D=0;S=1;T=10"},    {"Distanz": "None", "Sensorstatus": "kein Echo", "Schachttemperatur": "10"}),
    ({"action": "D=0;S=2;T=-5"},    {"Distanz": "None", "Sensorstatus": "instabil", "Schachttemperatur": "-5"}),
]
keep = [{"action": ""}, {"action": None}, {"linkquality": 120}, {"action": "irgendwas"}]

for s in cfg["mqtt"]["sensor"]:
    key = s["name"].split()[-1]
    tpl = env.from_string(s["value_template"])
    render = lambda c, prev: tpl.render(value_json=c, this=types.SimpleNamespace(state=prev)).strip()
    for c, exp in cases:
        out = render(c, "unknown")
        if out != exp[key]: fail(f"{s['name']} {c} -> {out!r}, erwartet {exp[key]!r}")
    for c in keep:
        for prev, exp in (("unknown", "None"), ("unavailable", "None"), ("123.4", "123.4")):
            try: out = render(c, prev)
            except Exception as e: out = f"{type(e).__name__}: {e}"
            if out != exp: fail(f"{s['name']} {c} prev={prev} -> {out!r}, erwartet {exp!r}")

# --- Berechnete Wasserhoehe -------------------------------------------------
sens = cfg["template"][0]["sensor"][0]
for mount, dist, exp_state, exp_avail in [
        ("300.0", "120.0", "180.0", "True"),
        ("300.0", "299.8", "0.2", "True"),
        ("250.0", "260.0", "0", "True"),          # Distanz > Montagehoehe -> 0, nicht negativ
        ("300.0", "unknown", None, "False"),      # Sensorfehler -> Wasserhoehe nicht verfuegbar
        ("300.0", "unavailable", None, "False"),
        ("unknown", "120.0", None, "False")]:
    st = {"input_number.brunnen_montagehoehe": mount, "sensor.brunnen_distanz": dist}
    g = {"states": lambda e: st[e], "has_value": lambda e: st[e] not in ("unknown", "unavailable")}
    avail = env.from_string(sens["availability"]).render(**g).strip()
    if avail != exp_avail: fail(f"Wasserhoehe availability {mount}/{dist} -> {avail}")
    if exp_state is not None:
        out = env.from_string(sens["state"]).render(**g).strip()
        if out != exp_state: fail(f"Wasserhoehe {mount} - {dist} -> {out!r}, erwartet {exp_state!r}")

ids = [s["unique_id"] for s in cfg["mqtt"]["sensor"]] + [sens["unique_id"]]
if len(ids) != len(set(ids)): fail("unique_id doppelt")
print(f"{fails} FEHLER" if fails else "Home-Assistant-Templates OK")
sys.exit(fails != 0)
