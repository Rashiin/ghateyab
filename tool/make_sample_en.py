"""Write the English sample: three made-up plants whose storekeepers describe the same parts in their
own words, in English, Spanish and German. The true part of every row is kept in a separate file so
the rules can be scored.

Run with: python3 tool/make_sample_en.py
"""
import csv
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent / "en"
rng = random.Random(1405)

# (id, brand, part number, kind, unit price in euros)
PARTS = [
    ("b6205rs", "SKF", "6205-2RS", "bearing", 9),
    ("b6205rsc3", "SKF", "6205-2RS C3", "bearing", 11),
    ("b6205z", "SKF", "6205-2Z", "bearing", 8),
    ("b6206rs", "FAG", "6206-2RSR", "bearing", 12),
    ("b6308", "NSK", "6308DDU", "bearing", 24),
    ("c25", "Siemens", "3RT2025-1BB40", "contactor", 68),
    ("c26", "Siemens", "3RT2026-1BB40", "contactor", 74),
    ("lc1", "Schneider", "LC1D18BD", "contactor", 55),
    ("plc", "Siemens", "6ES7214-1AG40-0XB0", "plc", 420),
    ("vfd", "Danfoss", "FC-302P5K5T5E20H1", "drive", 2150),
    ("vfd2", "Danfoss", "FC-302P7K5T5E20H1", "drive", 2680),
    ("prox", "Omron", "E2E-X5ME1", "sensor", 46),
    ("prox2", "Omron", "E2E-X5ME2", "sensor", 46),
    ("ifm", "IFM", "IG5594", "sensor", 61),
    ("cyl", "Festo", "DSBC-50-125-PPVA-N3", "cylinder", 190),
    ("cyl2", "Festo", "DSBC-50-100-PPVA-N3", "cylinder", 182),
    ("smc", "SMC", "CDQ2B32-20DZ", "cylinder", 88),
    ("belt", "Optibelt", "SPB 1250", "belt", 21),
    ("belt2", "Optibelt", "SPB 1400", "belt", 23),
    ("filt", "Hydac", "0110 D 010 BN4HC", "filter", 64),
    ("filt2", "Hydac", "0110 D 020 BN4HC", "filter", 64),
    ("seal", "Burgmann", "MG1/35-G60", "seal", 310),
    ("pump", "Grundfos", "CR 5-8", "pump", 1460),
    ("chain", "Renold", "12B-1", "chain", 39),
]

# How each plant writes a kind of part. {b} is the brand as that storekeeper writes it, {p} the number.
STYLE = {
    "bearing": ["Bearing {b} {p}", "BRG {b} {p} conveyor", "Rodamiento {b} {p}", "Kugellager {b} {p} Pumpe", "{b} {p} ball bearing"],
    "contactor": ["Contactor {b} {p}", "{b} contactor {p} 24VDC", "Schütz {b} {p}", "Contactor {p} {b} para cuadro 3"],
    "plc": ["PLC {b} {p}", "CPU 1214C {b} {p}", "Autómata {b} {p}"],
    "drive": ["Inverter {b} {p}", "Variador {b} {p} mezcladora", "Frequenzumrichter {b} {p}"],
    "sensor": ["Proximity sensor {b} {p} M18", "Sensor inductivo {b} {p}", "Näherungsschalter {b} {p}"],
    "cylinder": ["Cylinder {b} {p}", "Cilindro neumático {b} {p}", "Zylinder {b} {p} Presse"],
    "belt": ["V-belt {b} {p}", "Correa {b} {p} compresor", "Keilriemen {b} {p}"],
    "filter": ["Filter element {b} {p}", "Elemento filtrante {b} {p}", "Filterelement {b} {p}"],
    "seal": ["Mechanical seal {b} {p}", "Cierre mecánico {b} {p} bomba"],
    "pump": ["Pump {b} {p}", "Bomba {b} {p}"],
    "chain": ["Roller chain {b} {p} line 2", "Cadena {b} {p}"],
}
SPELL = {"Siemens": ["SIEMENS", "Siemens"], "Schneider": ["Schneider", "SCHNEIDER ELECTRIC"],
         "Danfoss": ["Danfoss", "DANFOSS"], "Omron": ["Omron", "OMRON"], "Festo": ["Festo", "FESTO"]}


def spaced(pn: str) -> str:
    """Write a number the way a hurried storekeeper might: hyphens dropped or turned into spaces."""
    r = rng.random()
    if r < 0.5:
        return pn
    if r < 0.75:
        return pn.replace("-", " ")
    return pn.replace("-", "")


PLANTS = ["Plant A · Detergents", "Plant B · Paper", "Plant C · Plastics"]
rows, truth = [], {}
n = 0
for pid, brand, pn, kind, price in PARTS:
    plants = rng.sample(PLANTS, rng.choice([1, 2, 2, 3, 3]))
    for plant in plants:
        for _ in range(rng.choice([1, 1, 1, 2])):  # sometimes coded twice in one plant
            n += 1
            b = rng.choice(SPELL.get(brand, [brand, brand.upper()]))
            desc = rng.choice(STYLE[kind]).format(b=b, p=spaced(pn))
            code = f"{plant[6]}-{4000 + n}"
            rows.append([plant, code, desc, rng.randint(0, 12), price])
            truth[code] = {"part": pid, "identifiable": True}

# Rows a storekeeper wrote too briefly to identify. They must never join a group.
for plant, desc in [("Plant A · Detergents", "Bearing 6205 rubber seals"), ("Plant B · Paper", "Contactor 25A coil 24V"),
                    ("Plant C · Plastics", "SKF bearing for mixer"), ("Plant B · Paper", "Belt for compressor, see drawing"),
                    ("Plant A · Detergents", "Sensor M18 PNP"), ("Plant C · Plastics", "Filtro hidráulico 10 micras")]:
    n += 1
    code = f"{plant[6]}-{4000 + n}"
    rows.append([plant, code, desc, rng.randint(0, 6), ""])
    truth[code] = {"part": None, "identifiable": False}

rng.shuffle(rows)
OUT.mkdir(exist_ok=True)
with open(OUT / "sample.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Plant", "Item code", "Description", "Stock", "Unit price (EUR)"])
    w.writerows(rows)
(OUT / "sample_truth.json").write_text(json.dumps(truth, indent=1))
print(len(rows), "rows")
