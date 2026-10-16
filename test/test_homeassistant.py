"""Rendert die Home-Assistant-Templates gegen typische Zigbee2MQTT-Nachrichten.
    python test/test_homeassistant.py   (pip install jinja2 pyyaml)"""
import os, sys, yaml, jinja2, types
env = jinja2.Environment()
cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "homeassistant", "brunnen.yaml"), encoding="utf-8"))
cases = [{"action": "L=2;D=2998;S=0;T=12"}, {"action": "irgendwas"}, {"action": "L=1800;D=1200;S=0;T=9"}, {"action": "L=0;D=0;S=1;T=10"},
         {"action": "L=0;D=0;S=2;T=-5"}, {"action": ""}, {"action": None},
         {"linkquality": 120}]
expect = {"Brunnen Wasserhoehe": "180.0", "Brunnen Sensorstatus": "OK", "Brunnen Schachttemperatur": "9"}
fails = 0
for s in cfg["sensor"]:
    tpl = env.from_string(s["value_template"])
    for prev in ("unknown", "123.4"):
        for c in cases:
            try: out = tpl.render(value_json=c, this=types.SimpleNamespace(state=prev)).strip()
            except Exception as e: out = f"FEHLER {type(e).__name__}: {e}"
            bad = out.startswith("FEHLER") or out in ("unknown", "unavailable") and s.get("unit_of_measurement")
            if c.get("action", "").startswith("L=1800") if c.get("action") else False: bad = bad or out != expect[s["name"]]
            fails += bool(bad)
            if bad: print(f"FEHLER {s['name']} prev={prev} {c} -> {out}")
print(f"{fails} FEHLER" if fails else "Home-Assistant-Templates OK")
sys.exit(fails != 0)
