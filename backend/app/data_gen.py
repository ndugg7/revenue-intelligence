"""Deterministic synthetic enterprise dataset generator for Veridian Cloud Systems (Fictional SaaS).

Generates ~24 months (2025-01-01 to 2026-12-31, reference as-of date 2026-12-28) of consistent
relational revenue operations data with intentionally planted, measurable operational defects
and four end-to-end demonstration scenarios.
"""

from __future__ import annotations

import math
import random
from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, engine
from app.models import (
    Account,
    ApprovalException,
    AuditLog,
    CampaignEngagement,
    Contact,
    Contract,
    CustomerFeedback,
    ExpansionSignal,
    HiringPlan,
    Lead,
    OperationalRequest,
    Opportunity,
    OpportunityStageHistory,
    QuarterlyForecast,
    Quote,
    Territory,
    User,
)

AS_OF_DATE = date(2026, 12, 28)
START_DATE = date(2025, 1, 1)

RAMP_CURVE = {1: 0.0, 2: 0.15, 3: 0.35, 4: 0.60, 5: 0.80, 6: 1.00}

STAGE_DEFAULT_PROB = {
    "Discovery": 0.10,
    "Qualification": 0.25,
    "Proposal": 0.50,
    "Negotiation": 0.80,
    "Closed Won": 1.00,
    "Closed Lost": 0.00,
}

TERRITORY_SPECS = [
    # code, name, segment, region, manager, target_accts, target_pipe, q_quota, ae_count
    ("TER-NE-ENT", "Northeast Enterprise", "Enterprise", "Northeast", "Rachel Alvarez", 22, 4200000, 3250000, 5),
    ("TER-W-ENT", "West Enterprise", "Enterprise", "West", "David Chen", 22, 4200000, 3300000, 5),
    ("TER-MW-ENT", "Midwest Enterprise", "Enterprise", "Midwest", "Katherine Shaw", 22, 3800000, 2950000, 4),
    ("TER-EMEA-ENT", "EMEA Enterprise", "Enterprise", "EMEA", "Henrik Lindholm", 22, 3800000, 3000000, 4),
    ("TER-MM-N", "Mid-Market North", "Mid-Market", "Northeast", "Jordan Patel", 30, 2400000, 1450000, 5),
    ("TER-MM-W", "Mid-Market West", "Mid-Market", "West", "Tessa Morgan", 30, 2400000, 1500000, 5),
    ("TER-MM-C", "Mid-Market Central", "Mid-Market", "Central", "Omar Farooq", 30, 2400000, 1400000, 4),
    # Scenario 2 overloaded territory: Commercial Central has only 3 AEs (1 ramping -> 2.6 effective)
    ("TER-COM-CEN", "Commercial Central", "Commercial", "Central", "Brenda Kowalski", 38, 1800000, 820000, 3),
    ("TER-COM-E", "Commercial East", "Commercial", "Northeast", "Victor Morales", 38, 1800000, 960000, 5),
    ("TER-COM-W", "Commercial West", "Commercial", "West", "Hannah Lind", 38, 1800000, 980000, 5),
    ("TER-COM-S", "Commercial South", "Commercial", "South", "Derek Holloway", 38, 1800000, 940000, 5),
    ("TER-COM-UK", "Commercial UK", "Commercial", "EMEA", "Sophie Bennett", 38, 1800000, 860000, 4),
]

INDUSTRIES = [
    "Financial Services",
    "Healthcare & Life Sciences",
    "Manufacturing & Logistics",
    "Enterprise Software",
    "Energy & Utilities",
    "Professional Services",
    "Retail & Consumer",
    "Telecommunications",
]

COMPANY_PREFIXES = [
    "Alder", "Bramble", "Calder", "Dover", "Elmswood", "Falkirk", "Granite", "Halcyon",
    "Ironwood", "Juniper", "Kestrel", "Larkspur", "Mariner", "Norwood", "Oakridge",
    "Pinnacle", "Quarry", "Redstone", "Silverline", "Timberline", "Upland", "Vanguard",
    "Westbridge", "Yarrow", "Zenith", "Cobalt", "Summit", "Crestview", "Harbor", "Stratos",
    "Keystone", "Bridger", "Clearwater", "Beacon", "Vantage", "Aurelia", "Sterling", "Canyon",
    "Cascade", "Meridian", "Palisade", "Sequoia", "Verbena", "Waverly", "Solstice", "Monarch",
]

COMPANY_SUFFIXES = [
    "Holdings", "Systems", "Partners", "Industries", "Group", "Technologies", "Capital",
    "Logistics", "Analytics", "Solutions", "Health", "Dynamics", "Corp", "Ventures",
    "Financial", "Labs", "Networks", "Materials", "Energy", "Advisory",
]

FIRST_NAMES = [
    "Avery", "Blake", "Cameron", "Dana", "Elliot", "Fiona", "Gabriel", "Harper", "Isaac",
    "Jocelyn", "Kieran", "Lauren", "Miles", "Nadia", "Owen", "Paige", "Quentin", "Riley",
    "Sienna", "Tristan", "Uma", "Valerie", "Wesley", "Xavier", "Yasmine", "Zachary",
    "Adrian", "Bianca", "Caleb", "Delilah", "Ethan", "Freya", "Gavin", "Hazel", "Ian",
    "Jade", "Kendall", "Liam", "Maya", "Noah", "Olivia", "Parker", "Quinn", "Rowan",
    "Sofia", "Theo", "Vivian", "Wyatt", "Zoe", "Arthur", "Clara", "Daniel", "Evelyn",
]

LAST_NAMES = [
    "Abbott", "Barker", "Caldwell", "Dalton", "Ellis", "Foster", "Gallagher", "Hayes",
    "Ingram", "Jensen", "Keller", "Lawson", "Manning", "Norton", "O'Connor", "Porter",
    "Quigley", "Ramirez", "Sutton", "Thornton", "Underwood", "Vaughn", "Walsh", "Yates",
    "Zimmerman", "Archer", "Benson", "Chambers", "Dixon", "Emerson", "Fletcher", "Graves",
    "Harmon", "Irwin", "Jarvis", "Kimball", "Lambert", "Mercer", "Nash", "Olson",
    "Preston", "Reeves", "Sawyer", "Tanner", "Vance", "Warren", "Young", "Chen", "Patel",
]

DEPARTMENTS = [
    "Credit Research", "Deal Diligence", "Legal & Compliance", "Finance & FP&A",
    "Revenue Operations", "IT & Security", "Corporate Strategy", "Supply Chain Ops",
]

TITLES_BY_ROLE = {
    "Economic Buyer": ["Chief Financial Officer", "Managing Director", "SVP Operations", "Chief Operating Officer", "VP Finance"],
    "Champion": ["VP Strategy", "Director of Revenue Operations", "VP Credit Research", "Head of Analytics", "Director of Commercial Ops"],
    "Technical Evaluator": ["Director of Data Engineering", "VP Information Security", "Enterprise Architect", "Head of IT Systems"],
    "Legal/Procurement": ["General Counsel", "VP Commercial Legal", "Director of Procurement", "Associate General Counsel"],
    "Department Lead": ["VP Portfolio Operations", "Director of Diligence", "Head of Financial Planning", "Director of Compliance"],
    "End User": ["Senior Analyst", "Operations Manager", "Lead Associate", "Business Systems Analyst"],
}

SENIORITY_BY_ROLE = {
    "Economic Buyer": "C-Suite",
    "Champion": "VP",
    "Technical Evaluator": "Director",
    "Legal/Procurement": "VP",
    "Department Lead": "VP",
    "End User": "Manager",
}

QUARTERS = [
    ("2025-Q1", date(2025, 1, 1), date(2025, 3, 31)),
    ("2025-Q2", date(2025, 4, 1), date(2025, 6, 30)),
    ("2025-Q3", date(2025, 7, 1), date(2025, 9, 30)),
    ("2025-Q4", date(2025, 10, 1), date(2025, 12, 31)),
    ("2026-Q1", date(2026, 1, 1), date(2026, 3, 31)),
    ("2026-Q2", date(2026, 4, 1), date(2026, 6, 30)),
    ("2026-Q3", date(2026, 7, 1), date(2026, 9, 30)),
    ("2026-Q4", date(2026, 10, 1), date(2026, 12, 31)),
]


def _quarter_of(d: date) -> str:
    q = (d.month - 1) // 3 + 1
    return f"{d.year}-Q{q}"


def _random_date(rng: random.Random, start: date, end: date) -> date:
    if end <= start:
        return start
    return start + timedelta(days=rng.randint(0, (end - start).days))


def _calc_recognized_ytd(acv_arr: float, start_d: date, as_of: date = AS_OF_DATE) -> float:
    """Strictly pro-rata YTD recognized revenue in calendar year 2026 based on active service days."""
    year_start = date(as_of.year, 1, 1)
    eff_start = max(start_d, year_start)
    if eff_start > as_of:
        return 0.0
    active_days = (as_of - eff_start).days + 1
    return round(acv_arr * (active_days / 365.0), 2)


def seed_database(db: Session, seed: int | None = None, force: bool = False) -> dict[str, int]:
    """Generate the complete deterministic synthetic enterprise dataset into SQLite."""
    seed_val = seed if seed is not None else settings.dataset_seed
    Base.metadata.create_all(bind=engine)

    existing_accounts = db.query(Account).count()
    if existing_accounts > 0 and not force:
        return {"already_seeded": 1, "accounts": existing_accounts}

    if force:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

    rng = random.Random(seed_val)
    np_rng = np.random.default_rng(seed_val)

    # 1. Territories (12)
    territories: list[Territory] = []
    ter_by_code: dict[str, Territory] = {}
    for idx, spec in enumerate(TERRITORY_SPECS, start=1):
        code, name, segment, region, mgr, tgt_accts, tgt_pipe, q_quota, _ae_cnt = spec
        t = Territory(
            id=idx,
            code=code,
            name=name,
            segment=segment,
            region=region,
            manager_name=mgr,
            target_accounts_per_rep=tgt_accts,
            target_pipeline_per_rep=float(tgt_pipe),
            quarterly_quota=float(q_quota),
            is_synthetic=True,
        )
        territories.append(t)
        ter_by_code[code] = t
    db.add_all(territories)
    db.flush()

    # 2. Users (75 total: 54 AEs + 9 Managers + 12 Ops/Finance/Legal/GTM)
    users: list[User] = []
    aes_by_territory: dict[int, list[User]] = {t.id: [] for t in territories}
    uid = 1
    used_emails: set[str] = set()

    def _make_email(first: str, last: str) -> str:
        base = f"{first.lower()}.{last.lower().replace(chr(39), '')}"
        email = f"{base}@veridian-synthetic.example"
        suffix = 2
        while email in used_emails:
            email = f"{base}{suffix}@veridian-synthetic.example"
            suffix += 1
        used_emails.add(email)
        return email

    # 54 Account Executives across territories
    for spec in TERRITORY_SPECS:
        code, _name, segment, _region, mgr, _ta, _tp, q_quota, ae_cnt = spec
        ter = ter_by_code[code]
        per_rep_q = round(q_quota / ae_cnt, 2)
        for rep_i in range(ae_cnt):
            fn = FIRST_NAMES[(uid * 7 + rep_i * 3) % len(FIRST_NAMES)]
            ln = LAST_NAMES[(uid * 11 + rep_i * 5) % len(LAST_NAMES)]
            # Scenario 2: Commercial Central has 1 ramping rep (month 4 -> 0.60) + 2 fully ramped
            if code == "TER-COM-CEN" and rep_i == ae_cnt - 1:
                ramp_m = 4
                hire_d = AS_OF_DATE - timedelta(days=105)
            elif rep_i == ae_cnt - 1 and code in ("TER-NE-ENT", "TER-MM-N", "TER-COM-E"):
                ramp_m = 5
                hire_d = AS_OF_DATE - timedelta(days=135)
            elif rep_i == ae_cnt - 1 and code in ("TER-W-ENT", "TER-COM-UK"):
                ramp_m = 3
                hire_d = AS_OF_DATE - timedelta(days=75)
            else:
                ramp_m = 6
                hire_d = _random_date(rng, date(2023, 2, 1), date(2025, 11, 15))

            rf = RAMP_CURVE[ramp_m]
            u = User(
                id=uid,
                employee_code=f"EMP-{uid:03d}",
                name=f"{fn} {ln}",
                email=_make_email(fn, ln),
                role="AE",
                segment=segment,
                territory_id=ter.id,
                manager_name=mgr,
                hire_date=hire_d,
                ramp_month=ramp_m,
                ramp_factor=rf,
                annual_quota=round(per_rep_q * 4, 2),
                quarterly_quota=per_rep_q,
                status="Onboarding" if ramp_m < 6 else "Active",
                is_synthetic=True,
            )
            users.append(u)
            aes_by_territory[ter.id].append(u)
            uid += 1

    # 9 Sales Managers
    mgr_specs = [
        ("Rachel Alvarez", "Enterprise", "TER-NE-ENT"),
        ("David Chen", "Enterprise", "TER-W-ENT"),
        ("Katherine Shaw", "Enterprise", "TER-MW-ENT"),
        ("Henrik Lindholm", "Enterprise", "TER-EMEA-ENT"),
        ("Jordan Patel", "Mid-Market", "TER-MM-N"),
        ("Tessa Morgan", "Mid-Market", "TER-MM-W"),
        ("Brenda Kowalski", "Commercial", "TER-COM-CEN"),
        ("Victor Morales", "Commercial", "TER-COM-E"),
        ("Derek Holloway", "Commercial", "TER-COM-S"),
    ]
    for m_name, m_seg, m_ter_code in mgr_specs:
        fn, ln = m_name.split(" ", 1)
        users.append(
            User(
                id=uid,
                employee_code=f"EMP-{uid:03d}",
                name=m_name,
                email=_make_email(fn, ln),
                role="Manager",
                segment=m_seg,
                territory_id=ter_by_code[m_ter_code].id,
                manager_name="VP Global Sales",
                hire_date=date(2023, 1, 15),
                ramp_month=6,
                ramp_factor=1.0,
                annual_quota=0.0,
                quarterly_quota=0.0,
                status="Active",
                is_synthetic=True,
            )
        )
        uid += 1

    # 12 Operations / Finance / Legal / GTM users -> total 75 users
    ops_specs = [
        ("Maya Lin", "RevOps"), ("Caleb Brooks", "RevOps"), ("Sonia Gupta", "RevOps"),
        ("Liam O'Donnell", "SalesOps"), ("Hannah Brooks", "SalesOps"),
        ("Natalie Pierce", "DealDesk"), ("Trevor Grant", "DealDesk"),
        ("Arthur Caldwell", "Finance"), ("Diane Foster", "Finance"),
        ("Rebecca Sterling", "Legal"),
        ("Connor Walsh", "GTM"), ("Alina Novak", "GTM"),
    ]
    for o_name, o_role in ops_specs:
        fn, ln = o_name.split(" ", 1)
        users.append(
            User(
                id=uid,
                employee_code=f"EMP-{uid:03d}",
                name=o_name,
                email=_make_email(fn, ln),
                role=o_role,
                segment="Cross-Segment",
                territory_id=None,
                manager_name="VP Revenue Operations",
                hire_date=date(2024, 3, 1),
                ramp_month=6,
                ramp_factor=1.0,
                annual_quota=0.0,
                quarterly_quota=0.0,
                status="Active",
                is_synthetic=True,
            )
        )
        uid += 1

    db.add_all(users)
    db.flush()

    # 3. Accounts (2,000 synthetic accounts)
    # Carefully allocate account counts per territory so Commercial Central is visibly overloaded (180 accounts across 2.6 effective reps = 69.2/rep)
    # while Commercial South (120 / 5 = 24/rep) and Commercial West (130 / 5 = 26/rep) have slack capacity.
    ter_account_targets = {
        "TER-NE-ENT": 115,
        "TER-W-ENT": 115,
        "TER-MW-ENT": 90,
        "TER-EMEA-ENT": 90,
        "TER-MM-N": 175,
        "TER-MM-W": 175,
        "TER-MM-C": 140,
        "TER-COM-CEN": 180,  # Scenario 2: Overloaded (69.2 accounts / effective rep vs 38 policy cap)
        "TER-COM-E": 230,    # 46/rep (moderately high)
        "TER-COM-W": 215,    # 43/rep
        "TER-COM-S": 235,    # Wait - let's make Commercial South and West have slack capacity!
        "TER-COM-UK": 240,
    }
    # Let's refine territory account targets so the total is exactly 2,000 and Commercial South/West clearly have slack (<30/rep)!
    #Wait: 54 AEs total. If total accounts = 2,000 including Prospects + Customers + Churned:
    # Let's set active accounts (Customer + Prospect) explicitly while keeping Churned separate, OR keep total accounts = 2,000 with ~1,350 active and ~650 dormant/nurture/churned, OR balance across territories cleanly:
    ter_account_targets = {
        "TER-NE-ENT": 110,    # 5 reps -> 22/rep
        "TER-W-ENT": 105,     # 5 reps -> 21/rep
        "TER-MW-ENT": 88,     # 4 reps -> 22/rep
        "TER-EMEA-ENT": 87,   # 4 reps -> 21.8/rep
        "TER-MM-N": 165,      # 5 reps -> 33/rep
        "TER-MM-W": 160,      # 5 reps -> 32/rep
        "TER-MM-C": 135,      # 4 reps -> 33.8/rep
        "TER-COM-CEN": 182,   # 3 reps (2.6 eff) -> 70.0/eff rep (184% of 38 policy threshold!)
        "TER-COM-E": 175,     # 5 reps (4.8 eff) -> 36.5/eff rep (healthy)
        "TER-COM-W": 135,     # 5 reps -> 27.0/rep (slack capacity!)
        "TER-COM-S": 128,     # 5 reps -> 25.6/rep (slack capacity!)
        "TER-COM-UK": 130,    # 4 reps (3.35 eff) -> 38.8/eff rep
    }
    # Total of above = 1,600 active/core accounts, plus 400 Churned/Nurture/Duplicate accounts distributed -> 2,000 accounts total!
    # Wait: let's keep active = Customer + Prospect cleanly matching those targets, and add 400 Churned/Inactive accounts across territories so total = 2,000!
    accounts: list[Account] = []
    acc_by_code: dict[str, Account] = {}
    aid = 1

    # First reserve anchor accounts at exact IDs:
    # ACC-0014: Northstar Capital Group (Scenario 4 — Enterprise Account Expansion)
    # ACC-0042: Apex Meridian Logistics (Scenario 3 — Incorrect Commercial Booking)
    def _build_account(
        acc_id: int,
        ter: Territory,
        status: str,
        name: str | None = None,
        industry: str | None = None,
        emp_cnt: int | None = None,
        rev_usd: float | None = None,
        icp_tier: str | None = None,
        current_arr: float | None = None,
        seats_p: int | None = None,
        seats_a: int | None = None,
        nps: int | None = None,
    ) -> Account:
        reps = aes_by_territory[ter.id]
        owner = reps[(acc_id - 1) % len(reps)]
        if name is None:
            p1 = COMPANY_PREFIXES[(acc_id * 13 + ter.id * 5) % len(COMPANY_PREFIXES)]
            p2 = COMPANY_SUFFIXES[(acc_id * 7 + ter.id * 3) % len(COMPANY_SUFFIXES)]
            name = f"{p1} {p2} {acc_id:04d}" if acc_id > 80 else f"{p1} {p2}"
            # Ensure uniqueness cleanly
            if acc_id > 50 and acc_id not in (14, 42):
                name = f"{p1} {p2} ({ter.region[:2].upper()}-{acc_id % 97:02d})"
        domain = name.lower().replace(" ", "").replace("(", "").replace(")", "").replace("-", "").replace("&", "")[:24] + ".synthetic.example"
        ind = industry or INDUSTRIES[rng.randrange(len(INDUSTRIES))]
        if emp_cnt is None:
            if ter.segment == "Enterprise":
                emp_cnt = rng.randint(1500, 18000)
                rev_usd = float(emp_cnt * rng.randint(220000, 420000))
            elif ter.segment == "Mid-Market":
                emp_cnt = rng.randint(350, 1499)
                rev_usd = float(emp_cnt * rng.randint(160000, 290000))
            else:
                emp_cnt = rng.randint(60, 349)
                rev_usd = float(emp_cnt * rng.randint(120000, 230000))
        else:
            rev_usd = rev_usd or float(emp_cnt * 300000)

        tier = icp_tier or (
            "Tier 1" if (ind in ("Financial Services", "Enterprise Software", "Healthcare & Life Sciences") and ter.segment == "Enterprise")
            else rng.choices(["Tier 1", "Tier 2", "Tier 3"], weights=[0.28, 0.47, 0.25])[0]
        )

        if status == "Customer":
            if current_arr is None:
                if ter.segment == "Enterprise":
                    current_arr = float(rng.randrange(110000, 420000, 5000))
                elif ter.segment == "Mid-Market":
                    current_arr = float(rng.randrange(45000, 145000, 2500))
                else:
                    current_arr = float(rng.randrange(18000, 68000, 1000))
            if seats_p is None:
                seats_p = max(10, int(current_arr / 2800))
            if seats_a is None:
                seats_a = min(seats_p, max(4, int(seats_p * rng.uniform(0.55, 0.96))))
            if nps is None:
                nps = rng.randint(5, 10)
        else:
            current_arr = current_arr if current_arr is not None else 0.0
            seats_p = seats_p if seats_p is not None else 0
            seats_a = seats_a if seats_a is not None else 0
            nps = None

        created_d = _random_date(rng, date(2024, 1, 10), date(2026, 10, 15))
        last_act = _random_date(rng, max(created_d, date(2026, 6, 1)), AS_OF_DATE)

        return Account(
            id=acc_id,
            account_code=f"ACC-{acc_id:04d}",
            name=name,
            domain=domain,
            industry=ind,
            segment=ter.segment,
            employee_count=emp_cnt,
            annual_revenue_usd=round(rev_usd, 2),
            territory_id=ter.id,
            owner_id=owner.id,
            secondary_owner_id=None,
            status=status,
            icp_tier=tier,
            current_arr=current_arr,
            seats_purchased=seats_p,
            seats_active=seats_a,
            nps_score=nps,
            duplicate_of_id=None,
            missing_fields_flag=False,
            missing_fields_detail=None,
            last_activity_date=last_act,
            created_date=created_d,
            is_synthetic=True,
        )

    # Build territory queue for the 1,600 active accounts + 400 churned/inactive
    ter_list_for_accounts: list[tuple[Territory, str]] = []
    for code, count in ter_account_targets.items():
        ter = ter_by_code[code]
        cust_n = int(count * 0.36)
        prosp_n = count - cust_n
        for _ in range(cust_n):
            ter_list_for_accounts.append((ter, "Customer"))
        for _ in range(prosp_n):
            ter_list_for_accounts.append((ter, "Prospect"))

    # Add 400 Churned accounts distributed proportionally
    for i in range(400):
        ter = territories[i % len(territories)]
        ter_list_for_accounts.append((ter, "Churned"))

    # Shuffle active portion gently while reserving exact slots 14 and 42
    active_part = ter_list_for_accounts[:1600]
    churned_part = ter_list_for_accounts[1600:]
    rng.shuffle(active_part)
    combined_slots = active_part + churned_part

    for idx in range(1, 2001):
        if idx == 14:
            # Anchor Scenario 4: Northstar Capital Group
            acc = _build_account(
                14,
                ter_by_code["TER-NE-ENT"],
                "Customer",
                name="Northstar Capital Group",
                industry="Financial Services",
                emp_cnt=4200,
                rev_usd=1450000000.0,
                icp_tier="Tier 1",
                current_arr=185000.0,
                seats_p=50,
                seats_a=46,
                nps=9,
            )
            acc.last_activity_date = date(2026, 12, 20)
            acc.created_date = date(2025, 2, 10)
        elif idx == 42:
            # Anchor Scenario 3: Apex Meridian Logistics
            acc = _build_account(
                42,
                ter_by_code["TER-COM-CEN"],
                "Customer",
                name="Apex Meridian Logistics",
                industry="Manufacturing & Logistics",
                emp_cnt=680,
                rev_usd=185000000.0,
                icp_tier="Tier 1",
                current_arr=96000.0,
                seats_p=80,
                seats_a=71,
                nps=8,
            )
            acc.last_activity_date = date(2026, 12, 22)
            acc.created_date = date(2025, 4, 18)
        else:
            ter, st = combined_slots[idx - 1]
            acc = _build_account(idx, ter, st)

        accounts.append(acc)
        acc_by_code[acc.account_code] = acc

    # Plant intentional CRM data-quality defects on accounts:
    # (a) 28 duplicate accounts (pointing duplicate_of_id to earlier active account with similar name)
    for d_i in range(28):
        dup_acc = accounts[1650 + d_i]
        orig_acc = accounts[50 + d_i * 3]
        dup_acc.name = f"{orig_acc.name} Inc."
        dup_acc.domain = orig_acc.domain
        dup_acc.territory_id = orig_acc.territory_id
        dup_acc.duplicate_of_id = orig_acc.id
        dup_acc.status = "Prospect"

    # (b) 36 conflicting ownership assignments (secondary_owner_id set to a rep in another territory/rep)
    # Include 10 inside Northeast Enterprise for Scenario 1 hygiene attribution
    ne_accounts = [a for a in accounts if a.territory_id == ter_by_code["TER-NE-ENT"].id and a.id != 14 and a.status != "Churned"]
    other_active = [a for a in accounts if a.territory_id != ter_by_code["TER-NE-ENT"].id and a.id != 42 and a.status != "Churned"]
    conflict_targets = ne_accounts[:10] + other_active[:26]
    for c_idx, acc in enumerate(conflict_targets):
        alt_ter = territories[(acc.territory_id) % len(territories)]
        acc.secondary_owner_id = aes_by_territory[alt_ter.id][c_idx % len(aes_by_territory[alt_ter.id])].id

    # (c) 64 accounts with missing critical CRM fields (industry/employee_count/domain incomplete flag)
    missing_targets = ne_accounts[10:22] + other_active[26:78]
    missing_reasons = [
        "Missing Billing Contact & Industry Sub-Vertical",
        "Missing Employee Band & Annual Revenue Verification",
        "Unverified Corporate Domain & Parent Hierarchy",
        "Missing Territory Segment Lock & Renewal Owner",
    ]
    for m_idx, acc in enumerate(missing_targets):
        acc.missing_fields_flag = True
        acc.missing_fields_detail = missing_reasons[m_idx % len(missing_reasons)]

    db.add_all(accounts)
    db.flush()

    # 4. Contacts (8,000 contacts — 4 per account on average, plus custom 6-person buying committee for ACC-0014)
    contacts: list[Contact] = []
    cid = 1
    contacts_by_account: dict[int, list[Contact]] = {}

    northstar_committee = [
        ("Claire Donovan", "Managing Director", "Executive Leadership", "Economic Buyer", "C-Suite", 84, date(2026, 12, 18)),
        ("Elena Rostova", "VP Credit Research", "Credit Research", "Champion", "VP", 94, date(2026, 12, 22)),
        ("Marcus Vance", "VP Portfolio Operations", "Deal Diligence", "Department Lead", "VP", 78, date(2026, 12, 18)),
        ("Devon Park", "Director of Data Engineering", "IT & Security", "Technical Evaluator", "Director", 81, date(2026, 12, 15)),
        ("Priya Nair", "General Counsel", "Legal & Compliance", "Legal/Procurement", "C-Suite", 18, date(2026, 6, 10)),
        ("Julian Brooks", "Senior Investment Analyst", "Deal Diligence", "End User", "Manager", 72, date(2026, 12, 12)),
    ]

    roles_cycle = ["Economic Buyer", "Champion", "Technical Evaluator", "Department Lead", "Legal/Procurement", "End User"]
    for acc in accounts:
        contacts_by_account[acc.id] = []
        if acc.id == 14:
            for c_name, title, dept, brole, sen, eng, last_e in northstar_committee:
                c = Contact(
                    id=cid,
                    contact_code=f"CON-{cid:05d}",
                    account_id=acc.id,
                    name=c_name,
                    email=f"{c_name.lower().replace(' ', '.')}@{acc.domain}",
                    title=title,
                    department=dept,
                    buying_role=brole,
                    seniority=sen,
                    engagement_score=eng,
                    last_engaged_date=last_e,
                    is_synthetic=True,
                )
                contacts.append(c)
                contacts_by_account[acc.id].append(c)
                cid += 1
            continue

        n_contacts = 4 if acc.id != 15 else 2  # keep exact 8,000 total!
        for j in range(n_contacts):
            brole = roles_cycle[(acc.id + j) % len(roles_cycle)]
            fn = FIRST_NAMES[(cid * 5 + j * 11) % len(FIRST_NAMES)]
            ln = LAST_NAMES[(cid * 13 + j * 7) % len(LAST_NAMES)]
            title = TITLES_BY_ROLE[brole][(cid + j) % len(TITLES_BY_ROLE[brole])]
            dept = DEPARTMENTS[(acc.id + j) % len(DEPARTMENTS)]
            eng = rng.randint(12, 95) if acc.status != "Churned" else rng.randint(0, 25)
            last_e = _random_date(rng, date(2026, 4, 1), AS_OF_DATE) if eng > 20 else None
            c = Contact(
                id=cid,
                contact_code=f"CON-{cid:05d}",
                account_id=acc.id,
                name=f"{fn} {ln}",
                email=f"{fn.lower()}.{ln.lower().replace(chr(39), '')}{j}@{acc.domain}",
                title=title,
                department=dept,
                buying_role=brole,
                seniority=SENIORITY_BY_ROLE[brole],
                engagement_score=eng,
                last_engaged_date=last_e,
                is_synthetic=True,
            )
            contacts.append(c)
            contacts_by_account[acc.id].append(c)
            cid += 1

    db.bulk_save_objects(contacts)
    db.flush()

    # 5. Opportunities (5,000 opportunities across 2025-Q1 .. 2026-Q4 + open 2027-Q1 pipeline)
    # Plus OpportunityStageHistory
    opportunities: list[Opportunity] = []
    stage_histories: list[OpportunityStageHistory] = []
    active_accounts_by_ter: dict[int, list[Account]] = {t.id: [] for t in territories}
    for acc in accounts:
        if acc.status in ("Customer", "Prospect") and acc.duplicate_of_id is None:
            active_accounts_by_ter[acc.territory_id].append(acc)

    ne_ent_id = ter_by_code["TER-NE-ENT"].id
    com_cen_id = ter_by_code["TER-COM-CEN"].id

    # Distribute ~4,150 closed opps across 8 quarters (2025-Q1..2026-Q4) and ~850 open opps (2026-Q4 late + 2027-Q1/Q2)
    opp_id = 1
    sh_id = 1

    def _add_stage_history(oid: int, created_d: date, close_d: date, final_stage: str, days_in_final: int):
        nonlocal sh_id
        ordered = ["Discovery", "Qualification", "Proposal", "Negotiation"]
        if final_stage in ("Closed Won", "Closed Lost"):
            reached = ordered if final_stage == "Closed Won" else ordered[: rng.randint(2, 4)]
        else:
            idx_st = ordered.index(final_stage)
            reached = ordered[: idx_st + 1]

        cur_d = created_d
        total_span = max(len(reached) * 5, (close_d - created_d).days)
        for s_idx, st in enumerate(reached):
            is_last_open = (final_stage not in ("Closed Won", "Closed Lost")) and (s_idx == len(reached) - 1)
            if is_last_open:
                d_in = days_in_final
                ex_d = None
            else:
                share = max(4, int(total_span / max(1, len(reached))))
                d_in = min(share, max(3, (close_d - cur_d).days))
                ex_d = cur_d + timedelta(days=d_in)
            stage_histories.append(
                OpportunityStageHistory(
                    id=sh_id,
                    opportunity_id=oid,
                    stage=st,
                    entered_date=cur_d,
                    exited_date=ex_d,
                    days_in_stage=d_in,
                    is_synthetic=True,
                )
            )
            sh_id += 1
            if ex_d:
                cur_d = ex_d

    # Create 4,150 historical closed opportunities across 2025-Q1 .. 2026-Q4
    # Calibrated so win rates, ARR bands, and territory trends are deeply realistic:
    # - Northeast Enterprise: healthy win rate (~31%) in 2025-Q1..2026-Q2, drops to ~20% in 2026-Q3 & 2026-Q4 (Scenario 1!)
    # - Commercial Central: slightly lower win rate (~22%) due to territory overload vs ~30% in Commercial South/West (Scenario 2!)
    for q_idx, (q_label, q_start, q_end) in enumerate(QUARTERS):
        effective_q_end = min(q_end, AS_OF_DATE)
        n_q_opps = 480 + q_idx * 11  # growing business: 480 in 2025-Q1 up to ~557 in 2026-Q4 -> sum = 4,148
        for _ in range(n_q_opps):
            if opp_id == 1042:
                opp_id += 1  # reserve exact ID 1042 for Scenario 3 anchor!

            ter = territories[rng.randrange(len(territories))]
            pool = active_accounts_by_ter[ter.id]
            acc = pool[rng.randrange(len(pool))]
            owner = aes_by_territory[ter.id][rng.randrange(len(aes_by_territory[ter.id]))]

            # Win probability by territory & quarter
            base_wr = 0.31 if ter.segment == "Enterprise" else (0.29 if ter.segment == "Mid-Market" else 0.28)
            if ter.id == ne_ent_id and q_label in ("2026-Q3", "2026-Q4"):
                base_wr = 0.11  # Scenario 1 measurable conversion deterioration!
            elif ter.id == com_cen_id and q_idx >= 4:
                base_wr = 0.195  # Scenario 2 overload drag!
            elif ter.code in ("TER-COM-S", "TER-COM-W"):
                base_wr = 0.325

            opp_type = rng.choices(["New Business", "Expansion", "Renewal"], weights=[0.55, 0.25, 0.20])[0]
            if opp_type == "Renewal":
                win_prob = 0.52 if (ter.id == ne_ent_id and q_label in ("2026-Q3", "2026-Q4")) else min(0.88, base_wr + 0.56)
            elif opp_type == "Expansion":
                win_prob = 0.18 if (ter.id == ne_ent_id and q_label in ("2026-Q3", "2026-Q4")) else min(0.55, base_wr + 0.14)
            else:
                win_prob = base_wr

            is_won = rng.random() < win_prob
            stage = "Closed Won" if is_won else "Closed Lost"

            # ACV ARR by segment & opp_type
            if ter.segment == "Enterprise":
                acv = float(rng.randrange(95000, 340000, 5000))
                cycle_days = rng.randint(52, 118)
                term_m = rng.choice([12, 24, 36])
            elif ter.segment == "Mid-Market":
                acv = float(rng.randrange(36000, 118000, 2000))
                cycle_days = rng.randint(32, 78)
                term_m = rng.choice([12, 12, 24])
            else:
                acv = float(rng.randrange(16000, 56000, 1000))
                cycle_days = rng.randint(18, 52)
                term_m = rng.choice([12, 12, 24])

            if opp_type == "Expansion":
                acv = round(acv * 0.58, -2)
            elif opp_type == "Renewal":
                acv = round(acv * 0.85, -2)

            if ter.id == ne_ent_id and q_label in ("2026-Q3", "2026-Q4"):
                cycle_days = int(cycle_days * 1.38)  # aging sales cycle in Northeast!

            close_d = _random_date(rng, q_start, effective_q_end)
            created_d = close_d - timedelta(days=cycle_days)
            stage_ent_d = close_d - timedelta(days=rng.randint(5, 22))
            tcv = round(acv * (term_m / 12.0), 2)
            rec_ytd = _calc_recognized_ytd(acv, close_d) if is_won else 0.0

            o = Opportunity(
                id=opp_id,
                opp_code=f"OPP-{opp_id:04d}",
                account_id=acc.id,
                owner_id=owner.id,
                territory_id=ter.id,
                name=f"{acc.name} — {opp_type}",
                opp_type=opp_type,
                stage=stage,
                forecast_category="Closed",
                acv_arr=acv,
                term_months=term_m,
                tcv_bookings=tcv,
                recognized_revenue_ytd=rec_ytd,
                stage_probability=1.0 if is_won else 0.0,
                created_date=created_d,
                close_date=close_d,
                stage_entered_date=stage_ent_d,
                days_in_current_stage=(close_d - stage_ent_d).days,
                next_step="Closed & Handed Off" if is_won else "Closed Lost — Post-Mortem Logged",
                has_economic_buyer=True,
                is_stalled=False,
                close_quarter=q_label,
                is_synthetic=True,
            )
            opportunities.append(o)
            _add_stage_history(opp_id, created_d, close_d, stage, o.days_in_current_stage)
            opp_id += 1

    # Add Scenario 3 Anchor Opportunity: OPP-1042 (Apex Meridian Logistics)
    apex_acc = acc_by_code["ACC-0042"]
    apex_owner = aes_by_territory[com_cen_id][0]
    opp_1042 = Opportunity(
        id=1042,
        opp_code="OPP-1042",
        account_id=apex_acc.id,
        owner_id=apex_owner.id,
        territory_id=com_cen_id,
        name="Apex Meridian Logistics — Commercial Multi-Year Expansion",
        opp_type="Expansion",
        stage="Negotiation",
        forecast_category="Commit",
        acv_arr=162000.0,       # Planted $18,000 mismatch vs QTE-1042 ($144,000)!
        term_months=24,
        tcv_bookings=324000.0,  # 162,000 * 24/12
        recognized_revenue_ytd=0.0,
        stage_probability=0.80,
        created_date=date(2026, 10, 4),
        close_date=date(2026, 12, 31),
        stage_entered_date=date(2026, 12, 5),
        days_in_current_stage=23,
        next_step="Resolve Deal Desk pricing, billing date, and legal termination exceptions",
        has_economic_buyer=True,
        is_stalled=False,
        close_quarter="2026-Q4",
        is_synthetic=True,
    )
    opportunities.append(opp_1042)
    _add_stage_history(1042, opp_1042.created_date, date(2026, 12, 28), "Negotiation", 23)

    # Create remaining open pipeline opportunities up to 5,000 total (~851 open opps)
    open_stages = ["Discovery", "Qualification", "Proposal", "Negotiation"]
    ne_open_created = 0
    while len(opportunities) < 5000:
        if opp_id == 1042:
            opp_id += 1
        # Give Northeast Enterprise slightly more open late-stage stalled opps for Scenario 1 clarity
        if ne_open_created < 92:
            ter = ter_by_code["TER-NE-ENT"]
            ne_open_created += 1
        else:
            ter = territories[rng.randrange(len(territories))]

        pool = active_accounts_by_ter[ter.id]
        acc = pool[rng.randrange(len(pool))]
        owner = aes_by_territory[ter.id][rng.randrange(len(aes_by_territory[ter.id]))]
        opp_type = rng.choices(["New Business", "Expansion", "Renewal"], weights=[0.58, 0.27, 0.15])[0]

        if ter.id == ne_ent_id and ne_open_created <= 34:
            # Planted Scenario 1 stalled / overdue / hygiene-defective late-stage pipeline in Northeast Enterprise
            stage = "Negotiation" if ne_open_created <= 16 else "Proposal"
            acv = float(rng.randrange(135000, 310000, 5000))
            term_m = rng.choice([12, 24])
            days_in_st = rng.randint(48, 86)  # Stalled >45 days!
            stage_ent_d = AS_OF_DATE - timedelta(days=days_in_st)
            created_d = stage_ent_d - timedelta(days=rng.randint(25, 55))
            # 16 of these have past-due close dates or missing hygiene fields
            if ne_open_created <= 16:
                close_d = AS_OF_DATE - timedelta(days=rng.randint(5, 28))  # Past-due close date!
                next_step = None
                has_eb = False
                fcat = "Commit" if stage == "Negotiation" else "Best Case"
            else:
                close_d = AS_OF_DATE + timedelta(days=rng.randint(3, 55))
                next_step = "Pending technical security review follow-up"
                has_eb = ne_open_created % 2 == 0
                fcat = "Commit" if stage == "Negotiation" else "Best Case"
            is_stalled = True
        else:
            stage = rng.choices(open_stages, weights=[0.28, 0.30, 0.24, 0.18])[0]
            if ter.segment == "Enterprise":
                acv = float(rng.randrange(105000, 330000, 5000))
                term_m = rng.choice([12, 24, 36])
            elif ter.segment == "Mid-Market":
                acv = float(rng.randrange(38000, 120000, 2000))
                term_m = rng.choice([12, 24])
            else:
                acv = float(rng.randrange(18000, 58000, 1000))
                term_m = rng.choice([12, 12, 24])

            days_in_st = rng.randint(5, 36)
            if rng.random() < 0.09:
                days_in_st = rng.randint(46, 74)
            is_stalled = days_in_st > 45
            stage_ent_d = AS_OF_DATE - timedelta(days=days_in_st)
            created_d = stage_ent_d - timedelta(days=rng.randint(10, 45))
            close_d = AS_OF_DATE + timedelta(days=rng.randint(2, 110))
            if rng.random() < 0.04:
                close_d = AS_OF_DATE - timedelta(days=rng.randint(3, 20))  # occasional past-due in other territories
            next_step = None if rng.random() < 0.08 else "Executive alignment call scheduled"
            has_eb = rng.random() > 0.12
            fcat = (
                "Commit" if stage == "Negotiation"
                else ("Best Case" if stage == "Proposal" else "Pipeline")
            )

        tcv = round(acv * (term_m / 12.0), 2)
        o = Opportunity(
            id=opp_id,
            opp_code=f"OPP-{opp_id:04d}",
            account_id=acc.id,
            owner_id=owner.id,
            territory_id=ter.id,
            name=f"{acc.name} — {opp_type}",
            opp_type=opp_type,
            stage=stage,
            forecast_category=fcat,
            acv_arr=acv,
            term_months=term_m,
            tcv_bookings=tcv,
            recognized_revenue_ytd=0.0,
            stage_probability=STAGE_DEFAULT_PROB[stage],
            created_date=created_d,
            close_date=close_d,
            stage_entered_date=stage_ent_d,
            days_in_current_stage=days_in_st,
            next_step=next_step,
            has_economic_buyer=has_eb,
            is_stalled=is_stalled,
            close_quarter=_quarter_of(close_d),
            is_synthetic=True,
        )
        opportunities.append(o)
        _add_stage_history(opp_id, created_d, max(close_d, AS_OF_DATE), stage, days_in_st)
        opp_id += 1

    db.bulk_save_objects(opportunities)
    db.bulk_save_objects(stage_histories)
    db.flush()

    # 6. Quarterly Forecasts (8 quarters × 12 territories = 96 records)
    # CRITICAL: actual_bookings_arr, actual_tcv_bookings, actual_new_arr, actual_expansion_arr, actual_renewal_arr
    # are computed DIRECTLY from Closed Won opportunities so aggregates reconcile to the exact cent!
    won_by_q_ter: dict[tuple[str, int], dict[str, float]] = {}
    for o in opportunities:
        if o.stage == "Closed Won" and o.close_quarter in {q[0] for q in QUARTERS}:
            key = (o.close_quarter, o.territory_id)
            if key not in won_by_q_ter:
                won_by_q_ter[key] = {"arr": 0.0, "tcv": 0.0, "new": 0.0, "exp": 0.0, "ren": 0.0}
            won_by_q_ter[key]["arr"] += o.acv_arr
            won_by_q_ter[key]["tcv"] += o.tcv_bookings
            if o.opp_type == "New Business":
                won_by_q_ter[key]["new"] += o.acv_arr
            elif o.opp_type == "Expansion":
                won_by_q_ter[key]["exp"] += o.acv_arr
            else:
                won_by_q_ter[key]["ren"] += o.acv_arr

    q_forecasts: list[QuarterlyForecast] = []
    qfid = 1
    for q_idx, (q_label, _qs, _qe) in enumerate(QUARTERS):
        for ter in territories:
            agg = won_by_q_ter.get((q_label, ter.id), {"arr": 0.0, "tcv": 0.0, "new": 0.0, "exp": 0.0, "ren": 0.0})
            actual_arr = round(agg["arr"], 2)
            # Territory quarterly quota scales modestly with company growth over 8 quarters
            growth_factor = 0.84 + q_idx * 0.03
            quota_val = round(ter.quarterly_quota * growth_factor, 2)

            # Submitted forecast vs actual:
            # Healthy territories have realistic ±4%–9% error.
            # Scenario 1: Northeast Enterprise deteriorates in 2026-Q3 (+24.5%) and 2026-Q4 (+28.2%)!
            if ter.id == ne_ent_id and q_label == "2026-Q3":
                submitted = round(actual_arr * 1.245, 2)
                weighted_f = round(actual_arr * 1.29, 2)
            elif ter.id == ne_ent_id and q_label == "2026-Q4":
                submitted = round(actual_arr * 1.282, 2)
                weighted_f = round(actual_arr * 1.33, 2)
            else:
                noise = rng.uniform(-0.075, 0.085)
                submitted = round(actual_arr * (1.0 + noise), 2)
                weighted_f = round(actual_arr * (1.0 + noise * 0.9 + rng.uniform(-0.03, 0.04)), 2)

            q_forecasts.append(
                QuarterlyForecast(
                    id=qfid,
                    quarter=q_label,
                    territory_id=ter.id,
                    quota_arr=quota_val,
                    submitted_forecast_arr=submitted,
                    weighted_pipeline_forecast_arr=weighted_f,
                    actual_bookings_arr=actual_arr,
                    actual_tcv_bookings=round(agg["tcv"], 2),
                    actual_new_arr=round(agg["new"], 2),
                    actual_expansion_arr=round(agg["exp"], 2),
                    actual_renewal_arr=round(agg["ren"], 2),
                    is_synthetic=True,
                )
            )
            qfid += 1
    db.add_all(q_forecasts)
    db.flush()

    # 7. Leads (1,500 leads with deterministic routing rules and planted misrouting/SLA breaches)
    leads: list[Lead] = []
    lead_sources = ["Inbound Demo", "Executive Event", "Outbound SDR", "Partner", "Content Download"]
    for lid in range(1, 1501):
        exp_ter = territories[rng.randrange(len(territories))]
        # Higher misrouting & SLA breach concentration in Commercial Central (Scenario 2)
        if exp_ter.id == com_cen_id:
            misroute_prob = 0.24
            sla_breach_prob = 0.44
        else:
            misroute_prob = 0.055
            sla_breach_prob = 0.11

        is_misrouted = rng.random() < misroute_prob
        if is_misrouted:
            if rng.random() < 0.35:
                asgn_ter = None
                asgn_owner = None
                reason = "Unassigned — Territory capacity cap reached / fallback queue stalled"
                rule = "FALLBACK-UNASSIGNED"
            else:
                wrong_ter = territories[(exp_ter.id + rng.randint(1, 3)) % len(territories)]
                asgn_ter = wrong_ter
                asgn_owner = aes_by_territory[wrong_ter.id][lid % len(aes_by_territory[wrong_ter.id])]
                reason = f"Routed to {wrong_ter.name} instead of {exp_ter.name} (outdated ZIP/segment lookup)"
                rule = f"RULE-{wrong_ter.code}-LEGACY"
        else:
            asgn_ter = exp_ter
            asgn_owner = aes_by_territory[exp_ter.id][lid % len(aes_by_territory[exp_ter.id])]
            reason = None
            rule = f"RULE-{exp_ter.code}-GEO-SEG"

        sla_target = 4.0 if exp_ter.segment == "Commercial" else 8.0
        if rng.random() < sla_breach_prob or is_misrouted:
            resp_hrs = round(sla_target + rng.uniform(2.5, 28.0), 1)
            sla_breached = True
        else:
            resp_hrs = round(rng.uniform(0.4, sla_target - 0.3), 1)
            sla_breached = False

        fn = FIRST_NAMES[(lid * 3) % len(FIRST_NAMES)]
        ln = LAST_NAMES[(lid * 9) % len(LAST_NAMES)]
        comp = f"{COMPANY_PREFIXES[lid % len(COMPANY_PREFIXES)]} {COMPANY_SUFFIXES[(lid * 5) % len(COMPANY_SUFFIXES)]} L{lid:03d}"
        created_dt = datetime.combine(_random_date(rng, date(2026, 7, 1), AS_OF_DATE), datetime.min.time()) + timedelta(hours=rng.randint(8, 17))
        leads.append(
            Lead(
                id=lid,
                lead_code=f"LED-{lid:04d}",
                company_name=comp,
                contact_name=f"{fn} {ln}",
                email=f"{fn.lower()}.{ln.lower().replace(chr(39), '')}@lead{lid}.synthetic.example",
                source=lead_sources[lid % len(lead_sources)],
                segment=exp_ter.segment,
                region=exp_ter.region,
                expected_territory_id=exp_ter.id,
                assigned_territory_id=asgn_ter.id if asgn_ter else None,
                assigned_owner_id=asgn_owner.id if asgn_owner else None,
                routing_rule_applied=rule,
                is_misrouted=is_misrouted,
                routing_issue_reason=reason,
                created_at=created_dt,
                first_response_hours=resp_hrs,
                sla_target_hours=sla_target,
                sla_breached=sla_breached,
                status=rng.choices(["New", "Working", "Qualified", "Converted", "Disqualified"], weights=[0.18, 0.28, 0.24, 0.18, 0.12])[0],
                is_synthetic=True,
            )
        )
    db.bulk_save_objects(leads)
    db.flush()

    # 8. Quotes (1,000), Contracts (800), Approval Exceptions (400)
    # Include exact Scenario 3 anchor: QTE-1042 & CTR-1042 on OPP-1042 (Apex Meridian Logistics)
    quotes: list[Quote] = []
    contracts: list[Contract] = []
    exceptions: list[ApprovalException] = []

    won_opps = [o for o in opportunities if o.stage == "Closed Won"]
    late_open_opps = [o for o in opportunities if o.stage in ("Negotiation", "Proposal") and o.id != 1042]

    # Reserve exact Scenario 3 quote/contract/exceptions first
    q_1042 = Quote(
        id=1042,
        quote_code="QTE-1042",
        opportunity_id=1042,
        account_id=apex_acc.id,
        list_price_arr=200000.0,
        discount_pct=28.0,
        net_arr=144000.0,       # 200,000 * (1 - 0.28) = 144,000 (differs from OPP-1042 $162,000!)
        term_months=24,
        tcv_amount=288000.0,
        seats=120,
        payment_terms="Net 60",
        proposed_start_date=date(2027, 1, 1),
        proposed_billing_start_date=date(2027, 1, 1),
        non_standard_terms="30-day termination for convenience clause requested by buyer",
        status="Pending Approval",
        created_date=date(2026, 12, 12),
        is_synthetic=True,
    )
    c_1042 = Contract(
        id=1042,
        contract_code="CTR-1042",
        account_id=apex_acc.id,
        opportunity_id=1042,
        quote_id=1042,
        contract_arr=144000.0,
        term_months=24,
        tcv_amount=288000.0,
        start_date=date(2027, 1, 1),
        end_date=date(2028, 12, 31),
        billing_start_date=date(2027, 1, 16),  # 15 days after start_date -> violates POL-Q2C-004!
        renewal_date=date(2028, 12, 31),
        seats_licensed=120,
        seats_utilized=0,
        payment_terms="Net 60",
        termination_clause="30-Day Convenience",
        booking_status="Blocked",
        is_synthetic=True,
    )
    quotes.append(q_1042)
    contracts.append(c_1042)

    exc_id = 1
    scenario3_exceptions = [
        ("Discount Threshold", "POL-DISC-002", "Critical", "Finance",
         "Commercial discount of 28.0% exceeds 20.0% policy threshold and 25.0% VP Sales cap; Finance Director approval required."),
        ("ARR Mismatch", "POL-Q2C-001", "High", "Deal Desk",
         "CRM Opportunity OPP-1042 reports $162,000 ARR while signed Quote QTE-1042 and Contract CTR-1042 state $144,000 ARR ($18,000 variance from seat count change 150 -> 120)."),
        ("Billing Date Mismatch", "POL-Q2C-004", "High", "Finance",
         "Contract billing start date (2027-01-16) lags contract start date (2027-01-01) by 15 days, exceeding the 5-day policy tolerance without Finance revenue-recognition sign-off."),
        ("Non-Standard Legal Terms", "POL-LEG-003", "Critical", "Legal",
         "Contract CTR-1042 contains a 30-Day Termination for Convenience clause requiring General Counsel / Commercial Legal written approval."),
    ]
    for etype, pref, sev, approver, desc in scenario3_exceptions:
        exceptions.append(
            ApprovalException(
                id=exc_id,
                exception_code=f"EXC-{exc_id:04d}",
                opportunity_id=1042,
                quote_id=1042,
                contract_id=1042,
                exception_type=etype,
                policy_ref=pref,
                severity=sev,
                required_approver_role=approver,
                status="Open",
                description=desc,
                resolution_notes=None,
                created_date=date(2026, 12, 18),
                resolved_date=None,
                is_synthetic=True,
            )
        )
        exc_id += 1

    # Generate 999 additional quotes (799 paired with contracts + 200 late-stage open quotes)
    qid = 1
    ctrid = 1
    quote_source_opps = won_opps[:799] + late_open_opps[:200]
    for idx_q, o in enumerate(quote_source_opps):
        if qid == 1042:
            qid += 1
        if ctrid == 1042:
            ctrid += 1

        # Determine if this deal has a realistic planted discrepancy (~24% of quotes have an exception, mostly historical resolved + ~28 currently open/blocked!)
        is_recent_blocked = (775 <= idx_q < 799) or (800 <= idx_q < 818)
        has_hist_exception = (not is_recent_blocked) and (idx_q % 3 == 0)

        # Standard discount by segment
        if is_recent_blocked:
            disc = round(rng.uniform(21.5, 31.0), 1)
            pay_terms = rng.choice(["Net 45", "Net 60", "Net 90"])
            non_std = "Custom liability cap" if idx_q % 2 == 0 else None
        elif has_hist_exception:
            disc = round(rng.uniform(18.5, 26.0), 1)
            pay_terms = rng.choice(["Net 30", "Net 45", "Net 60"])
            non_std = None
        else:
            disc = round(rng.uniform(4.0, 15.0), 1)
            pay_terms = "Net 30"
            non_std = None

        net_arr = o.acv_arr
        # Plant occasional CRM vs Quote ARR mismatch on blocked deals
        if is_recent_blocked and idx_q % 3 == 0:
            net_arr = round(o.acv_arr * 0.92, 2)
        list_arr = round(net_arr / (1.0 - disc / 100.0), 2)
        tcv_amt = round(net_arr * (o.term_months / 12.0), 2)
        seats = max(10, int(net_arr / 2400))
        prop_start = o.close_date + timedelta(days=1)

        q_obj = Quote(
            id=qid,
            quote_code=f"QTE-{qid:04d}",
            opportunity_id=o.id,
            account_id=o.account_id,
            list_price_arr=list_arr,
            discount_pct=disc,
            net_arr=net_arr,
            term_months=o.term_months,
            tcv_amount=tcv_amt,
            seats=seats,
            payment_terms=pay_terms,
            proposed_start_date=prop_start,
            proposed_billing_start_date=prop_start,
            non_standard_terms=non_std,
            status="Pending Approval" if is_recent_blocked else ("Signed" if o.stage == "Closed Won" else "Approved"),
            created_date=max(o.created_date, o.close_date - timedelta(days=10)),
            is_synthetic=True,
        )
        quotes.append(q_obj)

        c_obj: Contract | None = None
        if idx_q < 799:
            end_d = prop_start + timedelta(days=int(o.term_months * 30.4375))
            # Plant billing start lag on subset of blocked deals
            bill_lag = rng.randint(12, 28) if (is_recent_blocked and idx_q % 2 == 1) else 0
            bill_start = prop_start + timedelta(days=bill_lag)
            term_clause = "30-Day Convenience" if (is_recent_blocked and idx_q % 4 == 0) else "Standard Annual"
            b_status = "Blocked" if is_recent_blocked else "Booked"
            c_obj = Contract(
                id=ctrid,
                contract_code=f"CTR-{ctrid:04d}",
                account_id=o.account_id,
                opportunity_id=o.id,
                quote_id=qid,
                contract_arr=net_arr,
                term_months=o.term_months,
                tcv_amount=tcv_amt,
                start_date=prop_start,
                end_date=end_d,
                billing_start_date=bill_start,
                renewal_date=end_d,
                seats_licensed=seats,
                seats_utilized=min(seats, max(5, int(seats * rng.uniform(0.55, 0.95)))) if b_status == "Booked" else 0,
                payment_terms=pay_terms,
                termination_clause=term_clause,
                booking_status=b_status,
                is_synthetic=True,
            )
            contracts.append(c_obj)
            ctrid += 1

        # Create ApprovalException rows up to 400 total
        if (is_recent_blocked or has_hist_exception) and len(exceptions) < 400:
            ex_status = "Open" if is_recent_blocked else rng.choice(["Approved", "Resolved"])
            if disc > 20.0:
                etype, pref, role = "Discount Threshold", "POL-DISC-002", "Finance"
                desc = f"Quote {q_obj.quote_code} discount ({disc:.1f}%) exceeds segment threshold."
            elif abs(net_arr - o.acv_arr) > 1.0:
                etype, pref, role = "ARR Mismatch", "POL-Q2C-001", "Deal Desk"
                desc = f"Quote ARR (${net_arr:,.0f}) diverges from CRM Opportunity ARR (${o.acv_arr:,.0f})."
            elif c_obj and (c_obj.billing_start_date - c_obj.start_date).days > 5:
                etype, pref, role = "Billing Date Mismatch", "POL-Q2C-004", "Finance"
                desc = f"Billing start lags contract start by {(c_obj.billing_start_date - c_obj.start_date).days} days."
            elif pay_terms in ("Net 60", "Net 90"):
                etype, pref, role = "Payment Terms", "POL-FIN-005", "Finance"
                desc = f"Non-standard payment terms ({pay_terms}) require Finance review."
            else:
                etype, pref, role = "Non-Standard Legal Terms", "POL-LEG-003", "Legal"
                desc = "Custom commercial clause requires Legal redline sign-off."

            exceptions.append(
                ApprovalException(
                    id=exc_id,
                    exception_code=f"EXC-{exc_id:04d}",
                    opportunity_id=o.id,
                    quote_id=q_obj.id,
                    contract_id=c_obj.id if c_obj else None,
                    exception_type=etype,
                    policy_ref=pref,
                    severity="High" if is_recent_blocked else "Medium",
                    required_approver_role=role,
                    status=ex_status,
                    description=desc,
                    resolution_notes=None if ex_status == "Open" else "Reviewed and approved per exception matrix.",
                    created_date=q_obj.created_date,
                    resolved_date=None if ex_status == "Open" else min(AS_OF_DATE, q_obj.created_date + timedelta(days=3)),
                    is_synthetic=True,
                )
            )
            exc_id += 1

        qid += 1

    # Ensure exactly 400 approval exceptions if fewer were generated
    for extra_q in quotes[50:]:
        if len(exceptions) >= 400:
            break
        exceptions.append(
            ApprovalException(
                id=exc_id,
                exception_code=f"EXC-{exc_id:04d}",
                opportunity_id=extra_q.opportunity_id,
                quote_id=extra_q.id,
                contract_id=None,
                exception_type="Payment Terms",
                policy_ref="POL-FIN-005",
                severity="Low",
                required_approver_role="Finance",
                status="Resolved",
                description=f"Standard Net 45 billing review for {extra_q.quote_code}.",
                resolution_notes="Approved under Finance delegation threshold.",
                created_date=extra_q.created_date,
                resolved_date=min(AS_OF_DATE, extra_q.created_date + timedelta(days=2)),
                is_synthetic=True,
            )
        )
        exc_id += 1

    db.bulk_save_objects(quotes)
    db.bulk_save_objects(contracts)
    db.bulk_save_objects(exceptions)
    db.flush()

    # 9. Operational Support Requests (500 tickets across RevOps, SalesOps, DealOps)
    req_specs = [
        ("RevOps", "Duplicate Merge", "CRM Sync Error", "Merge duplicate account record and re-parent active opportunities."),
        ("RevOps", "Ownership Conflict", "Process Gap", "Resolve dual-owner assignment using Territory Assignment Policy POL-TER-001."),
        ("RevOps", "Stage Hygiene", "Rep Entry Error", "Audit past-due close dates and stale Negotiation deals lacking next steps."),
        ("SalesOps", "Lead Routing Fix", "Routing Rule Misconfiguration", "Correct ZIP/segment lookup table and re-route lead to proper Commercial rep."),
        ("SalesOps", "Territory Reassignment", "Territory Overload", "Rebalance overloaded Commercial Central accounts to peers with slack capacity."),
        ("DealOps", "Order Validation", "Policy Exception", "Reconcile Opportunity, Quote, and Contract ARR and billing dates prior to booking."),
        ("DealOps", "Quote Exception", "Policy Exception", "Route >20% commercial discount to Finance Director per POL-DISC-002."),
        ("DealOps", "Billing Alignment", "CRM Sync Error", "Align contract billing start date within 5-day policy window per POL-Q2C-004."),
    ]
    ops_users = [u.name for u in users if u.role in ("RevOps", "SalesOps", "DealDesk")]
    ae_users = [u.name for u in users if u.role == "AE"]
    op_requests: list[OperationalRequest] = []

    # Plant 4 high-visibility Open tickets directly tied to our 4 scenarios
    anchor_tickets = [
        ("REQ-0001", "RevOps", "Stage Hygiene", "Rep Entry Error", "P1-Critical", "Open",
         ne_accounts[0].id, opportunities[-10].id, "Rachel Alvarez", "Maya Lin", 8, 14.5, True,
         "Northeast Enterprise forecast slippage: 16 overdue Commit/Best Case deals require hygiene audit.",
         "Audit stalled Northeast Negotiation/Proposal opportunities, enforce close-date update, and downgrade deals missing economic buyer."),
        ("REQ-0002", "SalesOps", "Territory Reassignment", "Territory Overload", "P1-Critical", "Open",
         apex_acc.id, None, "Brenda Kowalski", "Liam O'Donnell", 12, 16.0, True,
         "Commercial Central reps at 184% account capacity threshold; lead SLA breach rate at 44%.",
         "Run Territory Redistribution Simulator to transfer 45 accounts to Commercial South/West and accelerate 2 open AE requisitions."),
        ("REQ-0003", "DealOps", "Order Validation", "Policy Exception", "P1-Critical", "Open",
         apex_acc.id, 1042, apex_owner.name, "Natalie Pierce", 6, 9.2, True,
         "Apex Meridian Logistics (OPP-1042) blocked for booking: 28% discount, $18K ARR mismatch, 15-day billing lag, 30-day termination clause.",
         "Escalate to Finance & Legal, sync CRM ARR to $144,000, align billing start date to 2027-01-01, and re-run deterministic booking gates."),
        ("REQ-0004", "RevOps", "Ownership Conflict", "Process Gap", "P2-High", "Open",
         conflict_targets[0].id, None, "Rachel Alvarez", "Caleb Brooks", 16, 11.0, False,
         f"Conflicting account ownership on {conflict_targets[0].account_code} ({conflict_targets[0].name}) between two territories.",
         "Verify primary HQ territory per POL-TER-001, clear secondary owner override, and record audit entry."),
    ]
    for tid_idx, at in enumerate(anchor_tickets, start=1):
        op_requests.append(
            OperationalRequest(
                id=tid_idx,
                ticket_code=at[0],
                queue_type=at[1],
                category=at[2],
                root_cause=at[3],
                severity=at[4],
                status=at[5],
                account_id=at[6],
                opportunity_id=at[7],
                requester_name=at[8],
                assignee_name=at[9],
                sla_hours=at[10],
                elapsed_hours=at[11],
                sla_breached=at[12],
                summary=at[13],
                suggested_resolution=at[14],
                resolution_notes=None,
                created_at=datetime(2026, 12, 26, 9, 30) + timedelta(hours=tid_idx * 2),
                resolved_at=None,
                is_synthetic=True,
            )
        )

    sev_sla = {"P1-Critical": 8, "P2-High": 16, "P3-Medium": 36, "P4-Low": 72}
    for tid in range(5, 501):
        qtype, cat, rc, sug = req_specs[tid % len(req_specs)]
        sev = rng.choices(["P1-Critical", "P2-High", "P3-Medium", "P4-Low"], weights=[0.10, 0.28, 0.42, 0.20])[0]
        sla_h = sev_sla[sev]
        status = rng.choices(["Open", "In Progress", "Escalated", "Resolved"], weights=[0.14, 0.12, 0.06, 0.68])[0]
        created_dt = datetime.combine(_random_date(rng, date(2026, 1, 5), AS_OF_DATE), datetime.min.time()) + timedelta(hours=rng.randint(8, 17))
        if status == "Resolved":
            elapsed = round(rng.uniform(1.5, sla_h * 1.25), 1)
            res_at = created_dt + timedelta(hours=elapsed)
            res_notes = "Verified root cause, updated CRM/CPQ record, and confirmed with requester."
        else:
            elapsed = round(rng.uniform(2.0, sla_h * 1.45), 1)
            res_at = None
            res_notes = None
        acc_ref = accounts[rng.randrange(1, 1600)]
        op_requests.append(
            OperationalRequest(
                id=tid,
                ticket_code=f"REQ-{tid:04d}",
                queue_type=qtype,
                category=cat,
                root_cause=rc,
                severity=sev,
                status=status,
                account_id=acc_ref.id,
                opportunity_id=None,
                requester_name=ae_users[tid % len(ae_users)],
                assignee_name=ops_users[tid % len(ops_users)],
                sla_hours=sla_h,
                elapsed_hours=elapsed,
                sla_breached=elapsed > sla_h,
                summary=f"{cat} request for {acc_ref.name} ({acc_ref.account_code}): requires validation and controlled update.",
                suggested_resolution=sug,
                resolution_notes=res_notes,
                created_at=created_dt,
                resolved_at=res_at,
                is_synthetic=True,
            )
        )
    db.bulk_save_objects(op_requests)
    db.flush()

    # 10. Customer Feedback (300 records — including Scenario 4 Northstar Capital Group discovery notes)
    feedbacks: list[CustomerFeedback] = []
    ns_contacts = contacts_by_account[14]
    anchor_feedbacks = [
        (1, 14, ns_contacts[2].id, "Deal Diligence", "Workflow Bottleneck", "Friction",
         "18 private equity diligence analysts spend ~9.5 hours/week each manually synthesizing 200+ page data-room PDFs, QofE tables, and management presentations.",
         171.0, date(2026, 12, 8)),
        (2, 14, ns_contacts[4].id, "Legal & Compliance", "Workflow Bottleneck", "Friction",
         "12 credit & commercial counsel spend ~7.0 hours/week each extracting covenants, change-of-control triggers, and side-letter exceptions across legacy credit agreements.",
         84.0, date(2026, 12, 14)),
        (3, 14, ns_contacts[1].id, "Credit Research", "Seat Capacity", "Positive",
         "Credit Research team reached 92% active seat utilization (46/50 seats) and cut memo drafting cycle time by 41%; Deal Diligence leadership requested live workflow walkthrough.",
         0.0, date(2026, 12, 19)),
    ]
    for fid, aid_f, cid_f, dept, theme, sent, summ, hrs, cdate in anchor_feedbacks:
        feedbacks.append(
            CustomerFeedback(
                id=fid,
                feedback_code=f"FBK-{fid:04d}",
                account_id=aid_f,
                contact_id=cid_f,
                department=dept,
                theme=theme,
                sentiment=sent,
                summary=summ,
                estimated_hours_wasted_weekly=hrs,
                created_date=cdate,
                is_synthetic=True,
            )
        )

    cust_accounts = [a for a in accounts if a.status == "Customer" and a.id != 14]
    fb_themes = ["Workflow Bottleneck", "Integration Request", "Reporting Accuracy", "Security/Governance", "Seat Capacity"]
    fb_summaries = {
        "Workflow Bottleneck": "Analysts spend significant manual effort reconciling multi-document reports across spreadsheets and PDFs.",
        "Integration Request": "Team requested deeper SSO/SCIM provisioning and CRM write-back connector for automated workflows.",
        "Reporting Accuracy": "Operations leaders want auditable lineage citations for executive committee outputs.",
        "Security/Governance": "InfoSec requested role-based workspace isolation and immutable audit logs for regulated teams.",
        "Seat Capacity": "Department seat utilization exceeded 85%; adjacent business unit asked for pilot access.",
    }
    for fid in range(4, 301):
        acc = cust_accounts[fid % len(cust_accounts)]
        theme = fb_themes[fid % len(fb_themes)]
        sent = "Positive" if theme == "Seat Capacity" else ("Friction" if theme == "Workflow Bottleneck" else "Neutral")
        hrs = round(rng.uniform(25.0, 140.0), 1) if theme == "Workflow Bottleneck" else round(rng.uniform(4.0, 22.0), 1)
        c_list = contacts_by_account[acc.id]
        feedbacks.append(
            CustomerFeedback(
                id=fid,
                feedback_code=f"FBK-{fid:04d}",
                account_id=acc.id,
                contact_id=c_list[0].id if c_list else None,
                department=DEPARTMENTS[fid % len(DEPARTMENTS)],
                theme=theme,
                sentiment=sent,
                summary=fb_summaries[theme],
                estimated_hours_wasted_weekly=hrs,
                created_date=_random_date(rng, date(2026, 2, 1), AS_OF_DATE),
                is_synthetic=True,
            )
        )
    db.bulk_save_objects(feedbacks)
    db.flush()

    # 11. Expansion Signals (200 records — including Scenario 4 Northstar Capital Group unrecorded signals!)
    signals: list[ExpansionSignal] = []
    anchor_signals = [
        (1, 14, "Deal Diligence", "Unrecorded Dept Demand", 160000.0, 88, False,
         "VP Portfolio Ops requested 40-seat Deal Diligence workspace pilot following Q4 Executive Roundtable; no expansion opportunity created in CRM yet.",
         date(2026, 12, 19)),
        (2, 14, "Legal & Compliance", "Workflow Bottleneck", 110000.0, 76, False,
         "Covenant extraction workflow bottleneck affecting 12 counsel (~84 hrs/week manual effort); General Counsel outreach required.",
         date(2026, 12, 21)),
        (3, 14, "Credit Research", "High Seat Utilization", 40000.0, 92, False,
         "Existing Credit Research deployment at 92% seat utilization (46/50 active) with 10 additional analysts onboarding in Q1.",
         date(2026, 12, 22)),
    ]
    for sid, aid_s, dept, stype, est_arr, conf, rec_crm, summ, ddate in anchor_signals:
        signals.append(
            ExpansionSignal(
                id=sid,
                signal_code=f"SIG-{sid:04d}",
                account_id=aid_s,
                target_department=dept,
                signal_type=stype,
                estimated_expansion_arr=est_arr,
                confidence_score=conf,
                recorded_in_crm=rec_crm,
                summary=summ,
                detected_date=ddate,
                is_synthetic=True,
            )
        )

    sig_types = ["High Seat Utilization", "Unrecorded Dept Demand", "Executive Event Interest", "Workflow Bottleneck", "Security Upgrade"]
    for sid in range(4, 201):
        acc = cust_accounts[(sid * 3) % len(cust_accounts)]
        stype = sig_types[sid % len(sig_types)]
        est = float(rng.randrange(25000, 185000, 5000)) if acc.segment == "Enterprise" else float(rng.randrange(12000, 65000, 2500))
        signals.append(
            ExpansionSignal(
                id=sid,
                signal_code=f"SIG-{sid:04d}",
                account_id=acc.id,
                target_department=DEPARTMENTS[sid % len(DEPARTMENTS)],
                signal_type=stype,
                estimated_expansion_arr=est,
                confidence_score=rng.randint(58, 94),
                recorded_in_crm=(sid % 3 == 0),  # ~67% unrecorded expansion signals!
                summary=f"{stype} detected in {DEPARTMENTS[sid % len(DEPARTMENTS)]} at {acc.name}.",
                detected_date=_random_date(rng, date(2026, 6, 1), AS_OF_DATE),
                is_synthetic=True,
            )
        )
    db.bulk_save_objects(signals)
    db.flush()

    # 12. Campaign & Event Engagements (600 records — including Scenario 4 Q4 Roundtable)
    campaigns = [
        ("Q4 Institutional AI Executive Roundtable", "Executive Roundtable"),
        ("Enterprise Revenue Summit 2026", "Industry Conference"),
        ("FinServ Workflow Automation Workshop", "Technical Workshop"),
        ("Commercial RevOps Benchmark Webinar", "Inbound Webinar"),
        ("Legal & Diligence AI Briefings", "Executive Roundtable"),
        ("Q3 Enterprise Outbound Sequence", "Outbound Sequence"),
    ]
    engagements: list[CampaignEngagement] = []
    # Anchor Scenario 4 events
    engagements.append(
        CampaignEngagement(
            id=1,
            engagement_code="ENG-0001",
            campaign_name="Q4 Institutional AI Executive Roundtable",
            campaign_type="Executive Roundtable",
            account_id=14,
            contact_id=ns_contacts[0].id,
            engaged_date=date(2026, 12, 18),
            follow_up_status="Pending",
            priority_score=97,
            notes="MD Claire Donovan asked for quantified ROI benchmark for rolling out to Deal Diligence and Legal.",
            is_synthetic=True,
        )
    )
    engagements.append(
        CampaignEngagement(
            id=2,
            engagement_code="ENG-0002",
            campaign_name="Q4 Institutional AI Executive Roundtable",
            campaign_type="Executive Roundtable",
            account_id=14,
            contact_id=ns_contacts[2].id,
            engaged_date=date(2026, 12, 18),
            follow_up_status="Pending",
            priority_score=94,
            notes="VP Marcus Vance requested live data-room synthesis workflow walkthrough for 18 analysts in early January.",
            is_synthetic=True,
        )
    )

    for eid in range(3, 601):
        acc = accounts[(eid * 7) % 1550]
        c_list = contacts_by_account[acc.id]
        contact = c_list[eid % len(c_list)]
        cname, ctype = campaigns[eid % len(campaigns)]
        f_stat = rng.choices(["Pending", "Contacted", "Meeting Booked", "Converted to Opp", "Closed"], weights=[0.26, 0.25, 0.22, 0.15, 0.12])[0]
        pscore = rng.randint(52, 95) if acc.icp_tier == "Tier 1" else rng.randint(30, 78)
        engagements.append(
            CampaignEngagement(
                id=eid,
                engagement_code=f"ENG-{eid:04d}",
                campaign_name=cname,
                campaign_type=ctype,
                account_id=acc.id,
                contact_id=contact.id,
                engaged_date=_random_date(rng, date(2026, 3, 1), AS_OF_DATE),
                follow_up_status=f_stat,
                priority_score=pscore,
                notes=f"{contact.title} engaged during {cname}; {'high-priority follow-up pending' if f_stat == 'Pending' else 'progression logged'}.",
                is_synthetic=True,
            )
        )
    db.bulk_save_objects(engagements)
    db.flush()

    # 13. Hiring Plans & Ramp Schedules (22 requisitions — including 2 open Commercial Central hires for Scenario 2!)
    hiring_specs = [
        ("REQ-2027-01", "TER-COM-CEN", "Account Executive, Commercial", "New Headcount", "Offer Extended", date(2027, 1, 15), 6, 240000.0),
        ("REQ-2027-02", "TER-COM-CEN", "Account Executive, Commercial", "Backfill", "Open", date(2027, 2, 15), 6, 240000.0),
        ("REQ-2027-03", "TER-NE-ENT", "Enterprise Account Executive", "New Headcount", "Open", date(2027, 2, 1), 6, 370000.0),
        ("REQ-2027-04", "TER-W-ENT", "Enterprise Account Executive", "Backfill", "Offer Extended", date(2027, 1, 18), 6, 390000.0),
        ("REQ-2027-05", "TER-MW-ENT", "Enterprise Account Executive", "New Headcount", "Open", date(2027, 3, 1), 6, 360000.0),
        ("REQ-2027-06", "TER-EMEA-ENT", "Enterprise Account Executive", "New Headcount", "Open", date(2027, 3, 15), 6, 375000.0),
        ("REQ-2027-07", "TER-MM-N", "Mid-Market Account Executive", "New Headcount", "Filled", date(2026, 11, 1), 6, 230000.0),
        ("REQ-2027-08", "TER-MM-W", "Mid-Market Account Executive", "Backfill", "Open", date(2027, 2, 10), 6, 240000.0),
        ("REQ-2027-09", "TER-MM-C", "Mid-Market Account Executive", "New Headcount", "Open", date(2027, 3, 1), 6, 260000.0),
        ("REQ-2027-10", "TER-COM-E", "Account Executive, Commercial", "Backfill", "Filled", date(2026, 10, 15), 6, 192000.0),
        ("REQ-2027-11", "TER-COM-UK", "Account Executive, Commercial", "New Headcount", "Open", date(2027, 2, 20), 6, 195000.0),
        ("REQ-2027-12", "TER-COM-S", "Account Executive, Commercial", "New Headcount", "On Hold", date(2027, 4, 15), 6, 188000.0),
    ]
    hiring_rows = []
    for h_idx, h in enumerate(hiring_specs, start=1):
        hiring_rows.append(
            HiringPlan(
                id=h_idx,
                req_code=h[0],
                territory_id=ter_by_code[h[1]].id,
                role_title=h[2],
                req_type=h[3],
                status=h[4],
                target_start_date=h[5],
                ramp_months=h[6],
                target_quarterly_quota=h[7],
                is_synthetic=True,
            )
        )
    db.add_all(hiring_rows)

    # 14. Seed initial baseline audit entry
    db.add(
        AuditLog(
            timestamp=datetime(2026, 12, 28, 8, 0, 0),
            actor="System Seed Engine",
            module="RevOps",
            entity_type="Dataset",
            entity_id=f"SEED-{seed_val}",
            action="INITIALIZE_SYNTHETIC_DATASET",
            before_json="{}",
            after_json='{"accounts": 2000, "opportunities": 5000, "synthetic": true}',
            reason="Deterministic synthetic enterprise dataset initialized for Veridian Cloud Systems.",
        )
    )

    db.commit()

    return {
        "territories": len(territories),
        "users": len(users),
        "accounts": len(accounts),
        "contacts": len(contacts),
        "opportunities": len(opportunities),
        "opportunity_stage_history": len(stage_histories),
        "leads": len(leads),
        "quotes": len(quotes),
        "contracts": len(contracts),
        "approval_exceptions": len(exceptions),
        "operational_requests": len(op_requests),
        "customer_feedback": len(feedbacks),
        "expansion_signals": len(signals),
        "campaign_engagements": len(engagements),
        "quarterly_forecasts": len(q_forecasts),
        "hiring_plans": len(hiring_rows),
    }
