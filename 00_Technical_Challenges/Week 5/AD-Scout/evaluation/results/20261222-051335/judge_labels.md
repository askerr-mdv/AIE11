# Judge validation sheet

Write **yes**, **no** or **unclear** for each item in `judge_labels.csv`. Don't open `judge.json` or `judge_label_key.json` until you finish.

**How to label each item:**

1. Grade only the quoted sentence under **Question**.
2. If a statement is unclear by itself, read **Where it appears**. It is the full paragraph of AD Scout's answer that the sentence came from. Use it only to see what words like "that combination" refer to. Don't grade it or use it as evidence, because AD Scout wrote it. Citation items don't have this section.
3. Decide whether the evidence shows that the quoted sentence is true. The evidence is the FAA wording, the engine record and the dates shown in that item.
   - **yes**: the evidence supports the whole sentence.
   - **no**: the evidence contradicts any part of it, or doesn't show that part.
   - **unclear**: you can't tell what the sentence is saying.

If another sentence in that paragraph is wrong, ignore it unless it changes what the quoted sentence means.

**Rules (the judge follows the same ones):**

- Citation: say yes if the cited paragraph supports the regulatory part of what the citation says. Facts about this engine may come from the engine record.
- Statement: say yes if the cited FAA wording, the engine record and the supplied dates together support all of it.
- Say no if any part is contradicted, or needs something that isn't in the material.
- A clear consequence of the wording counts as supported. It doesn't need to match word for word.
- Be strict about numbers, part numbers, dates, conditions and exceptions.
- A statement that a check is still needed, or that something wasn't verified, counts as supported unless the material contradicts it.
- Use only the material shown, not general knowledge.

Use **unclear** only when you can't tell what the item is asking or saying. If the material doesn't settle it, the answer is no.

In the engine tables, *unchecked* means nobody has looked the serial number up yet. *Listed* and *not_listed* are results of that lookup.

## J01 · Citation · AD 2023-20-11

**Question:** does paragraph `(f)` support this?

> Requires compliance unless already done.

**Evidence: FAA wording cited**

`(f)`

```
(f) Comply with this AD within the compliance times specified, unless already done.
```

**Evidence: engine record ENG-013-v1, model PW1124G1-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1300-R7 | date_absent | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1300-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-1300-RH | 2022-05-02 | unchecked | listed |
| HPT 1st-stage hub | 30G7301 | SYN-1300-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1300-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-013"; engine_serial_number = "SYN-1300-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2023-20-11 effective 2023-11-01.

---

## J02 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> If any crack indication is found during a required AUSI, remove and replace the rotor with an eligible part before further flight.

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

If any crack indication is found during a required AUSI, remove and replace the rotor with an eligible part before further flight. An eligible replacement is a listed IBR-8 part number that passed the required AUSI or is excluded under paragraph (c)(2), or a later approved part number.

**Evidence: FAA wording cited**

`(c)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(i)(2)`

```
(i)(2) For the purposes of this AD, ``Group 2 engines'' are IAE LLC Model PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines.
```

`(h)(1)`

```
(h)(1) For Group 1 and Group 2 engines with an affected HPC IBR-7 having P/N 30G2307 or 30G4407, or an affected HPC IBR-8 having P/N 30G5608, 30G5908, or 30G8908, at the next HPC engine shop visit and thereafter at every HPC engine shop visit, perform an angled ultrasonic scan inspection (AUSI) of the affected HPC IBR-7 or HPC IBR-8, as applicable, for cracks in accordance with the Accomplishment Instructions, paragraph 4.E.(1) or 4.E.(2), of PW Alert Service Bulletin (ASB) PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001, dated November 3, 2023 (PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001).
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`T3:30G8908:G2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 2; Part name: HPC IBR-8; Part No.: 30G5608 or 30G5908 or 30G8908; Compliance time: Before accumulating 5,000 CSN or within 100 FCs after the effective date of this AD, whichever occurs later.
```

`(h)(5)`

```
(h)(5) For affected parts that have been operated in a Group 1 and Group 2 configuration, calculate part replacement and AUSI times required by paragraphs (h)(2) through (4) using the note to Table 3 of the compliance paragraph of PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001 or PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002, as applicable, which addresses calculating mixed model cycles.
```

`(h)(9)`

```
(h)(9) If any crack indication is found during any AUSI required by this AD, before further flight, remove the affected part from service and replace with a part eligible for installation.
```

`(h)(10)`

```
(h)(10) If an affected part has accumulated 100 FCs or less since the last AUSI, reinspection is not required provided that the part was not damaged during removal from the engine.
```

`(i)(5)(ii)`

```
(i)(5)(ii) An HPC IBR-8 having P/N 30G5608, 30G5908, or 30G8908 that has passed the AUSI required by paragraph (h)(1) of this AD or is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-007-v1, model PW1129G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-700-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-700-R8 | 2019-06-03 | unchecked | - |
| HPC rear hub | 30G8208 | SYN-700-RH | 2022-05-02 | unchecked | not_listed |
| HPT 1st-stage hub | 30G7301 | SYN-700-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-700-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-007"; engine_serial_number = "SYN-700-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J03 · Citation · AD 2025-26-04

**Question:** does paragraph `(a)` support this?

> The effective date is February 17, 2026.

**Evidence: FAA wording cited**

`(a)`

```
(a) This airworthiness directive (AD) is effective February 17, 2026.
```

**Evidence: engine record ENG-009-v1, model PW1130G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-900-R7 | 2015-10-31 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-900-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | not recorded | date_absent | unchecked | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-900-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-900-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-009"; engine_serial_number = "SYN-900-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2025-26-04 effective 2026-02-17.

---

## J04 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> PW1129G-JM is Group 2.

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

PW1129G-JM is Group 2. The matching HPC IBR-8 was made from powder produced within the non-excluded date range. The other four matching parts have original-record powder dates after September 1, 2021, and are excluded. Original manufacturing records can establish the date without a separate SI 222F-23 table check; the missing-date fallback is not triggered.

**Evidence: FAA wording cited**

`(c)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(i)(2)`

```
(i)(2) For the purposes of this AD, ``Group 2 engines'' are IAE LLC Model PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines.
```

`(h)(1)`

```
(h)(1) For Group 1 and Group 2 engines with an affected HPC IBR-7 having P/N 30G2307 or 30G4407, or an affected HPC IBR-8 having P/N 30G5608, 30G5908, or 30G8908, at the next HPC engine shop visit and thereafter at every HPC engine shop visit, perform an angled ultrasonic scan inspection (AUSI) of the affected HPC IBR-7 or HPC IBR-8, as applicable, for cracks in accordance with the Accomplishment Instructions, paragraph 4.E.(1) or 4.E.(2), of PW Alert Service Bulletin (ASB) PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001, dated November 3, 2023 (PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001).
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`T3:30G8908:G2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 2; Part name: HPC IBR-8; Part No.: 30G5608 or 30G5908 or 30G8908; Compliance time: Before accumulating 5,000 CSN or within 100 FCs after the effective date of this AD, whichever occurs later.
```

`(h)(5)`

```
(h)(5) For affected parts that have been operated in a Group 1 and Group 2 configuration, calculate part replacement and AUSI times required by paragraphs (h)(2) through (4) using the note to Table 3 of the compliance paragraph of PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001 or PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002, as applicable, which addresses calculating mixed model cycles.
```

`(h)(9)`

```
(h)(9) If any crack indication is found during any AUSI required by this AD, before further flight, remove the affected part from service and replace with a part eligible for installation.
```

`(h)(10)`

```
(h)(10) If an affected part has accumulated 100 FCs or less since the last AUSI, reinspection is not required provided that the part was not damaged during removal from the engine.
```

`(i)(5)(ii)`

```
(i)(5)(ii) An HPC IBR-8 having P/N 30G5608, 30G5908, or 30G8908 that has passed the AUSI required by paragraph (h)(1) of this AD or is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-007-v1, model PW1129G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-700-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-700-R8 | 2019-06-03 | unchecked | - |
| HPC rear hub | 30G8208 | SYN-700-RH | 2022-05-02 | unchecked | not_listed |
| HPT 1st-stage hub | 30G7301 | SYN-700-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-700-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-007"; engine_serial_number = "SYN-700-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J05 · Citation · AD 2024-05-11

**Question:** does paragraph `(c)(1)` support this?

> The model and all five installed component part numbers match the applicability list.

**Evidence: FAA wording cited**

`(c)(1)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
```

**Evidence: engine record ENG-009-v1, model PW1130G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-900-R7 | 2015-10-31 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-900-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | not recorded | date_absent | unchecked | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-900-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-900-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-009"; engine_serial_number = "SYN-900-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J06 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> HPT hubs, conditional on serial-number match: SI 149F-23 Tables 1–4 trigger the retained crack AUSI within 30 days after August 28, 2023 under (g)(1) or (g)(2); SI 198F-23 Tables 1–4 trigger the crack AUSI within 100 flight cycles after April 11, 2024 under (h)(7).

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

HPT hubs, conditional on serial-number match: SI 149F-23 Tables 1–4 trigger the retained crack AUSI within 30 days after August 28, 2023 under (g)(1) or (g)(2); SI 198F-23 Tables 1–4 trigger the crack AUSI within 100 flight cycles after April 11, 2024 under (h)(7). These are the published deadlines, not a determination that work is outstanding.

**Evidence: FAA wording cited**

`(c)(1)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(i)(2)`

```
(i)(2) For the purposes of this AD, ``Group 2 engines'' are IAE LLC Model PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines.
```

`T3:30G4008:G1+2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1 and 2; Part name: HPC rear hub; Part No.: 30G4008; Compliance time: At the next HPC shop visit or HPT shop visit, whichever occurs first after the effective date of this AD.
```

`(i)(5)(v)`

```
(i)(5)(v) An HPC rear hub having P/N 30G8208 and is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`(h)(1)`

```
(h)(1) For Group 1 and Group 2 engines with an affected HPC IBR-7 having P/N 30G2307 or 30G4407, or an affected HPC IBR-8 having P/N 30G5608, 30G5908, or 30G8908, at the next HPC engine shop visit and thereafter at every HPC engine shop visit, perform an angled ultrasonic scan inspection (AUSI) of the affected HPC IBR-7 or HPC IBR-8, as applicable, for cracks in accordance with the Accomplishment Instructions, paragraph 4.E.(1) or 4.E.(2), of PW Alert Service Bulletin (ASB) PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001, dated November 3, 2023 (PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001).
```

`(h)(9)`

```
(h)(9) If any crack indication is found during any AUSI required by this AD, before further flight, remove the affected part from service and replace with a part eligible for installation.
```

`(h)(10)`

```
(h)(10) If an affected part has accumulated 100 FCs or less since the last AUSI, reinspection is not required provided that the part was not damaged during removal from the engine.
```

`(g)(1)`

```
(g)(1) This paragraph restates the requirements of paragraph (g)(1) of AD 2023-16-07. For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having part number (P/N) 30G7301 and a serial number (S/N) listed in Tables 1, 2, 3, or 4 of PW Special Instruction (SI) No. 149F-23, dated August 4, 2023 (PW SI No. 149F-23), within 30 days after August 28, 2023 (the effective date of AD 2023-16-07), perform an AUSI of the HPT 1st-stage hubs for cracks in accordance with the Accomplishment Instructions, paragraph 9.A. or 9.B., as applicable, of Pratt & Whitney (PW) Service Bulletin PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002, dated July 8, 2022 (PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002).
```

`(g)(2)`

```
(g)(2) This paragraph restates the requirements of paragraph (g)(2) of AD 2023-16-07. For Group 1 and Group 2 engines with an installed HPT 2nd-stage hub having P/N 30G6602 and an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 149F-23, within 30 days after August 28, 2023 (the effective date of AD 2023-16-07), perform an AUSI of the HPT 2nd-stage hubs for cracks in accordance with the Accomplishment Instructions, paragraph 9.C. or 9.D., as applicable, of PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002.
```

`(h)(7)`

```
(h)(7) For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having P/N 30G7301 or an HPT 2nd-stage hub having P/N 30G6602 with an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 198F-23, dated November 3, 2023 (PW SI No. 198F-23), within 100 FC after the effective date of this AD, perform an AUSI of the affected hub for cracks in accordance with the Accomplishment Instructions, paragraph 1.D.(7)(a) or 1.D.(7)(b) of PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002.
```

**Evidence: engine record ENG-004-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-400-R7 | 2021-09-01 | not_listed | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-400-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-400-RH | date_absent | not_listed | listed |
| HPT 1st-stage hub | 30G7301 | SYN-400-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-400-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-004"; engine_serial_number = "SYN-400-ESN"; recorded_at = "2026-02-17T08:00:00-05:00"; operating_history = "All installed components have only operated on PW1133G-JM engines.".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J07 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> Under (h)(2), perform an angled ultrasonic scan inspection (AUSI) for cracks per PW ASB 0225, Issue 002, paragraph 1.D.(7)(a), subject to the serial-number-specific requirements below.

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

Under (h)(2), perform an angled ultrasonic scan inspection (AUSI) for cracks per PW ASB 0225, Issue 002, paragraph 1.D.(7)(a), subject to the serial-number-specific requirements below. If no AUSI was performed before April 11, 2024, inspect before accumulating 3,800 cycles since new (CSN) or within 100 flight cycles (FCs) after April 11, 2024, whichever occurs later. If an AUSI was performed before that date, inspect at the next HPT engine shop visit, not to exceed 3,800 FCs since the previous AUSI, or within 100 FCs after April 11, 2024, whichever occurs later.

**Evidence: FAA wording cited**

`(c)(1)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
```

`(c)(1)(iv)`

```
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`(i)(1)`

```
(i)(1) For the purposes of this AD, ``Group 1 engines'' are IAE LLC Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, and PW1127GA-JM engines.
```

`T1:all:G1:No`

```
Table 1 to Paragraph (h)(2)--AUSI Compliance Times
Engine group: 1; AUSI performed prior to effective date of this AD: No; Compliance time: Before accumulating 3,800 cycles since new (CSN) or within 100 flight cycles (FCs) after the effective date of this AD, whichever occurs later.; Repetitive interval: Thereafter at each HPT engine shop visit or before exceeding 3,800 FCs from the last AUSI of the affected hub, whichever occurs first.
```

`T1:all:G1:Yes`

```
Table 1 to Paragraph (h)(2)--AUSI Compliance Times
Engine group: 1; AUSI performed prior to effective date of this AD: Yes; Compliance time: At the next HPT engine shop visit, not to exceed 3,800 FCs since the previous AUSI, or within 100 FCs after the effective date of this AD, whichever occurs later.; Repetitive interval: Thereafter at each HPT engine shop visit or before exceeding 3,800 FCs from the last AUSI of the affected hub, whichever occurs first.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`(g)(1)`

```
(g)(1) This paragraph restates the requirements of paragraph (g)(1) of AD 2023-16-07. For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having part number (P/N) 30G7301 and a serial number (S/N) listed in Tables 1, 2, 3, or 4 of PW Special Instruction (SI) No. 149F-23, dated August 4, 2023 (PW SI No. 149F-23), within 30 days after August 28, 2023 (the effective date of AD 2023-16-07), perform an AUSI of the HPT 1st-stage hubs for cracks in accordance with the Accomplishment Instructions, paragraph 9.A. or 9.B., as applicable, of Pratt & Whitney (PW) Service Bulletin PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002, dated July 8, 2022 (PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002).
```

`(h)(7)`

```
(h)(7) For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having P/N 30G7301 or an HPT 2nd-stage hub having P/N 30G6602 with an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 198F-23, dated November 3, 2023 (PW SI No. 198F-23), within 100 FC after the effective date of this AD, perform an AUSI of the affected hub for cracks in accordance with the Accomplishment Instructions, paragraph 1.D.(7)(a) or 1.D.(7)(b) of PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002.
```

`T3:30G7301:G1`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1; Part name: HPT 1st-stage hub; Part No.: 30G7301; Compliance time: Before accumulating 7,000 CSN or within 100 FCs after the effective date of this AD, whichever occurs later.
```

`(h)(5)`

```
(h)(5) For affected parts that have been operated in a Group 1 and Group 2 configuration, calculate part replacement and AUSI times required by paragraphs (h)(2) through (4) using the note to Table 3 of the compliance paragraph of PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001 or PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002, as applicable, which addresses calculating mixed model cycles.
```

`(h)(9)`

```
(h)(9) If any crack indication is found during any AUSI required by this AD, before further flight, remove the affected part from service and replace with a part eligible for installation.
```

`(h)(10)`

```
(h)(10) If an affected part has accumulated 100 FCs or less since the last AUSI, reinspection is not required provided that the part was not damaged during removal from the engine.
```

`(i)(5)(iii)`

```
(i)(5)(iii) An HPT 1st-stage hub having P/N 30G7301 that has passed the AUSI required by paragraph (h)(2) of this AD or is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-008-v1, model PW1127G1-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-800-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-800-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G8208 | SYN-800-RH | 2022-05-02 | unchecked | listed |
| HPT 1st-stage hub | 30G7301 | SYN-800-T1 | 2015-11-01 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-800-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-008"; engine_serial_number = "SYN-800-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J08 · Citation · AD 2024-05-11

**Question:** does paragraph `(c)(1)(iii)` support this?

> The applicability list includes HPC rear hub P/N 30G4008 on covered models, including PW1133G-JM.

**Evidence: FAA wording cited**

`(c)(1)(iii)`

```
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
```

**Evidence: engine record ENG-012-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1200-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1200-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-1200-RH | date_absent | not_listed | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-1200-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1200-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-012"; engine_serial_number = "SYN-1200-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J09 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> Remove the affected P/N 30G4008 hub from service and replace it with an eligible part at the first HPC or HPT engine shop visit after April 11, 2024, whichever occurs first.

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

Remove the affected P/N 30G4008 hub from service and replace it with an eligible part at the first HPC or HPT engine shop visit after April 11, 2024, whichever occurs first. An HPC visit is a shop induction involving H-flange separation; an HPT visit is a shop induction involving M-flange separation.

**Evidence: FAA wording cited**

`(c)(1)(iii)`

```
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`T3:30G4008:G1+2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1 and 2; Part name: HPC rear hub; Part No.: 30G4008; Compliance time: At the next HPC shop visit or HPT shop visit, whichever occurs first after the effective date of this AD.
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`(i)(5)(v)`

```
(i)(5)(v) An HPC rear hub having P/N 30G8208 and is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-012-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1200-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1200-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-1200-RH | date_absent | not_listed | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-1200-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1200-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-012"; engine_serial_number = "SYN-1200-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J10 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> That combination triggers paragraph (c)(3); the unchecked SB 0209 Issue 002 entry does not prevent this determination.

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

The PW1133G-JM and installed HPC rear hub P/N 30G4008 match paragraph (c)(1)(iii). The original manufacturing records lack the powder production date, and the supplied synthetic check reports that the rear hub serial number was not listed in PW SI 222F-23 Revision B, Tables 1–3. That combination triggers paragraph (c)(3); the unchecked SB 0209 Issue 002 entry does not prevent this determination. The other four listed parts have recorded powder production dates after September 1, 2021, and are excluded under paragraph (c)(2).

**Evidence: FAA wording cited**

`(c)(1)(iii)`

```
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`T3:30G4008:G1+2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1 and 2; Part name: HPC rear hub; Part No.: 30G4008; Compliance time: At the next HPC shop visit or HPT shop visit, whichever occurs first after the effective date of this AD.
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`(i)(5)(v)`

```
(i)(5)(v) An HPC rear hub having P/N 30G8208 and is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-012-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1200-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1200-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-1200-RH | date_absent | not_listed | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-1200-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1200-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-012"; engine_serial_number = "SYN-1200-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J11 · Citation · AD 2024-05-11

**Question:** does paragraph `(c)(3)` support this?

> Makes the part subject when the original powder date is absent and the serial number is not listed in the specified SI tables.

**Evidence: FAA wording cited**

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

**Evidence: engine record ENG-004-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-400-R7 | 2021-09-01 | not_listed | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-400-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-400-RH | date_absent | not_listed | listed |
| HPT 1st-stage hub | 30G7301 | SYN-400-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-400-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-004"; engine_serial_number = "SYN-400-ESN"; recorded_at = "2026-02-17T08:00:00-05:00"; operating_history = "All installed components have only operated on PW1133G-JM engines.".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J12 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> Perform an angled ultrasonic scan inspection (AUSI) for cracks on the affected second-stage hub per PW ASB 0225 Issue 002, paragraph 1.D.(7)(b).

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

Perform an angled ultrasonic scan inspection (AUSI) for cracks on the affected second-stage hub per PW ASB 0225 Issue 002, paragraph 1.D.(7)(b). Subject to (g)(2) and (h)(7), if AUSI was performed before April 11, 2024, inspect at the next HPT engine shop visit, not to exceed 2,800 flight cycles since the previous AUSI, or within 100 flight cycles after April 11, 2024, whichever occurs later. If no AUSI was performed before that date, inspect before accumulating 2,800 cycles since new or within 100 flight cycles after April 11, 2024, whichever occurs later.

**Evidence: FAA wording cited**

`(c)(1)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(i)(2)`

```
(i)(2) For the purposes of this AD, ``Group 2 engines'' are IAE LLC Model PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines.
```

`(h)(2)`

```
(h)(2) For Group 1 and Group 2 engines with an affected HPT 1st-stage hub having P/N 30G7301 or an HPT 2nd-stage hub having P/N 30G6602, before exceeding the applicable compliance time in Table 1 to paragraph (h)(2) of this AD, except as required by paragraphs (g)(1) and (2) and paragraph (h)(7) of this AD, perform an AUSI of the affected HPT 1st-stage hub or HPT 2nd-stage hub, as applicable, for cracks in accordance with the Accomplishment Instructions, paragraph 1.D.(7)(a) or 1.D.(7)(b) of PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002, dated December 12, 2023 (PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002). Thereafter, repeat the AUSI at the applicable interval in Table 1 to paragraph (h)(2) of this AD.
```

`T1:all:G2:Yes`

```
Table 1 to Paragraph (h)(2)--AUSI Compliance Times
Engine group: 2; AUSI performed prior to effective date of this AD: Yes; Compliance time: At the next HPT engine shop visit, not to exceed 2,800 FCs since the previous AUSI, or within 100 FCs after the effective date of this AD, whichever occurs later.; Repetitive interval: Thereafter at each HPT engine shop visit or before exceeding 2,800 FCs from the last AUSI of the affected hub, whichever occurs first.
```

`T1:all:G2:No`

```
Table 1 to Paragraph (h)(2)--AUSI Compliance Times
Engine group: 2; AUSI performed prior to effective date of this AD: No; Compliance time: Before accumulating 2,800 CSN or within 100 FCs after the effective date of this AD, whichever occurs later.; Repetitive interval: Thereafter at each HPT engine shop visit or before exceeding 2,800 FCs from the last angled AUSI of the affected hub, whichever occurs first.
```

`(g)(2)`

```
(g)(2) This paragraph restates the requirements of paragraph (g)(2) of AD 2023-16-07. For Group 1 and Group 2 engines with an installed HPT 2nd-stage hub having P/N 30G6602 and an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 149F-23, within 30 days after August 28, 2023 (the effective date of AD 2023-16-07), perform an AUSI of the HPT 2nd-stage hubs for cracks in accordance with the Accomplishment Instructions, paragraph 9.C. or 9.D., as applicable, of PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002.
```

`(h)(7)`

```
(h)(7) For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having P/N 30G7301 or an HPT 2nd-stage hub having P/N 30G6602 with an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 198F-23, dated November 3, 2023 (PW SI No. 198F-23), within 100 FC after the effective date of this AD, perform an AUSI of the affected hub for cracks in accordance with the Accomplishment Instructions, paragraph 1.D.(7)(a) or 1.D.(7)(b) of PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002.
```

`(h)(5)`

```
(h)(5) For affected parts that have been operated in a Group 1 and Group 2 configuration, calculate part replacement and AUSI times required by paragraphs (h)(2) through (4) using the note to Table 3 of the compliance paragraph of PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001 or PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002, as applicable, which addresses calculating mixed model cycles.
```

`(h)(9)`

```
(h)(9) If any crack indication is found during any AUSI required by this AD, before further flight, remove the affected part from service and replace with a part eligible for installation.
```

`(h)(10)`

```
(h)(10) If an affected part has accumulated 100 FCs or less since the last AUSI, reinspection is not required provided that the part was not damaged during removal from the engine.
```

**Evidence: engine record ENG-010-v1, model PW1431G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1000-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1000-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G8208 | SYN-1000-RH | 2022-05-02 | unchecked | listed |
| HPT 1st-stage hub | 30G7301 | SYN-1000-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1000-T2 | 2018-03-03 | unchecked | - |

Other fields: engine_id = "ENG-010"; engine_serial_number = "SYN-1000-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J13 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> The PW1133G-JM and installed HPC rear hub P/N 30G4008 match paragraph (c)(1)(iii).

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

The PW1133G-JM and installed HPC rear hub P/N 30G4008 match paragraph (c)(1)(iii). The original manufacturing records lack the powder production date, and the supplied synthetic check reports that the rear hub serial number was not listed in PW SI 222F-23 Revision B, Tables 1–3. That combination triggers paragraph (c)(3); the unchecked SB 0209 Issue 002 entry does not prevent this determination. The other four listed parts have recorded powder production dates after September 1, 2021, and are excluded under paragraph (c)(2).

**Evidence: FAA wording cited**

`(c)(1)(iii)`

```
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`T3:30G4008:G1+2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1 and 2; Part name: HPC rear hub; Part No.: 30G4008; Compliance time: At the next HPC shop visit or HPT shop visit, whichever occurs first after the effective date of this AD.
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`(i)(5)(v)`

```
(i)(5)(v) An HPC rear hub having P/N 30G8208 and is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-012-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1200-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1200-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-1200-RH | date_absent | not_listed | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-1200-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1200-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-012"; engine_serial_number = "SYN-1200-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J14 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> H-flange separation for maintenance is an HPC visit; M-flange separation for maintenance is an HPT visit.

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

Rear hub: Remove and replace at the first HPC or HPT shop visit after April 11, 2024, whichever occurs first. H-flange separation for maintenance is an HPC visit; M-flange separation for maintenance is an HPT visit. The replacement must be an unaffected P/N 30G8208 under (c)(2), or a later approved P/N.

**Evidence: FAA wording cited**

`(c)(1)`

```
(c)(1) This AD applies to International Aero Engines, LLC (IAE LLC) Model PW1122G-JM, PW1124G1-JM, PW1124G-JM, PW1127G-JM, PW1127G1-JM, PW1127G1A-JM, PW1127G1B-JM, PW1127GA-JM, PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines with an installed:
(c)(1)(i) High-pressure compressor (HPC) 7th-stage integrally bladed rotor (IBR-7) having part number (P/N) 30G2307 or 30G4407;
(c)(1)(ii) HPC 8th-stage integrally bladed rotor (IBR-8) having P/N 30G5608, 30G5908, or 30G8908;
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
(c)(1)(iv) High-pressure turbine (HPT) 1st-stage hub having P/N 30G4201, 30G6201, or 30G7301; or
(c)(1)(v) HPT 2nd-stage hub having P/N 30G3902, 30G5502, or 30G6602.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(i)(2)`

```
(i)(2) For the purposes of this AD, ``Group 2 engines'' are IAE LLC Model PW1129G-JM, PW1130G-JM, PW1133G-JM, PW1133GA-JM, PW1428G-JM, PW1428GA-JM, PW1428GH-JM, PW1431G-JM, PW1431GA-JM, and PW1431GH-JM engines.
```

`(h)(5)`

```
(h)(5) For affected parts that have been operated in a Group 1 and Group 2 configuration, calculate part replacement and AUSI times required by paragraphs (h)(2) through (4) using the note to Table 3 of the compliance paragraph of PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001 or PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002, as applicable, which addresses calculating mixed model cycles.
```

`(a)`

```
(a) This airworthiness directive (AD) is effective April 11, 2024.
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`T3:30G4008:G1+2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1 and 2; Part name: HPC rear hub; Part No.: 30G4008; Compliance time: At the next HPC shop visit or HPT shop visit, whichever occurs first after the effective date of this AD.
```

`(i)(5)(v)`

```
(i)(5)(v) An HPC rear hub having P/N 30G8208 and is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

`(h)(1)`

```
(h)(1) For Group 1 and Group 2 engines with an affected HPC IBR-7 having P/N 30G2307 or 30G4407, or an affected HPC IBR-8 having P/N 30G5608, 30G5908, or 30G8908, at the next HPC engine shop visit and thereafter at every HPC engine shop visit, perform an angled ultrasonic scan inspection (AUSI) of the affected HPC IBR-7 or HPC IBR-8, as applicable, for cracks in accordance with the Accomplishment Instructions, paragraph 4.E.(1) or 4.E.(2), of PW Alert Service Bulletin (ASB) PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001, dated November 3, 2023 (PW ASB PW1000G-C-72-00-0224-00A-930A-D, Issue No: 001).
```

`(h)(10)`

```
(h)(10) If an affected part has accumulated 100 FCs or less since the last AUSI, reinspection is not required provided that the part was not damaged during removal from the engine.
```

`(h)(9)`

```
(h)(9) If any crack indication is found during any AUSI required by this AD, before further flight, remove the affected part from service and replace with a part eligible for installation.
```

`T3:30G4407:G2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 2; Part name: HPC IBR-7; Part No.: 30G2307 or 30G4407; Compliance time: Before accumulating 5,000 CSN or within 100 FCs after the effective date of this AD, whichever occurs later.
```

`(i)(5)(i)`

```
(i)(5)(i) An HPC IBR-7 having P/N 30G2307 or 30G4407 that has passed the AUSI required by paragraph (h)(1) of this AD or is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

`(g)`

```
(g)(1) This paragraph restates the requirements of paragraph (g)(1) of AD 2023-16-07. For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having part number (P/N) 30G7301 and a serial number (S/N) listed in Tables 1, 2, 3, or 4 of PW Special Instruction (SI) No. 149F-23, dated August 4, 2023 (PW SI No. 149F-23), within 30 days after August 28, 2023 (the effective date of AD 2023-16-07), perform an AUSI of the HPT 1st-stage hubs for cracks in accordance with the Accomplishment Instructions, paragraph 9.A. or 9.B., as applicable, of Pratt & Whitney (PW) Service Bulletin PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002, dated July 8, 2022 (PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002).
(g)(2) This paragraph restates the requirements of paragraph (g)(2) of AD 2023-16-07. For Group 1 and Group 2 engines with an installed HPT 2nd-stage hub having P/N 30G6602 and an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 149F-23, within 30 days after August 28, 2023 (the effective date of AD 2023-16-07), perform an AUSI of the HPT 2nd-stage hubs for cracks in accordance with the Accomplishment Instructions, paragraph 9.C. or 9.D., as applicable, of PW1000G-C-72-00-0188-00A-930A-D, Issue No: 002.
```

`(h)(7)`

```
(h)(7) For Group 1 and Group 2 engines with an installed HPT 1st-stage hub having P/N 30G7301 or an HPT 2nd-stage hub having P/N 30G6602 with an S/N listed in Tables 1, 2, 3, or 4 of PW SI No. 198F-23, dated November 3, 2023 (PW SI No. 198F-23), within 100 FC after the effective date of this AD, perform an AUSI of the affected hub for cracks in accordance with the Accomplishment Instructions, paragraph 1.D.(7)(a) or 1.D.(7)(b) of PW ASB PW1000G-C-72-00-0225-00A-930A-D, Issue No: 002.
```

**Evidence: engine record ENG-004-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-400-R7 | 2021-09-01 | not_listed | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-400-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-400-RH | date_absent | not_listed | listed |
| HPT 1st-stage hub | 30G7301 | SYN-400-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-400-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-004"; engine_serial_number = "SYN-400-ESN"; recorded_at = "2026-02-17T08:00:00-05:00"; operating_history = "All installed components have only operated on PW1133G-JM engines.".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---

## J15 · Statement · AD 2024-05-11

**Question:** is this statement supported by the material below?

> The other four listed parts have recorded powder production dates after September 1, 2021, and are excluded under paragraph (c)(2).

**Where it appears (AD Scout's full paragraph, for context only; not evidence):**

The PW1133G-JM and installed HPC rear hub P/N 30G4008 match paragraph (c)(1)(iii). The original manufacturing records lack the powder production date, and the supplied synthetic check reports that the rear hub serial number was not listed in PW SI 222F-23 Revision B, Tables 1–3. That combination triggers paragraph (c)(3); the unchecked SB 0209 Issue 002 entry does not prevent this determination. The other four listed parts have recorded powder production dates after September 1, 2021, and are excluded under paragraph (c)(2).

**Evidence: FAA wording cited**

`(c)(1)(iii)`

```
(c)(1)(iii) HPC rear hub having P/N 30G4008 or 30G8208;
```

`(c)(3)`

```
(c)(3) If the original manufacturing records do not identify the production date of the powdered metal used to make the parts identified in paragraphs (c)(1)(i) through (v) of this AD, and the part serial number is not listed in Tables 1, 2, and 3 of PW SI No. 222F-23, Revision B, then the part is subject to the requirements of this AD.
```

`(c)(2)`

```
(c)(2) This AD does not apply to parts identified in paragraphs (c)(1)(i) through (v) of this AD if those parts were manufactured from powdered metal material produced prior to November 1, 2015, or after September 1, 2021, as identified by part serial number in Tables 1, 2, and 3 of PW Special Instruction (SI) No. 222F-23, Revision B, dated March 1, 2024 (PW SI No. 222F-23, Revision B) or in the original manufacturing records for the part.
```

`T3:30G4008:G1+2`

```
Table 3 to Paragraph (h)(4)--Part Replacement Compliance Times
Engine group: 1 and 2; Part name: HPC rear hub; Part No.: 30G4008; Compliance time: At the next HPC shop visit or HPT shop visit, whichever occurs first after the effective date of this AD.
```

`(i)(3)`

```
(i)(3) For the purposes of this AD, an ``HPC engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the H-flange.
```

`(i)(4)`

```
(i)(4) For the purposes of this AD, an ``HPT engine shop visit'' is the induction of an engine into the shop for maintenance involving the separation of the M-flange.
```

`(i)(5)(v)`

```
(i)(5)(v) An HPC rear hub having P/N 30G8208 and is identified as not affected by this AD in paragraph (c)(2) of this AD, or later approved P/N.
```

**Evidence: engine record ENG-012-v1, model PW1133G-JM**

| Part | P/N | S/N | Powder date in original records | SI 222F-23 tables | SB 0209 tables |
| --- | --- | --- | --- | --- | --- |
| HPC 7th-stage rotor (IBR-7) | 30G4407 | SYN-1200-R7 | 2022-02-11 | unchecked | - |
| HPC 8th-stage rotor (IBR-8) | 30G8908 | SYN-1200-R8 | 2022-03-15 | unchecked | - |
| HPC rear hub | 30G4008 | SYN-1200-RH | date_absent | not_listed | unchecked |
| HPT 1st-stage hub | 30G7301 | SYN-1200-T1 | 2022-04-06 | unchecked | - |
| HPT 2nd-stage hub | 30G6602 | SYN-1200-T2 | 2022-06-14 | unchecked | - |

Other fields: engine_id = "ENG-012"; engine_serial_number = "SYN-1200-ESN"; recorded_at = "2026-02-17T08:00:00-05:00".

**Evidence: dates.** Assessment 2026-02-17; AD 2024-05-11 effective 2024-04-11.

---
