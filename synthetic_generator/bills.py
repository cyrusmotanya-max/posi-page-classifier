"""Hospital bills in six families, plus the pro forma estimate.

Families, from the reference bills and Nigerian practice:
  itemized      grouped by category with codes, rates and units (main private-hospital style)
  summary       a few charge lines, then payments, adjustments and balance
  letter        letter-style invoice with a tear-off payment slip
  slip          narrow small-clinic bill: deposit, balance, cash / POS / transfer
  hmo           HMO or NHIA bill: authorisation code, enrollee, patient's co-payment
  pharmacy      drugs with quantities and unit prices

Each document draws its own layout (synth/layout.py). Variant "c" draws from a
test-only pool of layout parts that training documents never use, so a model
that memorised our layouts fails on it.

The pro forma is the same builder with `pro_forma=True`: issued before care,
titled as an estimate, no payments, and a validity period.
"""

from datetime import timedelta

from components import box_stamp, esc, letterhead, page, round_stamp, signature
from clinical import _force
from money import fmt, in_words
import layout as LY
import world as W

FAMILIES = ["itemized", "summary", "letter", "slip", "hmo", "pharmacy"]
VARIANTS = ["a", "b", "c"]
HELD_OUT = "c"

PRO_FORMA_TITLES = ["PRO FORMA INVOICE", "PROFORMA INVOICE", "ESTIMATE OF CHARGES",
                    "COST ESTIMATE", "QUOTATION FOR MEDICAL SERVICES", "PRE-ADMISSION ESTIMATE"]
BILL_TITLES = {
    "itemized": ["FINAL BILL", "PATIENT BILL", "INVOICE", "DETAILED BILL", "PROVISIONAL BILL"],
    "summary": ["STATEMENT OF ACCOUNT", "PATIENT STATEMENT", "SUMMARY OF CHARGES"],
    "letter": ["INVOICE", "BILL FOR SERVICES"],
    "slip": ["BILL", "CASH BILL", "INVOICE"],
    "hmo": ["HMO BILL", "CLAIM INVOICE", "NHIA SERVICE BILL"],
    "pharmacy": ["PHARMACY BILL", "DRUG INVOICE", "SALES INVOICE"],
}


def _date(d, style):
    return {"dmy": d.strftime("%d/%m/%Y"), "dmy2": d.strftime("%d-%m-%Y"),
            "long": d.strftime("%d %B %Y"), "short": d.strftime("%d-%b-%y"),
            "iso": d.strftime("%Y-%m-%d")}[style]


def line_items(rng, package, days):
    items = []
    for code in W.PACKAGES[package]:
        c, desc, cat, lo, hi, unit = W.SERVICE[code]
        qty = days if unit == "day" else (rng.randint(1, 4) if unit in ("dose", "session") else 1)
        rate = W.price(rng, lo, hi)
        items.append(dict(code=c, desc=desc, cat=cat, qty=qty, rate=rate, amount=rate * qty))
    if rng.random() < 0.7:
        for name, form, n, lo, hi in rng.sample(W.DRUGS, rng.randint(1, 4)):
            rate = W.price(rng, lo, hi)
            q = rng.randint(1, 2)
            items.append(dict(code=f"PHM{rng.randint(100, 999)}", desc=f"{name} x{n} {form}",
                              cat="Pharmacy", qty=q, rate=rate, amount=rate * q))
    return items


def pharmacy_items(rng):
    items = []
    for name, form, n, lo, hi in rng.sample(W.DRUGS, rng.randint(3, 8)):
        rate = W.price(rng, lo, hi)
        q = rng.randint(1, 3)
        items.append(dict(code=f"{rng.randint(10000, 99999)}", desc=f"{name}", pack=f"{n} {form}",
                          cat="Pharmacy", qty=q, rate=rate, amount=rate * q))
    return items


def build(rng, facility, patient, doctor, service_date, package, family, variant,
          pro_forma=False, payer=None, signoff=None, paid_fraction=None):
    """Return (html, truth) for one bill or pro forma."""
    days = rng.randint(1, 6) if any(x in package for x in ("admission", "caesarean", "appendic", "hernia", "delivery", "head")) else 1
    items = pharmacy_items(rng) if family == "pharmacy" else line_items(rng, package, days)
    total = float(sum(i["amount"] for i in items))
    cur = rng.choice(["symbol", "code", "letter", "bare"])
    dstyle = rng.choice(["dmy", "dmy2", "long", "short"])
    issue = service_date - timedelta(days=rng.randint(1, 14)) if pro_forma else \
        service_date + timedelta(days=rng.randint(0, 3) + (days - 1))
    payer = payer or ("hmo" if family == "hmo" else rng.choice(["self", "self", "self", "employer", "family"]))
    hmo = rng.choice(W.HMOS) if payer == "hmo" else None

    copay = round(total * 0.1, 2) if family == "hmo" else 0.0
    if pro_forma:
        paid = 0.0
    elif family == "hmo":
        paid = rng.choice([0.0, copay])
    else:
        paid = total if rng.random() < 0.55 else round(total * rng.choice([0.3, 0.5, 0.7, 0.9]), -2)
    if paid_fraction is not None and not pro_forma:
        # Episodes: the only payment before final release is PỌSI's upfront amount.
        paid = round(total * paid_fraction, -2)
    title = rng.choice(PRO_FORMA_TITLES) if pro_forma else rng.choice(BILL_TITLES[family])
    signed = rng.random() < (0.55 if family in ("slip", "pharmacy") else 0.75)
    stamped = rng.random() < (0.8 if family in ("slip", "pharmacy") else 0.6)
    signed, stamped = _force(signed, stamped, signoff)
    invoice_no = f"{rng.choice(['INV', 'BL', 'PF' if pro_forma else 'HB', ''])}{rng.randint(1000, 999999):06d}"
    hosp_no = f"{rng.choice(['HN', 'PT', 'MRN', ''])}{rng.randint(10000, 999999)}"

    st = LY.draw(rng, variant)
    ctx = dict(st=st, f=facility, patient=patient, doctor=doctor, items=items, total=total, cur=cur,
               d=lambda x: _date(x, dstyle), issue=issue, service_date=service_date, days=days,
               paid=paid, copay=copay, hmo=hmo, payer=payer, title=title, variant=variant,
               invoice_no=invoice_no, hosp_no=hosp_no, pro_forma=pro_forma, rng=rng,
               enrollee=f"{rng.choice(['NHIA', 'ENR', 'CRH'])}/{rng.randint(100000, 999999)}",
               auth=f"AUTH-{rng.randint(10000000, 99999999)}")
    body = RENDER[family](ctx)

    # Stamp and signature, placed low on the page, varying by variant.
    sig_html = ""
    if signed:
        if family in ("hmo", "itemized") and rng.random() < 0.5:
            sig_html = signature(doctor["name"], rng, caption=rng.choice(["Consultant", "Attending Physician"]))
        else:
            sig_html = signature(W.person(rng)[0], rng, caption=rng.choice(
                ["Accounts Officer", "Cashier", "Billing Officer", "For: Management", "Authorised Signatory"]))
    stamp_html = ""
    if stamped:
        top = rng.randint(620, 860)
        left = rng.randint(380, 560)
        if not pro_forma and paid >= total and rng.random() < 0.5:
            stamp_html = f"<div style='position:absolute;top:{top}px;left:{left}px'>" \
                         f"{box_stamp(rng.choice(['PAID', 'PAID IN FULL', 'CASH RECEIVED']), facility.stamp_color, rng)}</div>"
        else:
            stamp_html = f"<div style='position:absolute;top:{top}px;left:{left}px'>" \
                         f"{round_stamp(facility, _date(issue, 'short').upper(), rng, label=rng.choice(['ACCOUNTS', 'BILLING', 'RECORDS']) if pro_forma else None)}</div>"
    footer = ""
    if pro_forma:
        footer = f"<p class='pfnote'>{rng.choice(['This is an estimate only and not a receipt.', 'Estimate valid for 30 days from date of issue.', 'Final charges may vary with length of stay and clinical need.', 'Deposit of at least 70% required before admission.'])}</p>"
    html = page(facility, body + footer + f"<div class='sigarea'>{sig_html}</div>" + stamp_html, CSS, st=st)

    truth = dict(
        doc_type="pro_forma_estimate" if pro_forma else "itemized_bill",
        family=family, variant=variant, layout=st, facility=facility.name, facility_kind=facility.kind,
        patient=patient["name"], date_of_service=service_date.isoformat(), issue_date=issue.isoformat(),
        total=total, amount_paid=paid, currency_style=cur, title=title, n_items=len(items),
        signed=signed, stamped=stamped, payer=payer,
        elements=dict(patient=True, facility=True, date_of_service=not pro_forma,
                      what_was_done=True, amount=True, sign_off=signed or stamped),
    )
    return html, truth


# ---------------------------------------------------------------- family renderers

def _patient_block(c, cols=2):
    p, rng = c["patient"], c["rng"]
    rows = [("Patient Name", p["name"]), ("Hospital No.", c["hosp_no"]),
            ("Sex / Age", f"{p['sex']} / {p['age']} yrs"), ("Phone", p["phone"]),
            ("Bill No.", c["invoice_no"]), ("Date", c["d"](c["issue"]))]
    if not c["pro_forma"]:
        rows.append(("Date of Service", c["d"](c["service_date"])))
        if c["days"] > 1:
            rows.append(("Admission", f"{c['d'](c['service_date'])} ({c['days']} days)"))
    else:
        rows.append(("Planned Date", c["d"](c["service_date"])))
    rows.append(("Consultant", c["doctor"]["name"]))
    if c["hmo"]:
        rows.append(("Payer", c["hmo"]))
    tail = rows[2:]
    rng.shuffle(tail)
    return LY.info_block(rows[:2] + tail, c["st"])


def _totals(c, rows_extra=()):
    cur = c["cur"]
    rows = [("Total Amount", fmt(c["total"], cur))]
    rows += list(rows_extra)
    if not c["pro_forma"]:
        rows += [("Amount Paid", fmt(c["paid"], cur)), ("Balance", fmt(c["total"] - c["paid"], cur))]
    t = "".join(f"<tr><td>{esc(k)}</td><td class='num'>{esc(v)}</td></tr>" for k, v in rows)
    words = f"<div class='words'>Amount in words: {esc(in_words(c['total']))}</div>" if c["rng"].random() < 0.7 else ""
    return f"<table class='tot'>{t}</table>{words}"


def r_itemized(c):
    lh, _ = letterhead(c["f"], c["rng"], c["st"]["letterhead"])
    cur, v = c["cur"], c["st"]["table"]
    groups = {}
    for i in c["items"]:
        groups.setdefault(i["cat"], []).append(i)
    rows = ""
    for cat, its in groups.items():
        rows += f"<tr class='grp'><td colspan='5'>{esc(cat)}</td></tr>"
        for i in its:
            rows += (f"<tr><td>{esc(i['code'])}</td><td>{esc(i['desc'])}</td><td class='num'>{i['qty']}</td>"
                     f"<td class='num'>{fmt(i['rate'], 'bare')}</td><td class='num'>{fmt(i['amount'], 'bare')}</td></tr>")
        if v != "b":
            rows += f"<tr class='sub'><td colspan='4'>Subtotal</td><td class='num'>{fmt(sum(i['amount'] for i in its), 'bare')}</td></tr>"
    head = "<tr><th>Code</th><th>Particulars</th><th>Qty</th><th>Rate</th><th>Amount</th></tr>" if v != "c" else \
           "<tr><th>Ref</th><th>Description of Service</th><th>Units</th><th>Unit Price</th><th>Total</th></tr>"
    return (f"{lh}{LY.title(c['title'], c['st'])}{_patient_block(c)}"
            f"<table class='items it-{c['st']['table']}'>{head}{rows}</table>{_totals(c)}")


def r_summary(c):
    lh, _ = letterhead(c["f"], c["rng"], c["st"]["letterhead"])
    cur = c["cur"]
    groups = {}
    for i in c["items"]:
        groups[i["cat"]] = groups.get(i["cat"], 0) + i["amount"]
    rows = "".join(f"<tr><td>{esc(k).upper()}</td><td class='num'>{fmt(a, 'bare')}</td></tr>" for k, a in groups.items())
    pay = ""
    if not c["pro_forma"] and c["paid"]:
        pay = (f"<div class='sect'>Payments and Adjustments</div><table class='items it-a'>"
               f"<tr><th>Date</th><th>Description</th><th>Amount</th></tr>"
               f"<tr><td>{c['d'](c['issue'])}</td><td>{esc(c['rng'].choice(['Payment - Transfer', 'Payment - POS', 'Payment - Cash', 'Deposit']))}</td>"
               f"<td class='num'>({fmt(c['paid'], 'bare')})</td></tr></table>")
    return (f"{lh}{LY.title(c['title'], c['st'])}{_patient_block(c, cols=2)}"
            f"<div class='sect'>Summary of Charges</div><table class='items it-{c['st']['table']}'>"
            f"<tr><th>Description</th><th>Amount ({'NGN' if cur != 'symbol' else '₦'})</th></tr>{rows}</table>"
            f"{pay}{_totals(c)}")


def r_letter(c):
    f, rng, cur = c["f"], c["rng"], c["cur"]
    lh, _ = letterhead(f, rng, c["st"]["letterhead"])
    stub = ""
    if rng.random() < 0.6 and not c["pro_forma"]:
        stub = (f"<div class='stub'><div><b>PLEASE RETURN THIS PORTION WITH PAYMENT</b><br>Patient: {esc(c['patient']['name'])}"
                f"<br>Account No: {esc(c['hosp_no'])}</div><div class='stubamt'>Amount Due<br>"
                f"<b>{fmt(c['total'] - c['paid'], cur)}</b></div></div><div class='cut'>- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -</div>")
    lines = "".join(f"<tr><td>{esc(i['desc'])}</td><td class='num'>{fmt(i['amount'], cur)}</td></tr>" for i in c["items"][:8])
    greet = rng.choice(["Dear", "Attention:"])
    opener = ("Please find below the estimated cost of your planned treatment." if c["pro_forma"] else
              rng.choice(["Thank you for choosing our hospital for your care. Below is a summary of charges for your recent visit.",
                          "This is to notify you of charges for services rendered to you as listed below."]))
    return (f"{lh}{stub}{LY.title(c['title'], c['st'])}"
            f"<p>{c['d'](c['issue'])}</p><p>{greet} {esc(c['patient']['name'])},</p><p>{opener}</p>"
            f"<p>Date of service: <b>{c['d'](c['service_date'])}</b> &nbsp; Consultant: {esc(c['doctor']['name'])}"
            f" &nbsp; Ref: {esc(c['invoice_no'])}</p>"
            f"<table class='items it-b' style='width:75%'>{lines}</table>{_totals(c)}"
            f"<p>{rng.choice(['Payment may be made by transfer, POS or at the cashier.', 'Kindly settle any outstanding balance within 14 days.', 'Thank you for your patronage.'])}</p>"
            f"<p>Yours faithfully,</p>")


def r_slip(c):
    f, rng, cur = c["f"], c["rng"], c["cur"]
    v = c["st"]["slip"]
    logo = f"<div class='slipname'>{esc(f.name).upper()}</div><div class='slipaddr'>{esc(f.address['line'])}, {esc(f.address['area'])}<br>{esc(f.phone)}</div>"
    rows = "".join(f"<tr><td>{esc(i['desc'][:34])}</td><td class='num'>{fmt(i['amount'], 'bare')}</td></tr>" for i in c["items"])
    mode = rng.choice(["CASH", "POS", "TRANSFER", "POS/CASH"])
    extra = "" if c["pro_forma"] else f"<tr><td>Deposit</td><td class='num'>{fmt(c['paid'], 'bare')}</td></tr><tr><td>Mode</td><td class='num'>{mode}</td></tr>"
    return (f"<div class='slip sl-{v}'>{logo}<div class='sliptitle'>{esc(c['title'])}</div>"
            f"<div>No: {esc(c['invoice_no'])}<br>Date: {c['d'](c['issue'])}<br>Name: {esc(c['patient']['name'])}"
            f"<br>Doctor: {esc(c['doctor']['name'])}</div><hr><table class='sliptab'>{rows}</table><hr>"
            f"<table class='sliptab'><tr><td><b>TOTAL</b></td><td class='num'><b>{fmt(c['total'], cur)}</b></td></tr>{extra}</table></div>")


def r_hmo(c):
    f, rng, cur = c["f"], c["rng"], c["cur"]
    lh, _ = letterhead(f, rng, c["st"]["letterhead"])
    info = (f"<table class='pt'><tr><td class='k'>HMO:</td><td>{esc(c['hmo'])}</td><td class='k'>Enrollee ID:</td><td>{esc(c['enrollee'])}</td></tr>"
            f"<tr><td class='k'>Authorisation Code:</td><td>{esc(c['auth'])}</td><td class='k'>Plan:</td><td>{esc(rng.choice(['Standard', 'Gold', 'Family Plus', 'Corporate', 'NHIA Formal Sector']))}</td></tr></table>")
    rows = "".join(f"<tr><td>{esc(i['code'])}</td><td>{esc(i['desc'])}</td><td class='num'>{i['qty']}</td>"
                   f"<td class='num'>{fmt(i['amount'], 'bare')}</td></tr>" for i in c["items"])
    extra = [("Patient Co-payment (10%)", fmt(c["copay"], cur)), ("Payable by HMO", fmt(c["total"] - c["copay"], cur))]
    return (f"{lh}{LY.title(c['title'], c['st'])}{_patient_block(c)}{info}"
            f"<table class='items it-{c['st']['table']}'><tr><th>Code</th><th>Service</th><th>Qty</th><th>Amount</th></tr>{rows}</table>"
            f"{_totals(c, extra)}")


def r_pharmacy(c):
    f, rng, cur = c["f"], c["rng"], c["cur"]
    lh, _ = letterhead(f, rng, c["st"]["letterhead"])
    rows = "".join(f"<tr><td>{esc(i['desc'])}</td><td>{esc(i['pack'])}</td><td class='num'>{i['qty']}</td>"
                   f"<td class='num'>{fmt(i['rate'], 'bare')}</td><td class='num'>{fmt(i['amount'], 'bare')}</td></tr>" for i in c["items"])
    rx = f"<p>Prescriber: {esc(c['doctor']['name'])} &nbsp; Rx No: {rng.randint(1000, 99999)}</p>" if rng.random() < 0.7 else ""
    return (f"{lh}{LY.title(c['title'], c['st'])}{_patient_block(c, cols=1)}{rx}"
            f"<table class='items it-{c['st']['table']}'><tr><th>Item</th><th>Pack</th><th>Qty</th><th>Unit Price</th><th>Amount</th></tr>{rows}</table>"
            f"{_totals(c)}")


RENDER = dict(itemized=r_itemized, summary=r_summary, letter=r_letter, slip=r_slip, hmo=r_hmo, pharmacy=r_pharmacy)

CSS = """
.pt, .pt2 { margin: 6px 0 10px; font-size: 12px; } .pt td, .pt2 td { padding: 1px 6px 1px 0; vertical-align: top; }
.pt .k, .pt2 .k { font-weight: bold; white-space: nowrap; } .pt2 > tbody > tr > td { width: 50%; }
.items { margin-top: 6px; font-size: 12px; } .items th { text-align: left; padding: 4px 6px; }
.items td { padding: 3px 6px; } .num { text-align: right; white-space: nowrap; }
.it-a th { background: #111; color: white; } .it-a td { border-bottom: 1px solid #ddd; }
.it-b th { border-bottom: 2px solid #333; border-top: 2px solid #333; } .it-b td { border-bottom: 1px dotted #aaa; }
.it-c th { background: var(--accent); color: white; } .it-c td { border: 1px solid #bbb; } .it-c { border: 1px solid #888; }
.grp td { font-weight: bold; padding-top: 8px; text-decoration: underline; border: none !important; }
.sub td { font-style: italic; text-align: right; border-top: 1px solid #999; }
.tot { width: 45%; margin: 10px 0 0 auto; font-size: 13px; } .tot td { padding: 2px 6px; }
.tot tr:first-child td { font-weight: bold; border-top: 2px solid #333; }
.words { font-style: italic; font-size: 11.5px; margin-top: 6px; text-align: right; }
.sect { font-weight: bold; margin-top: 12px; border-bottom: 1px solid #333; }
.sigarea { margin-top: 36px; } .pfnote { font-size: 11px; font-style: italic; margin-top: 16px; }
.stub { display: flex; justify-content: space-between; border: 1px solid #555; padding: 8px 12px; font-size: 11px; }
.stubamt { text-align: right; font-size: 14px; } .cut { color: #888; margin: 4px 0 8px; overflow: hidden; white-space: nowrap; }
.slip { width: 340px; margin: 0 auto; font-family: 'Courier New', monospace; font-size: 12px; border: 1px dashed #bbb; padding: 14px; }
.sl-b { font-family: Arial, sans-serif; } .sl-c { width: 400px; border: 2px solid #333; }
.sl-d { font-family: Verdana, sans-serif; width: 380px; border: 1px solid #333; border-radius: 10px; font-size: 11.5px; }
.slipname { text-align: center; font-weight: bold; font-size: 15px; } .slipaddr { text-align: center; font-size: 10.5px; }
.sliptitle { text-align: center; font-weight: bold; margin: 8px 0; letter-spacing: 2px; }
.sliptab td { padding: 1px 0; }
"""
