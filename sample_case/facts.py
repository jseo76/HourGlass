"""Shared facts for the fictional sample case Hale v. Hale. Every name, firm, county and number is invented."""

COURT = "SUPERIOR COURT OF CALIFORNIA, COUNTY OF WESTBROOK"
COURT_ADDR = "Westbrook Family Law Courthouse, 200 Civic Center Plaza, Laurel Bay, CA 94901"
CASE_NO = "WFL25-00318"
H = "GREGORY ALAN HALE"
W = "NATALIE MARIE HALE"
H_SHORT, W_SHORT = "Gregory", "Natalie"
KIDS = "Olivia Hale (age 12) and Sophie Hale (age 10)"
SAMPLE = "SAMPLE – FICTIONAL CASE FOR DEMONSTRATION. NOT A REAL FILING."

FIRMS = {
    "CV": dict(name="CALDER & VOSS LLP", short="Calder & Voss", addr="1800 Harborview Drive, Suite 1400, Laurel Bay, CA 94901",
               phone="(415) 555-0142", client="Gregory Alan Hale", side="H",
               people={"BC": ("Brent Calder", "Partner", 795), "HV": ("Howard Voss", "Senior Partner", 950),
                       "ET": ("Emily Tran", "Associate", 450), "RD": ("Rosa Diaz", "Paralegal", 245)},
               signer=("Brent Calder", "SBN 201455", "bcalder@caldervoss.example")),
    "LF": dict(name="LINDEN FAMILY LAW, PC", short="Linden Family Law", addr="415 Mission Street, Suite 300, Laurel Bay, CA 94901",
               phone="(415) 555-0177", client="Natalie Marie Hale", side="W",
               people={"ML": ("Martin Linden", "Attorney", 525), "KP": ("Kim Park", "Paralegal", 195)},
               signer=("Martin Linden", "SBN 188732", "mlinden@lindenfamilylaw.example")),
    "RP": dict(name="REYES PRESCOTT LLP", short="Reyes Prescott", addr="One Embarcadero Plaza, 22nd Floor, Laurel Bay, CA 94901",
               phone="(415) 555-0199", client="Natalie Marie Hale", side="W",
               people={"DR": ("Diana Reyes", "Partner", 875), "TP": ("Thomas Prescott", "Senior Partner", 925),
                       "MB": ("Marcus Bell", "Associate", 485), "JO": ("Janelle Ortiz", "Paralegal", 265)},
               signer=("Diana Reyes", "SBN 214906", "dreyes@reyesprescott.example")),
    "GF": dict(name="HOLLAND & PIKE", short="Holland & Pike", addr="77 Grant Avenue, Laurel Bay, CA 94902",
               phone="(415) 555-0123", client="Vanessa Royce", side="X", people={},
               signer=("Carla Holland", "SBN 230117", "choll@hollandpike.example")),
}

ASSETS = [
    ("Family residence, 418 Laurel Crest Drive, Laurel Bay", "Community", "$2,300,000 to $2,650,000 (disputed)", "$820,000"),
    ("Hale Properties LLC (four apartment buildings, 96 units)", "Community (disputed by Petitioner)", "$14,800,000", "$7,900,000"),
    ("Hale Properties operating account, First Coastal Bank", "Community", "$412,000", ""),
    ("Joint brokerage account, Sterling Securities", "Community", "$968,000", ""),
    ("Respondent's real estate brokerage commissions receivable", "Community", "$38,500", ""),
    ("2023 Range Rover and 2021 Lexus RX", "Community", "$118,000", "$22,000"),
    ("Petitioner's retirement account (IRA)", "Community", "$146,000", ""),
    ("Respondent's retirement account (SEP-IRA)", "Community", "$211,000", ""),
]
