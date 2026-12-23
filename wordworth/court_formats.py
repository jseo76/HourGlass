"""Court and document format presets for the classify() engine.

Every preset defines the spatial rules the engine uses to detect
caption blocks, margins, signature sections, and form text on a page.
These are mapped from real court rules and common pleading paper formats.

Formats follow this schema:
{
    "id": str,              # unique key for the dropdown
    "label": str,           # display name
    "group": str,           # "Federal", "State", "Form", "Other"
    "caption": {
        "detect_rule": bool,     # scan PDF drawings for caption rule line
        "auto_top": bool,        # auto-detect top of caption from first horizontal rule
        "fallback_y": int|None,  # y-coordinate below which text is caption (if no rule found)
        "two_column": bool,      # handle two-column caption blocks
        "right_x": int|None,     # x-coordinate threshold for right-column caption text
    },
    "margin": {
        "auto_detect": bool,     # scan for vertical rules (pleading line numbers)
        "default_x": int,        # default margin x (if no rules found)
        "detect_certificate": bool,  # detect certificate of service/mailing pages
    },
    "signature": {
        "triggers": [str],       # line-start phrases that trigger signature block
        "italic_is_quote": bool, # italic text in body = quotation
    },
    "banner_y": int,             # y above which is banner/header
    "footer_y": int,             # y below which is footer/margin
    "cite_pattern": str|None,    # citation regex override (None = default CITE)
}
"""

PRESETS = {
    # ── FEDERAL ─────────────────────────────────────
    "fed_district": {
        "id": "fed_district",
        "label": "U.S. District Court (Federal)",
        "group": "Federal",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "I declare under penalty of perjury", "CERTIFICATE OF SERVICE", "CERTIFICATE OF MAILING", "CERTIFICATE OF DELIVERY"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "fed_appeals": {
        "id": "fed_appeals",
        "label": "U.S. Court of Appeals (Federal Circuit)",
        "group": "Federal",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "CERTIFICATE OF SERVICE", "CERTIFICATE OF COMPLIANCE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "fed_bankruptcy": {
        "id": "fed_bankruptcy",
        "label": "U.S. Bankruptcy Court",
        "group": "Federal",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 200, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },

    # ── STATE: Pleading Paper (numbered lines 1-28) ──
    "arizona_superior": {
        "id": "arizona_superior",
        "label": "Arizona Superior Court (Rule 10 pleading paper)",
        "group": "State",
        "caption": {"detect_rule": True, "auto_top": True, "fallback_y": None, "two_column": True, "right_x": 330},
        "margin": {"auto_detect": True, "default_x": 55, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "DATED THIS", "DATED:", "RESPECTFULLY SUBMITTED", "I declare under penalty of perjury", "CERTIFICATE OF SERVICE", "CERTIFICATE OF MAILING", "CERTIFICATE OF DELIVERY"], "italic_is_quote": True},
        "banner_y": 45, "footer_y": 745,
        "cite_pattern": "AZ",
    },
    "california_superior": {
        "id": "california_superior",
        "label": "California Superior Court (28-line pleading paper)",
        "group": "State",
        "caption": {"detect_rule": True, "auto_top": True, "fallback_y": None, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": True, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "I declare under penalty of perjury", "PROOF OF SERVICE"], "italic_is_quote": True},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "new_york_supreme": {
        "id": "new_york_supreme",
        "label": "New York Supreme Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "CERTIFICATION", "AFFIRMATION"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "texas_district": {
        "id": "texas_district",
        "label": "Texas District Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "florida_circuit": {
        "id": "florida_circuit",
        "label": "Florida Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["CERTIFICATE OF SERVICE", "Respectfully submitted"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "illinois_circuit": {
        "id": "illinois_circuit",
        "label": "Illinois Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "pennsylvania_common_pleas": {
        "id": "pennsylvania_common_pleas",
        "label": "Pennsylvania Court of Common Pleas",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "ohio_common_pleas": {
        "id": "ohio_common_pleas",
        "label": "Ohio Court of Common Pleas",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "georgia_superior": {
        "id": "georgia_superior",
        "label": "Georgia Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "michigan_circuit": {
        "id": "michigan_circuit",
        "label": "Michigan Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "new_jersey_superior": {
        "id": "new_jersey_superior",
        "label": "New Jersey Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATION"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "virginia_circuit": {
        "id": "virginia_circuit",
        "label": "Virginia Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "washington_superior": {
        "id": "washington_superior",
        "label": "Washington Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["DATED this", "Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "massachusetts_superior": {
        "id": "massachusetts_superior",
        "label": "Massachusetts Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "north_carolina_superior": {
        "id": "north_carolina_superior",
        "label": "North Carolina Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "colorado_district": {
        "id": "colorado_district",
        "label": "Colorado District Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "minnesota_district": {
        "id": "minnesota_district",
        "label": "Minnesota District Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "wisconsin_circuit": {
        "id": "wisconsin_circuit",
        "label": "Wisconsin Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "maryland_circuit": {
        "id": "maryland_circuit",
        "label": "Maryland Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "indiana_circuit": {
        "id": "indiana_circuit",
        "label": "Indiana Circuit/Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "missouri_circuit": {
        "id": "missouri_circuit",
        "label": "Missouri Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "tennessee_circuit": {
        "id": "tennessee_circuit",
        "label": "Tennessee Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "kentucky_circuit": {
        "id": "kentucky_circuit",
        "label": "Kentucky Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "oregon_circuit": {
        "id": "oregon_circuit",
        "label": "Oregon Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "connecticut_superior": {
        "id": "connecticut_superior",
        "label": "Connecticut Superior Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATION"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "nevada_district": {
        "id": "nevada_district",
        "label": "Nevada District Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["DATED this", "Respectfully submitted"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "oklahoma_district": {
        "id": "oklahoma_district",
        "label": "Oklahoma District Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "hawaii_circuit": {
        "id": "hawaii_circuit",
        "label": "Hawaii Circuit Court",
        "group": "State",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["DATED:", "Respectfully submitted"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },

    # ── FORMS ────────────────────────────────────────
    "fl100": {
        "id": "fl100",
        "label": "Judicial Council Form (FL-100 series)",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 180, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 55, "detect_certificate": False},
        "signature": {"triggers": ["Date:", "I declare under penalty of perjury", "TYPE OR PRINT NAME"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "ao_form": {
        "id": "ao_form",
        "label": "Administrative Office Form (AO/JS-44)",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 200, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 55, "detect_certificate": False},
        "signature": {"triggers": ["Date:", "Signature of Attorney", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "corp_disclosure": {
        "id": "corp_disclosure",
        "label": "Corporate Disclosure Statement",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 200, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 55, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "waiver_of_service": {
        "id": "waiver_of_service",
        "label": "Waiver of Service (AO 399)",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 55, "detect_certificate": False},
        "signature": {"triggers": ["Date:", "Signature of", "Printed name"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "uscourts_form": {
        "id": "uscourts_form",
        "label": "US Courts.gov Standard Form",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 200, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 55, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "notice_of_appearance": {
        "id": "notice_of_appearance",
        "label": "Notice of Appearance (short pleading)",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 220, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "proposed_order": {
        "id": "proposed_order",
        "label": "Proposed Order / Lodged Order",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 200, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": False},
        "signature": {"triggers": ["Dated:", "IT IS SO ORDERED", "Judge of the", "JUDGE OF THE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "stipulation": {
        "id": "stipulation",
        "label": "Stipulation (short joint filing)",
        "group": "Form",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 200, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "STIPULATION", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },

    # ── LETTERS, EMAILS, MEMOS ──────────────────────
    "business_letter": {
        "id": "business_letter",
        "label": "Business letter (law firm letterhead)",
        "group": "Other",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": None, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": False},
        "signature": {"triggers": ["Very truly yours", "Sincerely", "Kind regards", "Best regards"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "settlement_letter": {
        "id": "settlement_letter",
        "label": "Settlement offer / demand letter",
        "group": "Other",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": None, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": False},
        "signature": {"triggers": ["Very truly yours", "Sincerely", "Kind regards"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "email_thread": {
        "id": "email_thread",
        "label": "Email / email thread",
        "group": "Other",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": None, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": False},
        "signature": {"triggers": [], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "internal_memo": {
        "id": "internal_memo",
        "label": "Internal memorandum",
        "group": "Other",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": None, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": False},
        "signature": {"triggers": [], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },

    # ── GENERIC / FALLBACK ──────────────────────────
    "generic_pleading": {
        "id": "generic_pleading",
        "label": "Generic pleading (no specific jurisdiction)",
        "group": "Other",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": 250, "two_column": False, "right_x": 330},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": True},
        "signature": {"triggers": ["Dated:", "Respectfully submitted", "I declare under penalty of perjury", "CERTIFICATE OF SERVICE"], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
    "reference_only": {
        "id": "reference_only",
        "label": "Reference document (not priced)",
        "group": "Other",
        "caption": {"detect_rule": False, "auto_top": False, "fallback_y": None, "two_column": False, "right_x": None},
        "margin": {"auto_detect": False, "default_x": 90, "detect_certificate": False},
        "signature": {"triggers": [], "italic_is_quote": False},
        "banner_y": 45, "footer_y": 750,
        "cite_pattern": None,
    },
}


def apply_preset(doc_meta, preset_key):
    """Apply a court/format preset to document metadata.
    
    Returns a new dict with the preset's rules merged into doc_meta.
    Safe to call multiple times — does not mutate the input.
    """
    preset = PRESETS.get(preset_key, PRESETS["generic_pleading"])
    d = dict(doc_meta)
    cfg = d.setdefault("format_config", {})
    cfg.update(preset)
    
    # Set engine flags from preset
    cap = preset["caption"]
    if cap["detect_rule"]:
        d["detect_pleading_rules"] = True
    if cap["fallback_y"] is not None and not cap["detect_rule"]:
        d["nocaption"] = False
        d.setdefault("_caption_fallback", cap["fallback_y"])
    
    sig = preset["signature"]
    if sig["triggers"]:
        d.setdefault("_sig_triggers", sig["triggers"])
    
    mar = preset["margin"]
    if mar["auto_detect"]:
        d["detect_pleading_rules"] = True
    
    d["format_id"] = preset_key
    return d


def dropdown_options():
    """Return grouped list of {group, options[]} for the frontend dropdown."""
    groups = {}
    for key, p in PRESETS.items():
        g = p["group"]
        groups.setdefault(g, []).append({"id": key, "label": p["label"]})
    
    group_order = ["Federal", "State", "Form", "Other"]
    return [{"group": g, "options": groups[g]} for g in group_order if g in groups]
