# SP-06 Inverter installation and fault codes

Owner: service. Version 5, June 2026.
Made up for the fictional company Solvi. Not real installation guidance.

## 1 Purpose

The inverter is the part that fails most often and the part customers notice first. Most repeat faults come from placement and settings, not from the inverter itself.

## 2 Placement, clearance and ventilation

Keep the clearances on the data sheet on every side. Do not mount the inverter in direct sun, above a heat source or in a closed cupboard. Hot inverters reduce their output and shut down with E-307.

## 3 Firmware and grid settings

Update the firmware to the latest approved version at commissioning. Set the grid code for the country of the installation. Record the firmware version and grid code in the handover pack (SP-05).

## 4 Fault codes

These codes are used across Solvi's inverter range (INV-5, INV-8, INV-15, INV-30).

| Code | Meaning | First check |
|---|---|---|
| E-101 | Isolation fault on the DC side | Strings and connectors for water or damage (SP-07) |
| E-204 | Grid overvoltage | Grid code and firmware (section 3) |
| E-307 | Overtemperature | Clearance and airflow (section 2) |
| E-412 | Communication lost | Gateway pairing and network (SP-10) |
| E-518 | DC overvoltage | String design against the inverter data sheet |

## 5 Commissioning checklist

Commissioning is done with the checklist in the app, step by step: firmware, grid code, string voltages, export limit, monitoring. A step marked "later" keeps the job open.

## 6 Repeat faults

If the same code returns twice within 30 days, the service manager reviews the case before the next visit.
