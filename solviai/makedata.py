"""
Solvi AI: generated deviations for the deviation assistant.

Reads Solvi's generated data (run generator/generate.py first) and writes two files to solviai/data/:
  deviations.csv  500 deviations with free text, written the way a field worker would write them
  truth.csv       what each text really says: event, root cause, action, procedure section, planted personal data

The truth file is the answer key. Extraction, search and anonymisation are scored against it,
so the model never sees it.

All data is made up. About a quarter of the texts carry planted personal data, so the anonymisation
step has something to find. The names, emails and street addresses are invented, and the phone
numbers are random digits.

Run:  python solviai/makedata.py
"""
import csv, json, os, random, re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SOLVI = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "data")
PROCEDURES = os.path.join(HERE, "procedures")
rnd = random.Random(2027)

def read(path):
    with open(os.path.join(SOLVI, path), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

# ---------------------------------------------------------------- root causes and actions
ROOT_CAUSES = {
    "RC01": "Step skipped under time pressure",
    "RC02": "Wrong or missing part on the van",
    "RC03": "Part not rated for outdoor use",
    "RC04": "Drawing missing or not updated",
    "RC05": "Work done in bad weather",
    "RC06": "Torque or crimp not checked",
    "RC07": "Damaged or uninspected delivery",
    "RC08": "Firmware or settings out of date",
    "RC09": "Connectors from different makers",
    "RC10": "Paperwork done after leaving site",
    "RC11": "Animal damage",
    "RC12": "Too little clearance or ventilation",
}

# code: (the action, the procedure section it comes from, how a worker writes it when done)
ACTIONS = {
    "A01": ("Restock the label kit and add it to the van check", "SP-01 section 4",
            "Fitted labels from the spare kit and ordered a new kit for the van."),
    "A02": ("Fit the missing labels and photograph them", "SP-01 section 5",
            "Fitted the missing labels and added photos to the handover pack."),
    "A03": ("Replace with UV rated labels", "SP-01 section 3",
            "Replaced them with UV rated labels from the kit."),
    "A04": ("Replace the ties with UV rated ties or steel clips", "SP-02 section 3",
            "Replaced the ties with UV rated ties."),
    "A05": ("Mark the route on the drawing and reroute where needed", "SP-02 section 2",
            "Marked the actual route on the drawing."),
    "A06": ("Fit edge protection and conduit", "SP-02 section 4",
            "Fitted edge protection and conduit."),
    "A07": ("Retorque and mark with torque paint", "SP-03 section 3",
            "Retorqued the clamp and marked it with torque paint."),
    "A08": ("Replace the conductor with the size on the design sheet", "SP-03 section 2",
            "Replaced the conductor with the size on the design sheet."),
    "A09": ("Replace the clamp with an outdoor rated bimetal clamp", "SP-03 section 4",
            "Replaced the clamp with an outdoor rated bimetal clamp."),
    "A10": ("Reseal in dry weather and check from below", "SP-04 section 3",
            "Resealed in dry weather and checked from the attic."),
    "A11": ("Replace with the flashing kit for the roof type", "SP-04 section 2",
            "Replaced it with the right flashing kit for the roof."),
    "A12": ("Add the penetration to the drawing", "SP-04 section 4",
            "Added the penetration to the drawing."),
    "A13": ("Complete the pack on site and sign it the same day", "SP-05 section 4",
            "Completed the pack and the team lead signed it."),
    "A14": ("Add the missing photos to the handover pack", "SP-05 section 3",
            "Took the missing photos and added them to the pack."),
    "A15": ("Update the as built drawing", "SP-05 section 2",
            "Updated the as built drawing."),
    "A16": ("Update the firmware and set the grid code", "SP-06 section 3",
            "Updated the firmware and set the grid code."),
    "A17": ("Move the inverter or clear space for airflow", "SP-06 section 2",
            "Moved the inverter to get airflow."),
    "A18": ("Redo the commissioning checklist", "SP-06 section 5",
            "Went through the commissioning checklist again."),
    "A19": ("Replace with a matched pair from one maker", "SP-07 section 2",
            "Replaced the pair with matched connectors from one maker."),
    "A20": ("Recrimp with the maker's tool and pull test", "SP-07 section 3",
            "Recrimped with the maker's tool and pull tested."),
    "A21": ("Repair the cable and fit mesh", "SP-07 section 6",
            "Repaired the cable and fitted mesh around the panels."),
    "A22": ("Replace the connector and fix it off the roof surface", "SP-07 section 4",
            "Replaced the connector and fixed it to the rail, off the roof."),
    "A23": ("Quarantine the battery and report to the supplier", "SP-08 section 3",
            "Battery put in quarantine and reported to the supplier."),
    "A24": ("Acclimatise the battery and record its temperature", "SP-08 section 5",
            "Let the battery warm up indoors and recorded the temperature."),
    "A25": ("Do the ventilation check and fix ventilation before use", "SP-09 section 3",
            "Did the ventilation check and added a vent before start up."),
    "A26": ("Stop and do the safe job analysis", "SP-09 section 5",
            "Stopped and did the safe job analysis before going on."),
    "A27": ("Turn the current sensors and check import and export", "SP-10 section 2",
            "Turned the current sensors and checked import and export."),
    "A28": ("Update the gateway firmware and pair it again", "SP-10 section 3",
            "Updated the gateway firmware and paired it again."),
    "A29": ("Replace with the meter on the design sheet", "SP-10 section 2",
            "Replaced it with the meter on the design sheet."),
    "A30": ("Run exposed cables in conduit", "SP-02 section 4",
            "Ran the exposed cable in conduit."),
    "A31": ("Check and photograph packaging and shock indicator at receipt", "SP-08 section 2",
            "Checked the packaging and the shock indicator and added photos."),
}

# ---------------------------------------------------------------- scenarios
# One scenario is one kind of deviation: what was found (ev), why (why), the right action, and how often it happens.
def S(key, cat, rc, event, act, ev, why, weight=1, sev="Medium", code=""):
    return dict(key=key, cat=cat, rc=rc, event=event, act=act, ev=ev, why=why, weight=weight, sev=sev, code=code)

SCENARIOS = [
    S("label-kit", "Labelling", "RC02", "DC isolator label missing", "A01",
      ["No label on the DC isolator.", "DC isolator not labelled.", "Isolator by the inverter has no solar label."],
      ["Crew said the van had no label kit left.", "Label kit was empty on the day.", "No labels in the van, planned to come back with them."], 35),
    S("label-skipped", "Labelling", "RC01", "Main board label missing", "A02",
      ["Main board has no solar warning label.", "Missing label at the main switch.", "No warning label on the main board."],
      ["Job was finished in a hurry before the next site.", "Step was skipped to make the next job.", "Crew ran out of time at the end of the day."], 35),
    S("label-faded", "Labelling", "RC03", "Labels faded or unreadable", "A03",
      ["Inverter warning label has faded and cannot be read.", "Labels on the DC isolator are bleached by the sun.", "Cable markers outdoors are unreadable."],
      ["Looks like paper labels from an office printer.", "Labels are not the UV rated type.", "Printed labels used instead of the kit."], 30, "Low"),

    S("ties-uv", "Cable routing", "RC03", "Cable ties broken", "A04",
      ["Several cable ties on the roof have snapped and DC cable hangs loose.", "Broken cable ties along the rail, cables resting on the roof.", "Brittle ties, two runs loose in the wind."],
      ["Ties are ordinary nylon, not UV rated.", "Indoor cable ties used outdoors.", "Ties are not the UV rated type."], 35),
    S("route-drawing", "Cable routing", "RC04", "Cable route differs from drawing", "A05",
      ["DC cable runs a different way than the drawing shows.", "Cable route not as on the drawing, found it through the attic.", "Could not find the cable route, the drawing shows another entry."],
      ["Route was changed on site and the drawing was never updated.", "No route was drawn before work started.", "Crew chose the route on the day."], 30, "Low"),
    S("edge-protection", "Cable routing", "RC01", "Cable over sharp edge without protection", "A06",
      ["DC cable passes the roof edge with no edge protection, insulation worn.", "Cable chafing on the gutter edge.", "Cable runs over a sharp steel edge without conduit."],
      ["Edge protection was skipped to finish on time.", "Crew meant to add conduit later.", "Finished in a rush, protection not fitted."], 25, "High"),
    S("route-animals", "Cable routing", "RC11", "Cable chewed by animals", "A30",
      ["DC cable under the panels has bite marks.", "Insulation chewed on the cable run along the roof.", "Signs of rodents, cable sheath damaged."],
      ["Mice or rats under the panels.", "Birds nesting under the array.", "Farm building with rodents, cable exposed."], 10, "High"),

    S("clamp-torque", "Earthing", "RC06", "Loose bonding clamp", "A07",
      ["Bonding clamp on the rail is loose.", "Earth clamp can be turned by hand.", "Loose bonding joint at the end of row 2."],
      ["No torque paint, so it was never checked with a torque wrench.", "Clamp not torqued at install.", "Torque wrench was not used."], 45, "High"),
    S("conductor-size", "Earthing", "RC02", "Undersized bonding conductor", "A08",
      ["Bonding conductor is thinner than the design sheet.", "Wrong size earth conductor between rails.", "Earth cable smaller than specified."],
      ["Right size was not on the van, a smaller one was used.", "Crew used what they had in the van.", "Van did not carry the size on the design sheet."], 30),
    S("clamp-corrosion", "Earthing", "RC03", "Corroded earth clamp", "A09",
      ["Earth clamp is corroded.", "White corrosion on the bonding joint.", "Clamp joining aluminium rail and copper conductor has corroded."],
      ["Clamp is not rated for outdoor use.", "Aluminium and copper joined without a bimetal connector.", "Indoor clamp used on the roof."], 25),

    S("seal-rain", "Roof penetration", "RC05", "Leak at roof penetration", "A10",
      ["Water stain in the attic under a roof mount.", "Leak at one of the roof penetrations.", "Damp wood under the mounting point."],
      ["Sealing was done in the rain.", "Sealant applied on a wet roof.", "Rain came before the sealant had cured."], 40, "High"),
    S("flashing-type", "Roof penetration", "RC02", "Wrong flashing for roof type", "A11",
      ["Flashing does not match the roof type.", "Mount kit is for another roof type.", "Wrong flashing, made for another roof type."],
      ["Right mounts were not on the van.", "Crew used the kit they had.", "Wrong mount kit was loaded on the van."], 35),
    S("penetration-drawing", "Roof penetration", "RC04", "Penetration not on drawing", "A12",
      ["Found a roof penetration that is not on the drawing.", "Extra penetration for the cable, not shown on the drawing.", "Drawing shows four mounts, there are six penetrations."],
      ["Drawing was not updated after changes on site.", "Penetrations were added on the day and not drawn.", "No one marked the extra holes."], 25, "Low"),

    S("pack-later", "Documentation", "RC10", "Handover pack incomplete", "A13",
      ["Handover pack is missing the string test record.", "Handover pack not complete, earthing record missing.", "Handover form only half filled in."],
      ["Pack was to be finished at the office and never was.", "Crew filled it in after leaving site and forgot items.", "Paperwork left for later."], 50, "Low"),
    S("photos-missing", "Documentation", "RC01", "Photos missing from handover pack", "A14",
      ["No photos of the labels in the handover pack.", "Missing photos of the roof penetrations.", "Only one photo of the whole roof, none of the details."],
      ["Photos skipped to save time.", "Crew rushed the end of the job.", "Not taken, the crew had another job the same day."], 25, "Low"),
    S("asbuilt", "Documentation", "RC04", "As built drawing not updated", "A15",
      ["As built drawing still shows the planned layout.", "Drawing in the pack does not match the installation.", "Panel layout on the drawing is wrong."],
      ["Changes on site were never put on the drawing.", "Drawing not updated after the layout changed.", "Old drawing copied into the pack."], 25, "Low"),

    S("grid-overvoltage", "Inverter", "RC08", "Inverter trips on grid overvoltage", "A16",
      ["Inverter shows E-204 several times a day.", "Repeated E-204 grid overvoltage trips.", "Customer reports the inverter stops at midday, the log shows E-204."],
      ["Firmware is two versions old.", "Grid code was set for the wrong country.", "Settings were never updated after install."], 45, code="E-204"),
    S("overtemperature", "Inverter", "RC12", "Inverter overheats", "A17",
      ["Inverter derates and shows E-307 on sunny afternoons.", "E-307 overtemperature in the log, unit very hot.", "Inverter shuts down with E-307."],
      ["Mounted in a closed cupboard with no airflow.", "Too little space above the inverter.", "Inverter in direct sun on a south wall."], 35, code="E-307"),
    S("commissioning", "Inverter", "RC01", "Commissioning not completed", "A18",
      ["Export limit not set, the grid company complained.", "Commissioning checklist only half done in the app.", "Inverter still running on factory settings."],
      ["Commissioning step marked later and never done.", "Crew skipped steps to finish before dark.", "Checklist not followed."], 20, "Low"),

    S("mixed-connectors", "Strings and connectors", "RC09", "Mismatched DC connectors", "A19",
      ["One string dead, burnt connector found.", "Connector melted at the panel end.", "String failure at a connector pair."],
      ["The two halves are from different makers.", "Mixed connector brands mated together.", "Connector does not match its pair."], 30, "High"),
    S("bad-crimp", "Strings and connectors", "RC06", "Bad crimp on DC connector", "A20",
      ["String voltage low, loose crimp in a connector.", "Connector pulled off the cable by hand.", "Hot spot at a connector on the thermal camera."],
      ["Crimped with pliers, not the maker's tool.", "Wrong crimp tool used.", "No pull test done after crimping."], 30),
    S("string-animals", "Strings and connectors", "RC11", "Cable chewed under panels", "A21",
      ["String dead, cable chewed through under the panels.", "Rodent damage to DC cable, string down.", "Bird nest under the panels, cable damaged."],
      ["No mesh around the panel edges.", "Animals got in under the array.", "Farm with rodents, no protection fitted."], 15, "High"),
    S("water-connector", "Strings and connectors", "RC05", "Water in DC connector", "A22",
      ["Inverter shows E-101 isolation fault after rain.", "E-101 in wet weather, water found in a connector.", "Isolation fault E-101, connector lying in water on the roof."],
      ["Connectors were mated in the rain.", "Connector left on the roof surface where water collects.", "Connection made in wet weather without caps."], 25, "High", "E-101"),

    S("battery-damaged", "Battery", "RC07", "Battery packaging damaged at delivery", "A23",
      ["Battery box was dented when it arrived.", "Packaging on the battery damaged at delivery.", "Battery delivered with a crushed corner on the box."],
      ["Damaged in transport from the supplier.", "Delivery was not refused at receipt.", "Supplier packed it badly."], sev="High"),
    S("battery-shock", "Battery", "RC07", "Shock indicator tripped", "A23",
      ["Shock indicator on the battery box had tripped.", "Red shock indicator on the battery packaging.", "Battery box shock label shows it was dropped."],
      ["Dropped or knocked in transport.", "Rough handling on the way from the supplier.", "Tripped before it reached the warehouse."], sev="High"),
    S("battery-uninspected", "Battery", "RC07", "Battery not checked at receipt", "A31",
      ["No receipt check recorded for the battery.", "Battery installed without a receipt check.", "Nobody checked the battery box at delivery."],
      ["Delivery signed for without looking.", "Receipt check skipped, the driver was in a hurry.", "No one at the warehouse when it arrived."]),
    S("battery-cold", "Battery", "RC01", "Battery not acclimatised", "A24",
      ["Battery installed at {temp} °C straight from the van.", "Battery was {temp} °C when installed, no time indoors.", "Installed the battery the same morning it came in at {temp} °C."],
      ["Crew was behind schedule.", "No time to let it warm up.", "Skipped to finish the job that day."], sev="High"),
    S("battery-sja", "Battery", "RC01", "Safe job analysis not done", "A26",
      ["No safe job analysis recorded for the battery job.", "Work started without a safe job analysis.", "SJA missing in the job."],
      ["Crew skipped it to save time.", "Done in a hurry and not recorded.", "Team lead was not on site and it was forgotten."]),
    S("battery-vent", "Battery", "RC12", "Battery room without ventilation check", "A25",
      ["Ventilation check not recorded before the battery was mounted.", "Battery in a small {location} with no ventilation check.", "No ventilation check, battery in a closed {location}."],
      ["The room was too small and nobody checked.", "Location chosen without the check.", "Clearances on the data sheet not checked."], sev="High"),

    S("meter-reversed", "Monitoring", "RC01", "Energy meter reversed", "A27",
      ["Battery charges from the grid at night.", "Meter shows export as import.", "Readings reversed in the app."],
      ["Current sensors fitted the wrong way and not checked at commissioning.", "Direction check skipped at commissioning.", "Nobody checked import and export at start up."], 35),
    S("not-reporting", "Monitoring", "RC08", "Installation not reporting", "A28",
      ["No data from the installation for two weeks.", "Monitoring offline, inverter shows E-412.", "App shows no production since the router was changed."],
      ["Gateway firmware out of date.", "Gateway lost its pairing after a network change.", "Old gateway firmware drops the connection."], 40, "Low", "E-412"),
    S("meter-type", "Monitoring", "RC02", "Wrong meter type", "A29",
      ["The meter is not the model on the design sheet.", "Wrong energy meter, the app cannot read it.", "Meter does not report battery flows."],
      ["The right meter was not on the van.", "Crew fitted an old meter from stock.", "Used the meter they had."], 25, "Low"),
]
BY_KEY = {s["key"]: s for s in SCENARIOS}

habit = {}  # installation id: the first root cause found there
def pick(cat, iid, sev=None):
    """Chooses a scenario. Half the time an installation repeats its first root cause, as real sites do,
    and a scenario with the same severity as the one Solvi already recorded is three times as likely."""
    options = [s for s in SCENARIOS if s["cat"] == cat]
    if iid in habit and rnd.random() < 0.5:
        options = [s for s in options if s["rc"] == habit[iid]] or options
    s = rnd.choices(options, [s["weight"] * (3 if s["sev"] == sev else 1) for s in options])[0]
    habit.setdefault(iid, s["rc"])
    return s

# ---------------------------------------------------------------- planted personal data (all invented)
FIRST = ["Kari", "Ola", "Ingrid", "Lars", "Nora", "Jonas", "Sigrid", "Emil", "Maja", "Henrik", "Astrid", "Even"]
LAST = ["Nordmann", "Testesen", "Prøvesen", "Demoberg", "Eksempelstad", "Fiktivsen"]
STREETS = ["Prøvevegen", "Testgata", "Demovegen", "Eksempelbakken", "Fiktivlia"]

def ascii_fold(s):
    return s.replace("ø", "o").replace("æ", "ae").replace("å", "a")

def phone():
    digits = rnd.choice("49") + "".join(rnd.choice("0123456789") for _ in range(7))
    p = f"{digits[:3]} {digits[3:5]} {digits[5:]}"
    return "+47 " + p if rnd.random() < 0.3 else p

def plant():
    """One sentence with made-up personal data, and the list of what it contains."""
    first, last = rnd.choice(FIRST), rnd.choice(LAST)
    name = f"{first} {last}"
    email = ascii_fold(f"{first}.{last}@example.com".lower())
    address = f"{rnd.choice(STREETS)} {rnd.randint(1, 60)}"
    tel = phone()
    kind = rnd.randrange(7)
    if kind == 0: return f"Owner {name} ({tel}) wants a call before the next visit.", [("name", name), ("phone", tel)]
    if kind == 1: return f"Contact on site: {name}, {tel}.", [("name", name), ("phone", tel)]
    if kind == 2: return f"{name} sent the photos from {email}.", [("name", name), ("email", email)]
    if kind == 3: return f"Key is with the neighbour at {address}.", [("address", address)]
    if kind == 4: return (f"Customer {name} at {address} asked for the report by email, {email}.",
                          [("name", name), ("address", address), ("email", email)])
    if kind == 5: return f"{first} on the crew says the same happened last week.", [("name", first)]
    return f"Call {tel} to get access to the roof.", [("phone", tel)]

# ---------------------------------------------------------------- writing the text
MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
OPENINGS = {
    "Handover check": ["Handover check.", "Found at handover.", "Handover check {date}."],
    "Annual inspection": ["Annual inspection.", "Found at the annual inspection {date}.", "Inspection {date}."],
    "Service visit": ["Service visit after a customer call.", "Service visit {date}.", "Called out by the customer."],
    "Battery job check": ["Battery job check.", "Found when checking the battery job.", "Battery job {job}."],
}
OPEN_ENDS = ["Not fixed yet, needs a new visit.", "Reported to service.", "Customer informed, follow up needed.",
             "Could not fix it on this visit.", "Needs a decision on what to do."]
PRODUCT_LINES = ["Unit: {p}.", "Product {p}.", "{p} on site."]

def write_text(sc, source, ctx):
    """Builds the free text. Returns the text and what it says, for the truth file."""
    d = ctx["found"]
    ctx = dict(ctx, date=f"{int(d[8:])} {MONTHS[int(d[5:7])]} {d[:4]}")
    style = rnd.choices(["terse", "normal", "detailed"], [30, 50, 20])[0]
    parts = []
    if style != "terse":
        parts.append(rnd.choice(OPENINGS[source]).format(**ctx))
    parts.append(rnd.choice(sc["ev"]).format(**ctx))
    if ctx["product"] and (style == "detailed" or (sc["cat"] in ("Inverter", "Battery", "Monitoring") and rnd.random() < 0.5)):
        parts.append(rnd.choice(PRODUCT_LINES).format(p=ctx["product"]))
    cause_in_text = rnd.random() < 0.85
    if cause_in_text:
        parts.append(rnd.choice(sc["why"]))
    action_in_text = rnd.random() < 0.6
    parts.append(ACTIONS[sc["act"]][2] if action_in_text else rnd.choice(OPEN_ENDS))
    personal = []
    if rnd.random() < 0.25:
        sentence, personal = plant()
        parts.insert(rnd.randint(1, len(parts)), sentence)
    text = " ".join(parts)
    if rnd.random() < 0.08:  # some people write everything in lower case
        text = text.lower()
        personal = [(t, v.lower()) for t, v in personal]
    return text, cause_in_text, action_in_text, personal

# ---------------------------------------------------------------- Solvi data
installs = {r["installation_id"]: r for r in read("assets/installation.csv")}
order_products = {}
for r in read("sales/sales_order_line.csv"):
    order_products.setdefault(r["order_id"], []).append(r["product_code"])

def product(iid, cat):
    """The product the deviation is about, taken from the installation's order."""
    codes = order_products.get(installs[iid]["order_id"], [])
    prefix = {"Inverter": "INV-", "Battery": "BAT-", "Monitoring": "MTR-", "Roof penetration": "MNT-",
              "Earthing": "MNT-", "Cable routing": "CBL-", "Strings and connectors": "CBL-"}.get(cat)
    return next((c for c in codes if prefix and c.startswith(prefix)), "")

rows = []
def add(sc, source, ref, iid, found, sev=None, **extra):
    ctx = dict(found=found, product=product(iid, sc["cat"]), job=ref, **extra)
    text, cause_in_text, action_in_text, personal = write_text(sc, source, ctx)
    rows.append(dict(source=source, source_ref=ref, installation_id=iid, found_date=found,
                     category=sc["cat"], product_code=ctx["product"], severity=sev or sc["sev"],
                     text=text, sc=sc, cause_in_text=cause_in_text, action_in_text=action_in_text, personal=personal))

# 1. Inspection deviations: Solvi already has them with category and severity. Here they get their free text.
inspections = read("hseq/inspection_deviation.csv")
for r in rnd.sample(inspections, 280):
    add(pick(r["category"], r["installation_id"], r["severity"]), r["source"], r["deviation_id"], r["installation_id"],
        r["found_date"], r["severity"])

# 2. Service visits after inverter faults and string failures, and some annual services that found monitoring problems.
visits = read("assets/service_visit.csv")
for kind, cat, n in [("Inverter fault repair", "Inverter", 70), ("String failure repair", "Strings and connectors", 50),
                     ("Annual service", "Monitoring", 30)]:
    for v in rnd.sample([v for v in visits if v["visit_type"] == kind], n):
        add(pick(cat, v["installation_id"]), "Service visit", v["visit_id"], v["installation_id"], v["visit_date"])

# 3. Battery jobs: the text matches a risk factor that Solvi's job and delivery data really show for that job.
deliveries = {d["delivery_id"]: d for d in read("supply/battery_delivery.csv")}
flagged = []
for j in read("delivery/job.csv"):
    if j["status"] != "Done": continue
    d = deliveries[j["delivery_id"]]
    flags = []
    if d["packaging_damage"] == "1": flags.append("battery-damaged")
    if d["shock_indicator_tripped"] == "1": flags.append("battery-shock")
    if d["inspected_at_receipt"] == "0" and not flags: flags.append("battery-uninspected")
    if j["acclimatised"] == "0" and float(j["battery_temp_c"]) < 5: flags.append("battery-cold")
    if j["sja_done"] == "0": flags.append("battery-sja")
    if j["ventilation_check_done"] == "0": flags.append("battery-vent")
    if flags: flagged.append((j, flags))
for j, flags in rnd.sample(flagged, 70):
    add(BY_KEY[rnd.choice(flags)], "Battery job check", j["job_id"], j["installation_id"], j["job_date"],
        temp=j["battery_temp_c"], location=j["location"].lower())

# ---------------------------------------------------------------- write, oldest first
rows.sort(key=lambda r: (r["found_date"], r["source"], r["source_ref"]))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "deviations.csv"), "w", newline="", encoding="utf-8") as f, \
     open(os.path.join(OUT, "truth.csv"), "w", newline="", encoding="utf-8") as g:
    dw, tw = csv.writer(f), csv.writer(g)
    dw.writerow(["deviation_id", "source", "source_ref", "installation_id", "customer_id", "site_id", "found_date",
                 "category", "product_code", "severity", "text"])
    tw.writerow(["deviation_id", "event", "root_cause_code", "root_cause", "cause_in_text", "action_code", "action",
                 "procedure_ref", "action_in_text", "error_code", "personal_data"])
    for n, r in enumerate(rows, 1):
        r["deviation_id"] = f"DN-{n:04d}"
        inst, sc = installs[r["installation_id"]], r["sc"]
        dw.writerow([r["deviation_id"], r["source"], r["source_ref"], r["installation_id"], inst["customer_id"],
                     inst["site_id"], r["found_date"], r["category"], r["product_code"], r["severity"], r["text"]])
        action, ref, _ = ACTIONS[sc["act"]]
        code = sc["code"] if sc["code"] and sc["code"].lower() in r["text"].lower() else ""
        tw.writerow([r["deviation_id"], sc["event"], sc["rc"], ROOT_CAUSES[sc["rc"]], int(r["cause_in_text"]),
                     sc["act"], action, ref, int(r["action_in_text"]), code,
                     json.dumps([{"type": t, "value": v} for t, v in r["personal"]], ensure_ascii=False)])

# ---------------------------------------------------------------- checks
def sections():
    """Every procedure section that exists, as 'SP-01 section 4'."""
    found = set()
    for name in sorted(os.listdir(PROCEDURES)):
        sp = "SP-" + name[2:4]
        with open(os.path.join(PROCEDURES, name), encoding="utf-8") as f:
            for line in f:
                m = re.match(r"## (\d+) ", line)
                if m: found.add(f"{sp} section {m.group(1)}")
    return found

existing = sections()
assert len(rows) == 500, len(rows)
assert len({r["deviation_id"] for r in rows}) == 500
assert all(r["installation_id"] in installs for r in rows)
assert all(ACTIONS[r["sc"]["act"]][1] in existing for r in rows)
assert all(ref in existing for _, ref, _ in ACTIONS.values())
assert all(v in r["text"] for r in rows for _, v in r["personal"])

print(f"deviations.csv  {len(rows)} rows,  truth.csv  {len(rows)} rows,  {len(existing)} procedure sections")
print("source:    ", dict(Counter(r["source"] for r in rows).most_common()))
print("category:  ", dict(Counter(r["category"] for r in rows).most_common()))
print("root cause:", dict(sorted(Counter(r["sc"]["rc"] for r in rows).items())))
print(f"cause in text {sum(r['cause_in_text'] for r in rows)},  action in text {sum(r['action_in_text'] for r in rows)},"
      f"  personal data in {sum(bool(r['personal']) for r in rows)} texts")
print("dates:", rows[0]["found_date"], "to", rows[-1]["found_date"])
