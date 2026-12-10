"""Clinical documents: visit notes, discharge summaries, procedure reports,
imaging reports, lab results, prescriptions and lab requests.

Narrative documents take their wording from MTSamples (anonymised US medical
transcriptions), cleaned and localised: section headings restored, placeholders
filled with the fictional patient and clinicians, dates moved into the care
window, race labels removed, and long notes cut at a section boundary to fit a
page. Lab results and prescriptions are generated from the price list's tests
and drugs, since MTSamples has few of either.

Every builder returns (html, truth) like bills.build.
"""

import re
from datetime import timedelta

from components import esc, letterhead, page, round_stamp, signature
import layout as LY
import world as W

VARIANTS = ["a", "b", "c"]
HELD_OUT = "c"
MAX_CHARS = 2600

_HEADING = re.compile(r"(?:^|,\s*|\.\s*,)\s*([A-Z][A-Z0-9 /&\-\(\)']{2,60}):\s*,?\s*")
_RACE = re.compile(r"\b(white|black|african[- ]american|caucasian|hispanic|asian|latino|latina)\s+"
                   r"(?:(cuban|mexican|american|italian|irish|german|puerto rican|korean|chinese|indian)\s+)?"
                   r"(?=(male|female|man|woman|gentleman|lady|boy|girl))", re.I)
_DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")
_AGE = re.compile(r"\b\d{1,3}[- ]year[- ]old\b")
_US = [(re.compile(r"\bVA (Hospital|Medical Center)\b"), "this hospital"), (re.compile(r"\bveteran\b", re.I), "patient"),
       (re.compile(r"\bMedicare\b|\bMedicaid\b"), "HMO"), (re.compile(r"\bemergency department\b", re.I), "A&E"),
       (re.compile(r"\bEmergency Room\b"), "A&E")]


def note_sex(text):
    """'F', 'M' or None, from how the note refers to the patient."""
    t = text.lower()
    f = len(re.findall(r"\b(she|her|female|woman|lady|mrs|ms)\b", t))
    m = len(re.findall(r"\b(he|his|him|male|man|gentleman|mr)\b", t))
    if f > 2 * m and f >= 2:
        return "F"
    if m > 2 * f and m >= 2:
        return "M"
    return None


def clean_note(text, rng, patient, doctor, service_date, fmt_date):
    """Split an MTSamples transcription into (heading, paragraph) sections."""
    t = text.replace("\r", " ")
    t = _RACE.sub("", t)
    t = _AGE.sub(f"{patient['age']}-year-old", t)
    for pat, rep in _US:
        t = pat.sub(rep, t)
    t = _DATE.sub(lambda m: fmt_date(service_date - timedelta(days=rng.randint(0, 3))), t)
    t = re.sub(r"\bMM/DD/YYYY\b", fmt_date(service_date), t)
    t = re.sub(r"\bDr\.\s+[A-Z]{1,3}\b", doctor["name"], t)
    t = re.sub(r"\bABCD\s+(Hospital|Medical Center|Clinic)\b", "this hospital", t)
    t = re.sub(r"\b(XYZ|ABC|ABCD|XXX)\b", patient["name"], t)
    parts = _HEADING.split(t)
    sections = []
    if parts[0].strip(" ,."):
        sections.append(("", parts[0].strip(" ,")))
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1].strip(" ,")
        body = re.sub(r"\.,\s*", ". ", body).replace(" ,", ",")
        sections.append((parts[i].strip(), body))
    # Cut at a section boundary to fit about a page.
    out, n = [], 0
    for h, b in sections:
        if n and n + len(b) > MAX_CHARS:
            break
        if len(b) > MAX_CHARS:
            b = b[:MAX_CHARS].rsplit(". ", 1)[0] + "."
        out.append((h, b))
        n += len(b) + len(h)
    return out


def _fmt_date(style):
    return lambda d: {"dmy": d.strftime("%d/%m/%Y"), "long": d.strftime("%d %B %Y"),
                      "short": d.strftime("%d-%b-%Y"), "dmy2": d.strftime("%d-%m-%Y")}[style]


def _header(f, rng, lay, title, rows):
    lh, _ = letterhead(f, rng, lay["letterhead"])
    return f"{lh}{LY.title(title, lay)}{LY.info_block(rows, lay)}"


def _sections_html(sections, lay):
    hc = LY.heading_class(lay)
    if lay["info"] in ("inline", "boxes") and lay["heading"] != "bar":
        # run-in headings: "HEADING: text" in one paragraph
        return "".join(f"<div class='sec'><b>{esc(h)}{':' if h else ''}</b> {esc(b)}</div>" for h, b in sections)
    return "".join((f"<div class='{hc}'>{esc(h.title() if lay['heading'] == 'titlerule' else h)}</div>" if h else "")
                   + f"<div class='secb'>{esc(b)}</div>" for h, b in sections)


def _signoff(f, rng, doctor, date_text, signed, stamped, role="Consultant"):
    sig = signature(doctor["name"], rng, caption=f"{doctor['title']} &middot; {role}".replace("&middot;", "-")) if signed else \
        f"<div class='unsigned'>{esc(doctor['name'])}<br><span class='sigcap'>{esc(role)}</span></div>"
    mdcn = f"<div class='sigcap'>{esc(doctor['mdcn'])}</div>" if signed and rng.random() < 0.5 else ""
    st = f"<span class='inlinestamp'>{round_stamp(f, date_text, rng, label=rng.choice(['RECORDS', 'CLINIC', 'CONSULTANT', 'MEDICAL']))}</span>" if stamped else ""
    return f"<div class='signoff'><div>{sig}{mdcn}</div>{st}</div>"


def _truth(doc_type, variant, f, patient, service_date, signed, stamped, **extra):
    t = dict(doc_type=doc_type, family=extra.pop("family", doc_type), variant=variant, facility=f.name,
             facility_kind=f.kind, patient=patient["name"], date_of_service=service_date.isoformat(),
             total=None, signed=signed, stamped=stamped,
             elements=dict(patient=True, facility=True, date_of_service=True, what_was_done=True,
                           amount=False, sign_off=signed or stamped))
    t.update(extra)
    return t


def _force(signed, stamped, signoff):
    """Episode generation can force a sign-off (True) or its absence (False).
    The random draws above still happen, so default documents are unchanged."""
    if signoff is False:
        return False, False
    if signoff is True:
        return True, stamped
    return signed, stamped


# ---------------------------------------------------------------- narrative notes

NARRATIVE_TITLES = {
    "visit_note": ["CLINIC NOTE", "CONSULTATION NOTE", "CASE NOTE", "OUTPATIENT CLINIC RECORD",
                   "PROGRESS NOTE", "MEDICAL REPORT", "EMERGENCY ROOM REPORT"],
    "discharge_summary": ["DISCHARGE SUMMARY", "SUMMARY OF ADMISSION AND DISCHARGE", "DISCHARGE REPORT"],
    "procedure_report": ["OPERATION NOTE", "OPERATIVE REPORT", "PROCEDURE NOTE", "SURGICAL REPORT"],
    "lab_or_imaging_result": ["RADIOLOGY REPORT", "IMAGING REPORT", "DIAGNOSTIC REPORT", "INVESTIGATION REPORT"],
}


def narrative(rng, doc_type, note_text, f, patient, doctor, service_date, variant, signoff=None):
    lay = LY.draw(rng, variant)
    d = _fmt_date(rng.choice(["dmy", "long", "short", "dmy2"]))
    sections = clean_note(note_text, rng, patient, doctor, service_date, d)
    title = rng.choice(NARRATIVE_TITLES[doc_type])
    hosp_no = f"{rng.choice(['HN', 'PT', 'MRN', 'OPD/', 'IPD/'])}{rng.randint(10000, 999999)}"
    rows = [("Patient", patient["name"]), ("Hospital No.", hosp_no),
            ("Sex / Age", f"{patient['sex']} / {patient['age']}")]
    if doc_type == "discharge_summary":
        stay = rng.randint(2, 9)
        rows += [("Date Admitted", d(service_date)), ("Date Discharged", d(service_date + timedelta(days=stay))),
                 ("Ward", rng.choice(["Male Medical", "Female Medical", "Surgical", "Maternity", "Private Wing", "Paediatrics"]))]
    elif doc_type == "procedure_report":
        rows += [("Date of Operation", d(service_date)), ("Surgeon", doctor["name"]),
                 ("Anaesthetist", f"Dr. {W.person(rng)[0]}")]
    else:
        rows += [("Date", d(service_date)), (rng.choice(["Consultant", "Doctor", "Reporting Doctor"]), doctor["name"])]
    if rng.random() < 0.4:
        rows.append(("Clinic", rng.choice(["Cardiology", "General Outpatient", "Surgery", "O&G", "Medical", "Radiology"])))
    signed = rng.random() < 0.8
    stamped = rng.random() < 0.45
    signed, stamped = _force(signed, stamped, signoff)
    body = (_header(f, rng, lay, title, rows) + _sections_html(sections, lay)
            + _signoff(f, rng, doctor, d(service_date).upper(), signed, stamped,
                       role="Radiologist" if doc_type == "lab_or_imaging_result" else
                       ("Surgeon" if doc_type == "procedure_report" else "Consultant")))
    return page(f, body, CSS, st=lay), _truth(doc_type, variant, f, patient, service_date, signed, stamped, layout=lay,
                                      family=f"narrative_{doc_type}", title=title)


# ---------------------------------------------------------------- lab results

LAB_PANELS = {
    "Full Blood Count": [("Haemoglobin", "g/dL", 11.5, 16.5), ("PCV", "%", 36, 50), ("WBC", "x10^9/L", 4.0, 11.0),
                         ("Neutrophils", "%", 40, 75), ("Lymphocytes", "%", 20, 45), ("Platelets", "x10^9/L", 150, 400)],
    "Electrolytes, Urea & Creatinine": [("Sodium", "mmol/L", 135, 145), ("Potassium", "mmol/L", 3.5, 5.1),
                                        ("Chloride", "mmol/L", 98, 107), ("Bicarbonate", "mmol/L", 22, 29),
                                        ("Urea", "mmol/L", 2.5, 7.1), ("Creatinine", "umol/L", 53, 115)],
    "Lipid Profile": [("Total Cholesterol", "mmol/L", 3.0, 5.2), ("Triglycerides", "mmol/L", 0.5, 1.7),
                      ("HDL", "mmol/L", 1.0, 2.2), ("LDL", "mmol/L", 1.5, 3.4)],
    "Liver Function Test": [("Total Bilirubin", "umol/L", 3, 21), ("ALT", "U/L", 7, 56), ("AST", "U/L", 10, 40),
                            ("ALP", "U/L", 44, 147), ("Albumin", "g/L", 35, 50)],
    "HbA1c": [("HbA1c", "%", 4.0, 5.6)],
    "Malaria Parasite": [("Malaria Parasite", "", None, None)],
    "Urinalysis": [("Protein", "", None, None), ("Glucose", "", None, None), ("Leucocytes", "", None, None)],
}


def lab_result(rng, f, patient, doctor, service_date, variant, signoff=None):
    lay = LY.draw(rng, variant)
    d = _fmt_date(rng.choice(["dmy", "long", "short", "dmy2"]))
    panels = rng.sample(list(LAB_PANELS), rng.randint(1, 3))
    rows = ""
    for pnl in panels:
        rows += f"<tr class='grp'><td colspan='4'>{esc(pnl)}</td></tr>"
        for name, unit, lo, hi in LAB_PANELS[pnl]:
            if lo is None:
                val, ref, flag = rng.choice(["NIL", "TRACE", "+", "++", "NEGATIVE", "POSITIVE (+)"]), "NIL / NEGATIVE", ""
            else:
                span = hi - lo
                v = rng.uniform(lo - 0.25 * span, hi + 0.35 * span)
                val = f"{v:.1f}" if span < 20 else f"{v:.0f}"
                ref = f"{lo} - {hi}"
                flag = "H" if v > hi else ("L" if v < lo else "")
            rows += (f"<tr><td>{esc(name)}</td><td class='num'><b>{esc(val)}</b> {esc(flag)}</td>"
                     f"<td>{esc(unit)}</td><td>{esc(ref)}</td></tr>")
    title = rng.choice(["LABORATORY RESULT", "LABORATORY REPORT", "INVESTIGATION RESULT", "CHEMICAL PATHOLOGY REPORT",
                        "HAEMATOLOGY REPORT"])
    lab_no = f"LAB/{service_date.year}/{rng.randint(1000, 99999)}"
    info = [("Patient", patient["name"]), ("Sex / Age", f"{patient['sex']} / {patient['age']}"),
            ("Lab No.", lab_no), ("Sample Collected", d(service_date)), ("Reported", d(service_date + timedelta(days=rng.randint(0, 2)))),
            ("Requesting Doctor", doctor["name"])]
    sci = {"name": f"{W.person(rng)[0]}", "title": rng.choice(["AMLSCN", "B.MLS, AMLSCN", "FMLSCN"]),
           "mdcn": f"MLSCN/{rng.randint(1000, 99999)}"}
    signed = rng.random() < 0.8
    stamped = rng.random() < 0.5
    signed, stamped = _force(signed, stamped, signoff)
    body = (_header(f, rng, lay, title, info)
            + f"<table class='items it-{lay['table']}'><tr><th>Test</th><th>Result</th><th>Unit</th><th>Reference Range</th></tr>{rows}</table>"
            + (f"<p class='comment'>Comment: {esc(rng.choice(['Results reviewed.', 'Kindly correlate clinically.', 'Repeat test advised in 2 weeks.', 'Mild abnormality noted; clinical correlation advised.']))}</p>")
            + _signoff(f, rng, {"name": sci["name"], "title": sci["title"], "mdcn": sci["mdcn"]}, d(service_date).upper(),
                       signed, stamped, role="Medical Laboratory Scientist"))
    return page(f, body, CSS, st=lay), _truth("lab_or_imaging_result", variant, f, patient, service_date, signed, stamped, layout=lay,
                                      family="lab_table", title=title)


# ---------------------------------------------------------------- prescriptions and requests

FREQ = ["once daily", "twice daily", "three times daily", "at night", "every 8 hours", "every 12 hours", "as needed"]


def prescription(rng, f, patient, doctor, service_date, variant, signoff=None):
    lay = LY.draw(rng, variant)
    d = _fmt_date(rng.choice(["dmy", "long", "short", "dmy2"]))
    drugs = rng.sample(W.DRUGS, rng.randint(1, 5))
    lines = "".join(
        f"<li><b>{esc(n)}</b> &nbsp; {esc(rng.choice(['1 tab', '2 tabs', '1 cap', '10 ml', '1 vial']))} "
        f"{esc(rng.choice(FREQ))} for {rng.choice([3, 5, 7, 14, 30])} days</li>" for n, *_ in drugs)
    info = [("Patient", patient["name"]), ("Sex / Age", f"{patient['sex']} / {patient['age']}"), ("Date", d(service_date)),
            ("Diagnosis", rng.choice(["Hypertension", "Malaria", "Type 2 diabetes mellitus", "Upper respiratory tract infection",
                                      "Post-operative care", "Anaemia in pregnancy", "Peptic ulcer disease", "Urinary tract infection"]))]
    title = rng.choice(["PRESCRIPTION", "PRESCRIPTION SHEET", "Rx", "DRUG PRESCRIPTION"])
    signed = rng.random() < 0.85
    stamped = rng.random() < 0.4
    signed, stamped = _force(signed, stamped, signoff)
    body = (_header(f, rng, lay, title, info) + f"<div class='rx'>&#8478;</div><ol class='rxlist'>{lines}</ol>"
            + _signoff(f, rng, doctor, d(service_date).upper(), signed, stamped, role="Prescriber"))
    return page(f, body, CSS, st=lay), _truth("order_or_prescription", variant, f, patient, service_date, signed, stamped, layout=lay,
                                      family="prescription", title=title)


def lab_request(rng, f, patient, doctor, service_date, variant, signoff=None):
    lay = LY.draw(rng, variant)
    d = _fmt_date(rng.choice(["dmy", "long", "short", "dmy2"]))
    tests = [s[1] for s in W.SERVICES if s[2] in ("Laboratory", "Imaging")]
    picked = set(rng.sample(tests, rng.randint(2, 6)))
    boxes = "".join(f"<div class='chk'>{'&#9745;' if t in picked else '&#9744;'} {esc(t)}</div>" for t in tests)
    info = [("Patient", patient["name"]), ("Sex / Age", f"{patient['sex']} / {patient['age']}"), ("Date", d(service_date)),
            ("Ward / Clinic", rng.choice(["GOPD", "Cardiology", "Antenatal", "Surgical OPD", "A&E", "Male Medical"])),
            ("Clinical Information", rng.choice(["?Malaria, fever x 3/7", "Hypertensive, on treatment", "Pre-operative workup",
                                                 "Antenatal booking", "Chest pain, r/o cardiac cause", "Routine diabetes review"]))]
    title = rng.choice(["LABORATORY REQUEST FORM", "INVESTIGATION REQUEST", "REQUEST FOR INVESTIGATION", "RADIOLOGY / LAB REQUEST"])
    signed = rng.random() < 0.8
    stamped = rng.random() < 0.3
    signed, stamped = _force(signed, stamped, signoff)
    body = (_header(f, rng, lay, title, info) + f"<div class='chkgrid'>{boxes}</div>"
            + _signoff(f, rng, doctor, d(service_date).upper(), signed, stamped, role="Requesting Doctor"))
    return page(f, body, CSS, st=lay), _truth("order_or_prescription", variant, f, patient, service_date, signed, stamped, layout=lay,
                                      family="lab_request", title=title)


CSS = """
.pt2 { margin: 6px 0 10px; font-size: 12px; width: 100%; } .pt2 td { padding: 1px 6px 1px 0; vertical-align: top; }
.pt2 .k { font-weight: bold; white-space: nowrap; } .pt2 > tbody > tr > td { width: 50%; }
.boxes { width: 100%; margin: 6px 0 12px; font-size: 11.5px; } .boxes td { border: 1px solid #888; padding: 4px 6px; vertical-align: top; }
.boxes .k { font-size: 10px; color: #444; text-transform: uppercase; }
.sech { font-weight: bold; margin-top: 9px; font-size: 12px; } .secb { margin-top: 2px; text-align: justify; }
.sec { margin-top: 7px; text-align: justify; }
.signoff { display: flex; justify-content: space-between; align-items: center; margin-top: 30px; }
.unsigned { font-size: 12px; padding-top: 30px; } .inlinestamp .stamp { position: static; }
.items { margin-top: 6px; font-size: 12px; } .items th { text-align: left; padding: 4px 6px; } .items td { padding: 3px 6px; }
.num { text-align: right; white-space: nowrap; }
.it-a th { background: #222; color: white; } .it-a td { border-bottom: 1px solid #ddd; }
.it-b th { border-bottom: 2px solid #333; border-top: 2px solid #333; } .it-b td { border-bottom: 1px dotted #aaa; }
.it-c th { background: var(--accent); color: white; } .it-c td { border: 1px solid #bbb; }
.grp td { font-weight: bold; padding-top: 8px; text-decoration: underline; }
.comment { font-style: italic; margin-top: 10px; }
.rx { font-size: 34px; font-family: Georgia, serif; margin: 6px 0 0; } .rxlist li { margin: 6px 0; font-size: 13px; }
.chkgrid { columns: 2; font-size: 12.5px; margin: 8px 0; } .chk { margin: 3px 0; }
"""
