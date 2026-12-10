"""Administrative documents: payment receipts, claim forms, referral and
attendance letters, and hospital paperwork that is not proof of care.

The "none" documents matter as much as the rest. They come from the same
fictional hospitals, with the same letterheads, stamps and signatures, so a
model cannot learn "hospital layout means proof". Only the content differs.
"""

from datetime import timedelta

from components import box_stamp, esc, letterhead, logo_svg, page, round_stamp, signature
from clinical import CSS as CLIN_CSS, _fmt_date, _force, _header, _signoff, _truth
from money import fmt, in_words
import layout as LY
import world as W

ICD10 = [("I10", "Essential hypertension"), ("B54", "Malaria, unspecified"),
         ("E11.9", "Type 2 diabetes mellitus without complications"), ("O82", "Delivery by caesarean section"),
         ("K35.80", "Acute appendicitis"), ("K40.90", "Inguinal hernia, unilateral"),
         ("J06.9", "Acute upper respiratory infection"), ("N39.0", "Urinary tract infection"),
         ("O99.0", "Anaemia complicating pregnancy"), ("N18.6", "End stage renal disease"),
         ("S06.9", "Intracranial injury, unspecified"), ("M54.5", "Low back pain"),
         ("I50.9", "Heart failure, unspecified"), ("O80", "Single spontaneous delivery")]


# ---------------------------------------------------------------- receipts

def receipt(rng, f, patient, service_date, amount, variant, signoff=None):
    lay = LY.draw(rng, variant)
    d = _fmt_date(rng.choice(["dmy", "long", "short", "dmy2"]))
    cur = rng.choice(["symbol", "code", "letter"])
    purpose = rng.choice(["consultation and investigations", "hospital bill", "surgery (part payment)", "admission deposit",
                          "drugs and consumables", "antenatal care", "dialysis session", "laboratory tests"])
    mode = rng.choice(["Cash", "POS", "Bank Transfer", "Cheque"])
    no = f"{rng.randint(1, 99999):05d}"
    cashier = W.person(rng)[0]
    signed = rng.random() < 0.8
    stamped = rng.random() < 0.7
    signed, stamped = _force(signed, stamped, signoff)
    design = lay["receipt"]
    if design == "booklet":     # receipt booklet
        lh, _ = letterhead(f, rng, "centered")
        body = (f"{lh}<div class='rcpt'><div class='rtitle'>OFFICIAL RECEIPT <span class='rno'>No. {no}</span></div>"
                f"<p>Date: <u>{d(service_date)}</u></p>"
                f"<p>Received from <u>&nbsp;{esc(patient['name'])}&nbsp;</u></p>"
                f"<p>the sum of <u>&nbsp;{esc(in_words(amount))}&nbsp;</u></p>"
                f"<p>being payment for <u>&nbsp;{esc(purpose)}&nbsp;</u></p>"
                f"<p>{mode} &nbsp;&nbsp; <span class='amtbox'>{fmt(amount, cur)}</span></p></div>")
    elif design == "pos":       # POS / thermal style
        body = (f"<div class='slip'><div class='slipname'>{esc(f.name).upper()}</div>"
                f"<div class='slipaddr'>{esc(f.address['line'])}, {esc(f.address['area'])}<br>{esc(f.phone)}</div>"
                f"<div class='sliptitle'>PAYMENT RECEIPT</div>Receipt No: {no}<br>Date: {d(service_date)} {rng.randint(8, 18)}:{rng.randint(10, 59)}"
                f"<br>Patient: {esc(patient['name'])}<br>Purpose: {esc(purpose)}<hr>"
                f"<table class='sliptab'><tr><td>AMOUNT</td><td class='num'><b>{fmt(amount, cur)}</b></td></tr>"
                f"<tr><td>MODE</td><td class='num'>{mode.upper()}</td></tr>"
                f"<tr><td>TERMINAL</td><td class='num'>{rng.randint(20000000, 29999999)}</td></tr></table><hr>"
                f"<div style='text-align:center'>Cashier: {esc(cashier)}<br>THANK YOU</div></div>")
    elif design == "slipbox":   # small bordered form with ruled fields
        body = (f"<div class='rbox'><div class='slipname'>{esc(f.name).upper()}</div>"
                f"<div class='slipaddr'>{esc(f.address['line'])}, {esc(f.address['city'])} &bull; {esc(f.phone)}</div>"
                f"<div class='sliptitle'>CASH / PAYMENT RECEIPT</div>"
                f"<div class='rf'>No. <b>{no}</b><span style='float:right'>Date: {d(service_date)}</span></div>"
                f"<div class='rf'>Name: {esc(patient['name'])}</div><div class='rf'>For: {esc(purpose)}</div>"
                f"<div class='rf'>Amount: <b>{fmt(amount, cur)}</b> &nbsp; ({mode})</div>"
                f"<div class='rf small'>{esc(in_words(amount))}</div></div>")
    elif design == "carbon":    # carbon-copy booklet, filled in by hand
        hand = rng.choice(["Caveat", "ReenieBeanie", "HomemadeApple"])
        ink = "font-family:'" + hand + "';color:#1f3fa8;font-size:20px"
        lh, _ = letterhead(f, rng, lay["letterhead"])
        body = (f"{lh}<div class='carbon'><div class='rtitle'>RECEIPT <span class='rno'>No. {no}</span></div>"
                f"<p>Date <span class='hw' style=\"{ink}\">{d(service_date)}</span></p>"
                f"<p>Received with thanks from <span class='hw' style=\"{ink}\">{esc(patient['name'])}</span></p>"
                f"<p>The sum of <span class='hw' style=\"{ink}\">{esc(in_words(amount).replace(' Only', ''))}</span></p>"
                f"<p>Being <span class='hw' style=\"{ink}\">{esc(purpose)}</span></p>"
                f"<p><span class='amtbox' style=\"{ink}\">{fmt(amount, 'letter')}</span></p></div>")
    else:                       # computer-printed table (test-only design)
        lh, _ = letterhead(f, rng, lay["letterhead"])
        body = (f"{lh}<div class='doctitle'>PAYMENT RECEIPT</div><table class='items it-c'>"
                f"<tr><th>Receipt No.</th><th>Date</th><th>Patient</th><th>Description</th><th>Mode</th><th>Amount</th></tr>"
                f"<tr><td>{no}</td><td>{d(service_date)}</td><td>{esc(patient['name'])}</td><td>{esc(purpose)}</td>"
                f"<td>{mode}</td><td class='num'>{fmt(amount, cur)}</td></tr></table>"
                f"<p class='words'>{esc(in_words(amount))}</p>")
    sig = f"<div class='sigarea'>{signature(cashier, rng, caption='Cashier')}</div>" if signed else ""
    st = (f"<div style='position:absolute;top:{rng.randint(260, 460)}px;left:{rng.randint(380, 560)}px'>"
          f"{box_stamp(rng.choice(['PAID', 'CASH RECEIVED', 'PAYMENT RECEIVED']), f.stamp_color, rng) if rng.random() < 0.5 else round_stamp(f, d(service_date).upper(), rng, label='PAID')}</div>") if stamped else ""
    t = _truth("payment_receipt", variant, f, patient, service_date, signed, stamped, family="receipt", title="RECEIPT")
    t.update(total=float(amount), elements=dict(patient=True, facility=True, date_of_service=True,
                                                what_was_done=True, amount=True, sign_off=signed or stamped))
    t["layout"] = lay
    return page(f, body + sig + st, CSS, st=lay), t


# ---------------------------------------------------------------- claim forms

def claim_form(rng, f, patient, doctor, service_date, amount, variant, signoff=None):
    lay = LY.draw(rng, variant)
    d = _fmt_date(rng.choice(["dmy", "long", "short", "dmy2"]))
    hmo = rng.choice(W.HMOS)
    code, dx = rng.choice(ICD10)
    title = rng.choice(["HMO CLAIM FORM", "CLAIM FORM", "NHIA CLAIM FORM", "ENCOUNTER / CLAIM FORM"]) if rng.random() < 0.7 \
        else rng.choice(["REFERRAL AND AUTHORISATION SLIP", "PRE-AUTHORISATION REQUEST"])
    services = rng.sample([s for s in W.SERVICES if s[2] != "Room & Bed"], rng.randint(2, 5))
    rows = "".join(f"<tr><td>{s[0]}</td><td>{esc(s[1])}</td><td class='num'>{fmt(W.price(rng, s[3], s[4]), 'bare')}</td></tr>" for s in services)
    info = [("Enrollee", patient["name"]), ("Enrollee ID", f"{rng.choice(['NHIA', 'ENR'])}/{rng.randint(100000, 999999)}"),
            ("HMO", hmo), ("Date of Encounter", d(service_date)), ("Authorisation Code", f"AUTH-{rng.randint(10000000, 99999999)}"),
            ("Diagnosis (ICD-10)", f"{code} {dx}")]
    signed = rng.random() < 0.8
    stamped = rng.random() < 0.6
    signed, stamped = _force(signed, stamped, signoff)
    enrollee_sig = signature(patient["name"], rng, caption="Enrollee's signature") if rng.random() < 0.7 else ""
    body = (_header(f, rng, lay, title, info)
            + f"<table class='items it-{lay['table']}'><tr><th>Code</th><th>Service Rendered</th><th>Amount</th></tr>{rows}</table>"
            + f"<div class='signoff'><div>{enrollee_sig}</div></div>"
            + _signoff(f, rng, doctor, d(service_date).upper(), signed, stamped, role="Attending Physician"))
    t = _truth("insurance_or_claim", variant, f, patient, service_date, signed, stamped, family="claim", title=title, layout=lay)
    return page(f, body, CLIN_CSS + CSS, st=lay), t


# ---------------------------------------------------------------- letters

def letter(rng, f, patient, doctor, service_date, variant, mtsample=None, signoff=None):
    lay = LY.draw(rng, variant)
    """Referral or attendance letter. `mtsample` sections, if given, form the body."""
    d = _fmt_date(rng.choice(["dmy", "long", "short"]))
    lh, _ = letterhead(f, rng, lay["letterhead"])
    kind = "referral" if mtsample else rng.choice(["attendance", "referral", "fitness"])
    ref = f"Ref: {rng.choice(['MED', 'CLN', 'OPD'])}/{rng.randint(100, 9999)}/{service_date.year}"
    if mtsample:
        para = "".join(f"<p>{('<b>' + esc(h) + ':</b> ') if h else ''}{esc(b)}</p>" for h, b in mtsample)
        head = f"<p>Dear Colleague,</p><p><b>RE: {esc(patient['name'].upper())}</b></p>"
    elif kind == "attendance":
        head = f"<p><b>TO WHOM IT MAY CONCERN</b></p><p><b>RE: {esc(patient['name'].upper())}</b></p>"
        para = (f"<p>This is to certify that the above named, a {patient['age']}-year-old "
                f"{'man' if patient['sex'] == 'M' else 'woman'}, attended our {esc(rng.choice(['outpatient clinic', 'hospital', 'cardiology clinic', 'antenatal clinic']))} "
                f"on {d(service_date)} and was {esc(rng.choice(['seen and treated', 'reviewed and managed', 'admitted and managed', 'evaluated']))} "
                f"for {esc(rng.choice(ICD10)[1].lower())}.</p>"
                f"<p>{esc(rng.choice(['He/she is to be excused from work for 5 days.', 'Kindly accord him/her the necessary assistance.', 'He/she is to return for review in two weeks.']))}</p>")
    elif kind == "fitness":
        head = f"<p><b>MEDICAL REPORT</b></p><p><b>RE: {esc(patient['name'].upper())}</b></p>"
        para = (f"<p>The above named was examined in this hospital on {d(service_date)}. "
                f"{esc(rng.choice(['Findings were essentially normal.', 'Blood pressure was elevated and treatment was commenced.', 'He/she has recovered from the recent illness.']))}</p>"
                f"<p>{esc(rng.choice(['He/she is medically fit to resume duties.', 'Follow-up is recommended in one month.']))}</p>")
    else:
        dx = rng.choice(ICD10)[1].lower()
        head = f"<p>{esc(rng.choice(['The Consultant', 'Dear Colleague', 'The Medical Director']))},</p><p><b>RE: REFERRAL OF {esc(patient['name'].upper())}</b></p>"
        para = (f"<p>Kindly see the above named {patient['age']}-year-old {'man' if patient['sex'] == 'M' else 'woman'} "
                f"who presented to us on {d(service_date)} with {esc(dx)}. "
                f"{esc(rng.choice(['Initial investigations and treatment were commenced.', 'We have stabilised the patient.', 'Investigations are attached.']))}</p>"
                f"<p>I am referring for {esc(rng.choice(['further evaluation and management', 'specialist review', 'surgical opinion', 'dialysis']))}. Thank you.</p>")
    signed = rng.random() < 0.85
    stamped = rng.random() < 0.5
    signed, stamped = _force(signed, stamped, signoff)
    body = (f"{lh}<p style='text-align:right'>{ref}<br>{d(service_date + timedelta(days=rng.randint(0, 2)))}</p>{head}{para}"
            f"<p>Yours faithfully,</p>" + _signoff(f, rng, doctor, d(service_date).upper(), signed, stamped))
    t = _truth("referral_or_attendance_letter", variant, f, patient, service_date, signed, stamped, layout=lay,
               family=f"letter_{'mtsamples' if mtsample else kind}", title=kind)
    return page(f, body, CLIN_CSS + CSS, st=lay), t


# ---------------------------------------------------------------- not proof of care

NONE_KINDS = ["tariff", "registration_form", "consent_form", "appointment_card", "leaflet", "blank_letterhead",
              "bank_transfer", "blank_page"]


def not_proof(rng, f, patient, service_date, variant, kind=None):
    lay = LY.draw(rng, variant)
    """Hospital paperwork that proves nothing about a particular episode of care."""
    kind = kind or rng.choice(NONE_KINDS)
    d = _fmt_date(rng.choice(["dmy", "long", "short"]))
    lh, _ = letterhead(f, rng, lay["letterhead"])
    if kind == "tariff":
        rows = "".join(f"<tr><td>{esc(s[1])}</td><td class='num'>{fmt(W.price(rng, s[3], s[4]), rng.choice(['symbol', 'bare']))}</td></tr>"
                       for s in rng.sample(W.SERVICES, rng.randint(10, 20)))
        body = f"{lh}{LY.title(rng.choice(['PRICE LIST', 'HOSPITAL TARIFF', 'SCHEDULE OF FEES']) + ' ' + str(service_date.year), lay)}<table class='items it-{lay['table']}'><tr><th>Service</th><th>Fee</th></tr>{rows}</table>"
    elif kind == "registration_form":
        fields = ["Surname", "Other Names", "Date of Birth", "Sex", "Marital Status", "Occupation", "Address", "Phone",
                  "Next of Kin", "Next of Kin Phone", "Religion", "State of Origin", "HMO (if any)"]
        body = f"{lh}<div class='doctitle'>PATIENT REGISTRATION FORM</div>" + "".join(
            f"<div class='field'>{esc(x)}: <span class='blank'></span></div>" for x in fields)
    elif kind == "consent_form":
        body = (f"{lh}<div class='doctitle'>CONSENT FOR {esc(rng.choice(['SURGERY', 'ANAESTHESIA', 'BLOOD TRANSFUSION', 'PROCEDURE']))}</div>"
                "<p>I, ______________________________ of ______________________________ hereby consent to undergo the "
                "operation / procedure of ______________________________ the nature and effect of which have been explained to me by "
                "Dr. ______________________.</p><p>I understand that the operation may carry risks and that no guarantee has been given.</p>"
                "<div class='field'>Signature of patient: <span class='blank'></span></div><div class='field'>Date: <span class='blank'></span></div>"
                "<div class='field'>Witness: <span class='blank'></span></div>")
    elif kind == "appointment_card":
        rows = "".join("<tr><td>&nbsp;</td><td></td><td></td></tr>" for _ in range(8))
        body = (f"<div class='card'>{logo_svg(f.logo, f.accent, 40)}<b>{esc(f.name)}</b><div class='doctitle'>APPOINTMENT CARD</div>"
                f"<div class='field'>Name: <span class='blank'></span></div><div class='field'>Hospital No: <span class='blank'></span></div>"
                f"<table class='items it-b'><tr><th>Date</th><th>Clinic</th><th>Time</th></tr>{rows}</table></div>")
    elif kind == "leaflet":
        topic = rng.choice([("KNOW YOUR BLOOD PRESSURE", ["High blood pressure often has no symptoms.", "Check your blood pressure at least once a year.",
                                                          "Reduce salt, stay active and take your medicines as prescribed."]),
                            ("PROTECT YOUR FAMILY FROM MALARIA", ["Sleep under a treated net every night.", "Clear stagnant water around your home.",
                                                                  "See a doctor early if you have fever."]),
                            ("ANTENATAL CARE SAVES LIVES", ["Register early in pregnancy.", "Attend all your antenatal visits.",
                                                            "Deliver in a health facility with skilled attendants."])])
        body = f"{lh}<div class='doctitle' style='font-size:22px'>{esc(topic[0])}</div><ul class='leaf'>" + "".join(
            f"<li>{esc(x)}</li>" for x in topic[1]) + f"</ul><p>{esc(rng.choice(['Visit our clinic Monday to Saturday.', 'Call us for enquiries.']))} {esc(f.phone)}</p>"
    elif kind == "blank_letterhead":
        body = lh + ("<div style='height:700px'></div>" if rng.random() < 0.6 else f"<p style='margin-top:40px'>{d(service_date)}</p>")
    elif kind == "bank_transfer":
        bank = rng.choice(["Harbour Bank", "Unity Trust Bank", "Crestline Bank", "First Meridian Bank"])
        amt = W.price(rng, 20000, 900000)
        body = (f"<div class='card'><div class='doctitle'>{esc(bank.upper())}</div><div class='doctitle'>TRANSACTION RECEIPT</div>"
                f"<table class='items it-b'><tr><td>Amount</td><td class='num'><b>{fmt(amt, 'symbol')}</b></td></tr>"
                f"<tr><td>Sender</td><td class='num'>{esc(W.person(rng)[0])}</td></tr><tr><td>Beneficiary</td><td class='num'>{esc(f.name)}</td></tr>"
                f"<tr><td>Narration</td><td class='num'>{esc(rng.choice(['hospital bill', 'medical', 'payment', 'deposit for mum']))}</td></tr>"
                f"<tr><td>Date</td><td class='num'>{d(service_date)}</td></tr><tr><td>Status</td><td class='num'>SUCCESSFUL</td></tr>"
                f"<tr><td>Session ID</td><td class='num'>{rng.randint(10**15, 10**16 - 1)}</td></tr></table></div>")
    else:  # blank page
        body = "<div style='height:960px'></div>" + (f"<div style='color:#bbb;font-size:9px'>{rng.randint(1, 9)}</div>" if rng.random() < 0.3 else "")
    stamped = kind in ("blank_letterhead", "consent_form", "registration_form") and rng.random() < 0.3
    st = (f"<div style='position:absolute;top:{rng.randint(300, 700)}px;left:{rng.randint(300, 540)}px'>"
          f"{round_stamp(f, d(service_date).upper(), rng)}</div>") if stamped else ""
    t = dict(doc_type="none", family=f"none_{kind}", variant=variant, layout=lay, facility=f.name, facility_kind=f.kind,
             patient=None, date_of_service=None, total=None, signed=False, stamped=stamped, title=kind,
             elements=dict(patient=False, facility=kind not in ("blank_page",), date_of_service=False,
                           what_was_done=False, amount=kind in ("tariff", "bank_transfer"), sign_off=stamped))
    return page(f, body + st, CLIN_CSS + CSS, st=lay), t


CSS = """
.rcpt { border: 2px solid var(--accent); padding: 16px 22px; margin-top: 10px; font-size: 14px; }
.rtitle { font-weight: bold; font-size: 18px; letter-spacing: 2px; color: var(--accent); }
.rno { float: right; color: #b0232a; font-family: 'Courier New'; } .rcpt u { text-decoration: none; border-bottom: 1px dotted #333; }
.amtbox { border: 2px solid #333; padding: 4px 14px; font-weight: bold; float: right; }
.slip { width: 340px; margin: 0 auto; font-family: 'Courier New', monospace; font-size: 12px; border: 1px dashed #bbb; padding: 14px; }
.slipname { text-align: center; font-weight: bold; font-size: 15px; } .slipaddr { text-align: center; font-size: 10.5px; }
.sliptitle { text-align: center; font-weight: bold; margin: 8px 0; letter-spacing: 2px; } .sliptab { width: 100%; }
.words { font-style: italic; text-align: right; }
.rbox { width: 430px; margin: 20px auto; border: 2px solid #333; padding: 12px 16px; font-family: Arial, sans-serif; }
.rf { border-bottom: 1px solid #999; padding: 6px 0; } .rf.small { font-size: 11px; font-style: italic; }
.carbon { background: #f4f1e6; border: 1px solid #b9b39c; padding: 14px 20px; margin-top: 12px; font-size: 14px; }
.carbon p { border-bottom: 1px dotted #777; padding-bottom: 2px; } .hw { margin-left: 10px; } .sigarea { margin-top: 36px; }
.field { margin: 12px 0; font-size: 13px; } .blank { display: inline-block; width: 60%; border-bottom: 1px solid #333; }
.card { width: 520px; margin: 30px auto; border: 2px solid #333; padding: 18px; }
.leaf li { font-size: 16px; margin: 12px 0; }
"""
