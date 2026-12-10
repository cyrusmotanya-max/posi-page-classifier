"""The fictional world the synthetic documents live in.

Patients, clinicians, facilities, HMOs and a price list in naira. Every person
and organisation is an invented combination; none is a real patient, doctor,
hospital or insurer, and any resemblance is coincidence. Prices are rough 2026
private-sector ranges, anchored on a real PỌSI episode: a cardiology
consultation with an echocardiogram at about ₦50,000.
"""

from dataclasses import dataclass, field
import random

# ---------------------------------------------------------------- names

FIRST = {
    "yoruba": ["Adebayo", "Adeola", "Ayomide", "Babatunde", "Bolanle", "Damilola", "Folake",
               "Funmilayo", "Ibukun", "Kehinde", "Morenike", "Olumide", "Oluwaseun", "Omolara",
               "Temitope", "Tolulope", "Yetunde", "Abiodun", "Olabisi", "Adekunle"],
    "igbo": ["Adaeze", "Chiamaka", "Chidi", "Chinedu", "Chioma", "Ebuka", "Ifeoma", "Ikenna",
             "Kelechi", "Ngozi", "Nnamdi", "Obinna", "Ogechi", "Uchenna", "Amaka", "Emeka",
             "Nkechi", "Chukwuemeka", "Ifeanyi", "Somtochukwu"],
    "hausa": ["Abubakar", "Aisha", "Amina", "Bashir", "Fatima", "Hadiza", "Ibrahim", "Maryam",
              "Musa", "Nafisa", "Sadiq", "Umar", "Zainab", "Yusuf", "Hauwa", "Aminu", "Halima",
              "Suleiman", "Rukayya", "Kabiru"],
    "other": ["Efosa", "Osaro", "Ebiere", "Tamuno", "Ekaete", "Ini", "Ese", "Oghenekaro",
              "Grace", "Blessing", "Joseph", "Esther", "Daniel", "Patience", "Samuel", "Victoria"],
}
SURNAME = {
    "yoruba": ["Adeyemi", "Adewale", "Afolabi", "Akinola", "Bakare", "Balogun", "Fashola",
               "Ogunleye", "Okonkwo-Ade", "Oladipo", "Olatunji", "Oyelaran", "Salami", "Adebanjo",
               "Ogundipe", "Ajayi", "Adeniyi", "Oyewole", "Olaniyan", "Akande"],
    "igbo": ["Okafor", "Okeke", "Eze", "Nwosu", "Obi", "Onyekachi", "Chukwu", "Nwachukwu",
             "Okoro", "Ibe", "Anyanwu", "Ezenwa", "Nnadi", "Uzor", "Agu", "Onuoha", "Ekwueme",
             "Mbah", "Ugwu", "Obiora"],
    "hausa": ["Abdullahi", "Bello", "Danjuma", "Garba", "Ibrahim", "Lawal", "Mohammed", "Musa",
              "Sani", "Usman", "Yakubu", "Aliyu", "Shehu", "Tanko", "Adamu", "Haruna", "Idris",
              "Jibrin", "Mustapha", "Suleiman"],
    "other": ["Osagie", "Igbinedion", "Ekpo", "Etim", "Briggs", "George", "Dappa", "Omoregie",
              "Edet", "Akpan", "Okon", "Ikwue", "Agbaje", "Ukpong", "Iyamu", "Ovie"],
}
GROUPS = list(FIRST)

CITIES = {
    "Lagos": ["Lekki", "Ikeja", "Surulere", "Yaba", "Victoria Island", "Ikoyi", "Ajah", "Gbagada"],
    "Abuja": ["Garki", "Wuse", "Maitama", "Gwarinpa", "Asokoro", "Kubwa"],
    "Ibadan": ["Bodija", "Ring Road", "Mokola", "Challenge"],
    "Port Harcourt": ["GRA Phase 2", "Rumuola", "Trans-Amadi", "D-Line"],
    "Enugu": ["Independence Layout", "New Haven", "GRA"],
    "Kano": ["Nassarawa GRA", "Bompai", "Sabon Gari"],
    "Benin City": ["GRA", "Ugbowo", "Sapele Road"],
    "Abeokuta": ["Oke-Ilewo", "Ibara", "Kuto"],
}
STREETS = ["Admiralty Road", "Unity Close", "Hospital Road", "Allen Avenue", "Aminu Kano Crescent",
           "Ring Road", "Bank Road", "Station Road", "Market Street", "Independence Avenue",
           "Ogui Road", "Airport Road", "Church Street", "School Road", "Palm Avenue",
           "Ahmadu Bello Way", "Awolowo Road", "Nnamdi Azikiwe Street"]


def person(rng, group=None):
    g = group or rng.choice(GROUPS)
    return f"{rng.choice(FIRST[g])} {rng.choice(SURNAME[g])}", g


def address(rng, city=None):
    city = city or rng.choice(list(CITIES))
    return dict(line=f"{rng.randint(1, 120)} {rng.choice(STREETS)}",
                area=rng.choice(CITIES[city]), city=city)


def phone(rng):
    return f"0{rng.choice(['803', '806', '813', '816', '703', '706', '805', '807', '809', '905', '908', '812'])}" \
           f" {rng.randint(100, 999)} {rng.randint(1000, 9999)}"


# ---------------------------------------------------------------- facilities

# Name parts are chosen to read as Nigerian facility names without copying any
# real one.
_PREFIX = ["Crestline", "Harmony", "Goodhope", "Evergreen", "Oakridge", "Sunrise", "Cornerstone",
           "Divine Mercy", "Brightpath", "Lifespring", "Kingsway", "Meadowgate", "Silverleaf",
           "Graceland", "Riverbend", "Peacegate", "Olive Crest", "Victory Park", "Beacon",
           "Trinity Vale", "Stillwater", "Summitview", "Ivory Coastline", "Redwood"]
_FOUNDER = ["Ade", "Ola", "Chika", "Musa", "Efe", "Bola", "Nkem", "Tunde", "Hauwa", "Ebi"]
KINDS = {
    "large_private": ["Specialist Hospital", "Hospital", "Medical Centre", "Cardiac & Specialist Centre"],
    "small_clinic": ["Clinic", "Medical Clinic", "Family Clinic", "Hospital & Maternity", "Medical Centre"],
    "government": ["State Specialist Hospital", "General Hospital", "Comprehensive Health Centre",
                   "Teaching Hospital"],
    "pharmacy": ["Pharmacy Ltd", "Pharmacy & Stores", "Pharmaceuticals"],
}
ACCENTS = ["#0B5394", "#1B7F5B", "#8E1B1B", "#5B2C83", "#0E6E78", "#9C5A00", "#23395B", "#2E4A1E",
           "#7A1F5C", "#1F1F1F"]
FONTS = ["Helvetica, Arial, sans-serif", "Arial, sans-serif", "Verdana, sans-serif",
         "Georgia, serif", "'Times New Roman', Times, serif", "Tahoma, sans-serif",
         "'Trebuchet MS', sans-serif", "'Courier New', monospace"]
LOGOS = ["cross", "caduceus", "heart", "circle", "shield", "leaf", "none"]


@dataclass
class Facility:
    name: str
    kind: str
    address: dict
    phone: str
    email: str
    reg_no: str
    accent: str
    font: str
    logo: str
    stamp_color: str
    style: dict = field(default_factory=dict)


def facility(rng, kind=None):
    kind = kind or rng.choice(["large_private", "small_clinic", "government", "pharmacy"])
    city = rng.choice(list(CITIES))
    # Government hospitals are usually named after a place, and many real ones
    # use neighbourhood names, so they draw from the invented prefixes instead.
    if kind != "government" and rng.random() < 0.3:
        base = f"{rng.choice(_FOUNDER)}{rng.choice(['', 'mide', 'ke', 'nna'])}".strip()
    else:
        base = rng.choice(_PREFIX)
    name = f"{base} {rng.choice(KINDS[kind])}"
    slug = "".join(c for c in base.lower() if c.isalpha())[:14]
    return Facility(
        name=name, kind=kind, address=address(rng, city), phone=phone(rng),
        email=f"{rng.choice(['info', 'accounts', 'billing', 'enquiries'])}@{slug}"
              f"{rng.choice(['health', 'hospital', 'clinic', 'med'])}.com.ng",
        reg_no=f"{rng.choice(['RC', 'HEFAMAA/', 'MOH/', 'PCN/'])}{rng.randint(10000, 999999)}",
        accent=rng.choice(ACCENTS), font=rng.choice(FONTS), logo=rng.choice(LOGOS),
        stamp_color=rng.choice(["#1f3fa8", "#5a2a9c", "#b0232a", "#1a1a6e"]),
    )


HMOS = ["Crestcare HMO", "Wellspring Health Plans", "Harbourline HMO", "Everbright Health Ltd",
        "Pillarcare Health", "Keystone Health Maintenance", "Primecover HMO", "Northstar Health Plan"]

CLINICIAN_TITLES = ["MBBS", "MBBS, FWACS", "MBBS, FMCP", "MBBS, FWACP", "MBChB, FMCS",
                    "MBBS, FMCOG", "MBBS, FMCPaed", "MBBS, MWACP"]


def clinician(rng):
    name, _ = person(rng)
    return dict(name=f"Dr. {name}", title=rng.choice(CLINICIAN_TITLES),
                mdcn=f"MDCN/{rng.randint(10000, 99999)}")


# ---------------------------------------------------------------- price list

# (code, description, category, low, high, unit) in naira.
SERVICES = [
    ("CON01", "General Consultation", "Consultation", 5000, 20000, "visit"),
    ("CON02", "Specialist Consultation - Cardiology", "Consultation", 15000, 35000, "visit"),
    ("CON03", "Specialist Consultation - Obstetrics & Gynaecology", "Consultation", 15000, 30000, "visit"),
    ("CON04", "Specialist Consultation - Surgery", "Consultation", 15000, 30000, "visit"),
    ("CON05", "Follow-up Consultation", "Consultation", 3000, 12000, "visit"),
    ("LAB01", "Full Blood Count", "Laboratory", 3000, 8000, "test"),
    ("LAB02", "Malaria Parasite (MP)", "Laboratory", 1500, 4000, "test"),
    ("LAB03", "Lipid Profile", "Laboratory", 8000, 20000, "test"),
    ("LAB04", "HbA1c", "Laboratory", 8000, 18000, "test"),
    ("LAB05", "Electrolytes, Urea & Creatinine", "Laboratory", 7000, 16000, "test"),
    ("LAB06", "Liver Function Test", "Laboratory", 7000, 16000, "test"),
    ("LAB07", "Urinalysis", "Laboratory", 1500, 4000, "test"),
    ("LAB08", "Widal Test", "Laboratory", 2000, 5000, "test"),
    ("LAB09", "Blood Group & Genotype", "Laboratory", 3000, 7000, "test"),
    ("IMG01", "Echocardiogram", "Imaging", 25000, 60000, "study"),
    ("IMG02", "Electrocardiogram (ECG)", "Imaging", 8000, 25000, "study"),
    ("IMG03", "Chest X-Ray", "Imaging", 10000, 30000, "study"),
    ("IMG04", "Abdominal Ultrasound", "Imaging", 15000, 40000, "study"),
    ("IMG05", "Obstetric Ultrasound", "Imaging", 12000, 35000, "study"),
    ("IMG06", "CT Scan - Head", "Imaging", 80000, 200000, "study"),
    ("IMG07", "MRI - Lumbar Spine", "Imaging", 150000, 350000, "study"),
    ("WRD01", "Bed Charge - General Ward", "Room & Bed", 10000, 40000, "day"),
    ("WRD02", "Bed Charge - Private Room", "Room & Bed", 30000, 100000, "day"),
    ("NUR01", "Nursing Care", "Nursing", 5000, 15000, "day"),
    ("NUR02", "Injection / IV Administration", "Nursing", 1000, 5000, "dose"),
    ("NUR03", "Wound Dressing", "Nursing", 2000, 8000, "session"),
    ("PRC01", "Caesarean Section", "Theatre & Procedures", 500000, 1500000, "procedure"),
    ("PRC02", "Appendicectomy", "Theatre & Procedures", 400000, 1200000, "procedure"),
    ("PRC03", "Herniorrhaphy", "Theatre & Procedures", 300000, 900000, "procedure"),
    ("PRC04", "Normal Delivery (SVD)", "Theatre & Procedures", 150000, 400000, "procedure"),
    ("PRC05", "Haemodialysis Session", "Theatre & Procedures", 45000, 90000, "session"),
    ("PRC06", "Theatre Fee", "Theatre & Procedures", 50000, 200000, "procedure"),
    ("PRC07", "Anaesthesia Fee", "Theatre & Procedures", 40000, 150000, "procedure"),
    ("PHY01", "Physiotherapy Session", "Physiotherapy", 8000, 20000, "session"),
    ("PRF01", "Surgeon's Fee", "Professional Fees", 100000, 500000, "procedure"),
    ("PRF02", "Ward Round Fee", "Professional Fees", 5000, 15000, "day"),
]
DRUGS = [
    ("Amlodipine 10mg", "tabs", 30, 3000, 8000), ("Lisinopril 10mg", "tabs", 30, 3500, 9000),
    ("Metformin 500mg", "tabs", 60, 2500, 7000), ("Artemether/Lumefantrine 80/480", "tabs", 6, 2500, 6000),
    ("Paracetamol 500mg", "tabs", 20, 500, 1500), ("Amoxicillin/Clavulanate 625mg", "tabs", 14, 6000, 14000),
    ("Ceftriaxone 1g inj", "vials", 3, 4500, 12000), ("Omeprazole 20mg", "caps", 14, 1500, 4000),
    ("Ferrous Sulphate 200mg", "tabs", 30, 800, 2500), ("Folic Acid 5mg", "tabs", 30, 500, 1500),
    ("Normal Saline 0.9% 500ml", "bags", 4, 1500, 4000), ("Diclofenac 50mg", "tabs", 20, 1000, 3000),
    ("Atorvastatin 20mg", "tabs", 30, 4000, 10000), ("Furosemide 40mg", "tabs", 30, 1500, 4000),
    ("Ciprofloxacin 500mg", "tabs", 10, 2000, 5000), ("Metronidazole 400mg", "tabs", 21, 1000, 3000),
]

# Care packages: what gets billed together, so bills look coherent.
PACKAGES = {
    "cardiology_review": ["CON02", "IMG01", "IMG02", "LAB03", "LAB05"],
    "general_visit": ["CON01", "LAB01", "LAB02", "LAB07"],
    "antenatal": ["CON03", "IMG05", "LAB01", "LAB09", "LAB07"],
    "caesarean": ["CON03", "PRC01", "PRC06", "PRC07", "PRF01", "WRD01", "NUR01", "LAB01", "NUR02"],
    "appendicectomy": ["CON04", "IMG04", "PRC02", "PRC06", "PRC07", "PRF01", "WRD01", "NUR01", "LAB01"],
    "hernia_repair": ["CON04", "PRC03", "PRC06", "PRC07", "PRF01", "WRD01", "NUR01"],
    "delivery": ["CON03", "PRC04", "WRD01", "NUR01", "NUR02", "LAB01"],
    "dialysis": ["CON01", "PRC05", "LAB05", "LAB01"],
    "diabetes_review": ["CON01", "LAB04", "LAB05", "LAB03", "LAB07"],
    "malaria_admission": ["CON01", "LAB02", "LAB01", "LAB08", "WRD01", "NUR01", "NUR02", "PRF02"],
    "back_pain": ["CON04", "IMG07", "PHY01"],
    "head_injury": ["CON01", "IMG06", "WRD01", "NUR01", "PRF02"],
}
SERVICE = {s[0]: s for s in SERVICES}


def price(rng, low, high):
    """A plausible price: rounded to the nearest 500 or 1,000, sometimes odd."""
    p = rng.uniform(low, high)
    step = rng.choice([500, 1000, 1000, 5000]) if p > 20000 else rng.choice([100, 500, 500])
    return max(step, round(p / step) * step)
