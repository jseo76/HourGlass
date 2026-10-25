"""Custody and visitation papers, each spouse's own written account, their text messages, and each lawyer's
letters predicting the outcome. Fictional."""
from records import table

PICKUP = [
    "School days: the parent whose time begins picks the children up from St. Brigid at 3:15 p.m. (Wednesdays at 1:45 p.m., early dismissal). Non-school days: exchanges occur at 6:00 p.m. at the family residence, curbside.",
    "Olivia's swim practice (Monday, Wednesday, 5:00 to 6:30 p.m., Laurel Bay Aquatic Center) and Sophie's piano lesson (Thursday, 4:30 p.m.) shall be attended by the parent then exercising custodial time, who is responsible for transportation.",
]
HOLIDAYS = [
    ["Thanksgiving (Wed 6 p.m. to Sun 6 p.m.)", "Father in odd years", "Mother in even years"],
    ["Christmas Eve (Dec 24, 10 a.m. to Dec 25, 10 a.m.)", "Mother in odd years", "Father in even years"],
    ["Christmas Day (Dec 25, 10 a.m. to Dec 26, 6 p.m.)", "Father in odd years", "Mother in even years"],
    ["Winter break (remainder)", "Divided equally, alternating first half", ""],
    ["Spring break / Easter week", "Mother in odd years", "Father in even years"],
    ["Mother's Day weekend", "Mother every year", ""],
    ["Father's Day weekend", "Father every year", ""],
    ["Children's birthdays", "Parent not scheduled: 3 hours, 4 to 7 p.m.", ""],
    ["Summer vacation", "Each parent two non-consecutive weeks, notice by April 1", "Mother chooses first in odd years"],
    ["Halloween (4 p.m. to 8 p.m.)", "Father in odd years", "Mother in even years"],
    ["Fourth of July (10 a.m. to 10 p.m.)", "Mother in odd years", "Father in even years"],
]

NAT_STORY = [
    "I married Greg in June 2009. I was 29 and had just gotten my real estate license. We lived in a one-bedroom apartment in Laurel Bay and I worked every weekend showing houses for other agents because I didn't have clients yet. Greg had left his job at the bank in 2010. He said he wanted to build something for us, and his parents told us they would help.",
    "In March 2011 his parents' lawyer sent us a promissory note for $1,200,000. Richard sat at our kitchen table and told us both to sign it. He said, 'This is a loan. You'll pay it back from the rents, like any business.' I signed it. I remember because I asked what would happen if the buildings didn't work out, and Richard said that's why both of our names were on it.",
    "The first building, Bayview Terrace, closed in April 2012. Greg found it, and I will give him that. But from the day we got the keys, I ran it. Greg didn't know how to screen a tenant or read a rent roll. I learned. I bought the software, I set up the books, I met the plumbers at 6:30 in the morning before my real estate appointments. When we bought the second, third and fourth buildings, I did the same thing four times.",
    "Olivia was born in March 2013. I went back to work three weeks later because we had a vacancy problem at Bayview and two escrows closing. I nursed her in the car between showings. Sophie was born in October 2014. That year I handled five evictions. I went to every hearing. Greg never went to one.",
    "Greg did drive the girls to school a lot of mornings, and he is good with them on weekends. I don't want the court to think I'm saying he's a bad father. But I was the one who knew their teachers, their doctors, their friends' parents, their shoe sizes. I made the lunches at 11 p.m. after I finished posting rents.",
    "Every month his parents deposited $15,000 into his personal account. He never once put that money toward the house or the girls' school. He used it for golf, his car, and, I now know, for Vanessa. When I asked him why I was working sixty hours a week while he didn't work at all, he told me, 'My money is my money. You need to make your share.' I have heard him say that so many times.",
    "In December 2024 I found a receipt from Maison Lune in his car. He said it was for me, for Christmas. There was no gift. Three days later he moved to his parents' house in Crestview and told me he was 'taking a break.' I found out in February that he had already been talking to a lawyer in January.",
    "The house on Laurel Crest Drive is the only home the girls have ever known. Olivia has the same bedroom she came home to from the hospital. She has told me many times that she never wants to leave. I am not asking for anything that isn't mine. I am asking for half of what we built, and for my daughters to keep their home.",
]
GREG_STORY = [
    "I want my lawyer to understand where I am coming from. I come from a family that worked very hard for what it has. My father built his company over forty years. When he and my mother decided to help me start my own real estate business, that was my family's money and my family's trust in me.",
    "Natalie likes to say she 'ran' the buildings. She was helpful with the tenants, I'll say that. But I found every building, I negotiated every deal, I dealt with the banks, and I made the decisions. She was busy with her real estate career, which was always her priority.",
    "I stayed home because we agreed that one of us should be there for the girls. I drove them to school every day for years. I coached Sophie's soccer team for two seasons. I want 50/50. I don't want to be a weekend dad.",
    "My parents give me money every month because I'm their son. That is not income. It can stop any time. If the court counts that as income, I'll be paying Natalie support with my parents' money, which isn't fair to them.",
    "The house is fine. Natalie can have the house. But she can't have the house and half of my business. If she wants the house, the rest should be split in a way that recognizes what my family put in.",
    "Vanessa is a friend. She has a wellness business and she did some consulting for the company on tenant wellness programs. I don't want her brought into this.",
]

TEXTS = [
    ["12/27/2024 9:14 PM", "Greg", "Im going to stay at my parents for a while. I need space"],
    ["12/27/2024 9:15 PM", "Natalie", "Space from what? From the girls? It's two days after Christmas"],
    ["12/27/2024 9:31 PM", "Greg", "Dont make this a thing"],
    ["01/22/2025 3:02 PM", "Natalie", "Who is picking up the girls today? I have a closing at 3:30"],
    ["01/22/2025 3:40 PM", "Greg", "I thought you were. Im in Crestview"],
    ["01/22/2025 3:41 PM", "Natalie", "They have been waiting at the curb for 25 minutes Greg"],
    ["02/08/2025 10:12 AM", "Natalie", "I was served at my office. In front of my clients. You couldn't have just told me?"],
    ["02/08/2025 10:40 AM", "Greg", "My lawyer handles that"],
    ["03/19/2025 8:05 PM", "Greg", "Youre asking the court to take my parents money? Seriously"],
    ["03/19/2025 8:07 PM", "Natalie", "I'm asking the court to see that you have income. You've had $15k a month for 13 years"],
    ["03/19/2025 8:08 PM", "Greg", "My money is my money. You need to make your share"],
    ["05/02/2025 6:12 PM", "Natalie", "Olivia has a swim meet Saturday at 8. It's your weekend. Can you take her?"],
    ["05/02/2025 9:48 PM", "Greg", "Cant. Have plans. Can you"],
    ["06/14/2025 7:30 PM", "Natalie", "Sophie said you took them to Cypress Cove last weekend. With who?"],
    ["06/14/2025 11:02 PM", "Greg", "A friend. Stop interrogating the kids"],
    ["08/14/2025 9:55 PM", "Natalie", "Sophie came home talking about Vanessa all night. She has the same robe as the one from the spa"],
    ["08/14/2025 10:20 PM", "Greg", "Talk to my lawyer"],
    ["10/06/2025 4:44 PM", "Greg", "I got the girls into Westbrook Prep. Both of them. My parents will pay"],
    ["10/06/2025 4:50 PM", "Natalie", "You applied without telling me? They are happy at St. Brigid. Olivia cried when Sophie told her"],
    ["11/24/2025 8:15 AM", "Greg", "If you want the house you pay me 2.65. Otherwise we sell it"],
    ["11/24/2025 8:22 AM", "Natalie", "It's not worth that and you know it. The roof is from 1987"],
    ["12/24/2025 10:05 AM", "Natalie", "Reminder you have them Christmas Day at 10. Please don't be late. Olivia made you something"],
    ["12/25/2025 10:47 AM", "Natalie", "It's 10:47"],
    ["12/25/2025 10:52 AM", "Greg", "Traffic. 5 min"],
]


def rec(id_, date, title, html):
    return dict(id=id_, date=date, kind="record", author="REC", title=title, html=html)


def story(head, sub, paras):
    return (f"<div class='bk'><div class='bn'>{head}</div><div>{sub}</div></div>" + "".join(f"<p style='font-size:10.5pt;line-height:1.55'>{p}</p>" for p in paras))


RECS = [
    rec("R-NSTORY", "2025-02-14", "Natalie Hale's written account for her attorney", story("MY SIDE – NATALIE HALE", "Written for Martin Linden, February 14, 2025", NAT_STORY)),
    rec("R-GSTORY", "2025-01-03", "Gregory Hale's written account for his attorney", story("MY SIDE – GREG HALE", "Notes for Brent Calder, January 3, 2025", GREG_STORY)),
    rec("R-TEXTS", "2025-12-26", "Text messages between Gregory and Natalie Hale, Dec 2024 - Dec 2025",
        "<div class='bk'><div class='bn'>TEXT MESSAGES</div><div>Export from Natalie Hale's iPhone – thread with 'Greg'</div></div>" + table(["Date and time", "From", "Message"], TEXTS)),
    rec("R-TEXTS1", "2025-03-31", "Text messages between Gregory and Natalie Hale, Dec 2024 - Mar 2025",
        "<div class='bk'><div class='bn'>TEXT MESSAGES</div><div>Export from Natalie Hale's iPhone \u2013 thread with 'Greg' (through March 31, 2025)</div></div>" +
        table(["Date and time", "From", "Message"], [t for t in TEXTS if (t[0][6:10], t[0][:2]) <= ("2025", "03")])),
    rec("R-CCRC", "2025-04-10", "Child Custody Recommending Counseling report (confidential)",
        "<div class='bk'><div class='bn'>WESTBROOK FAMILY COURT SERVICES</div><div>Child Custody Recommending Counseling – Report (Confidential, Fam. Code § 3183)</div></div>"
        "<p>Parents met with counselor separately on April 8, 2025. The children were interviewed on April 9, 2025.</p>"
        "<p>Mother reports she has been the primary organizer of the children's schooling, medical care and activities. Father reports he has been the primary transportation parent. Both parents describe the other as loving. "
        "Communication between the parents is poor and largely by text. Father missed one school pickup in January 2025.</p>"
        "<p>Olivia (12) stated she wants to 'stay in our house and at St. Brigid' and to see her father 'on weekends and sometimes dinners.' Sophie (10) stated she misses her dad and wants to see him more.</p>"
        "<p><b>Recommendation:</b> joint legal custody; primary physical custody to Mother; Father alternating weekends Friday after school to Sunday 6:00 p.m. and Wednesday after school to 7:30 p.m.; holidays per the attached schedule; "
        "parents to use a co-parenting application for all communication regarding the children.</p>" + table(["Holiday", "Odd years", "Even years"], HOLIDAYS)),
    rec("R-CAL", "2025-12-31", "Custody calendar 2025 with exchanges and missed visits",
        "<div class='bk'><div class='bn'>OURFAMILY CO-PARENT APP</div><div>Custody calendar export, Hale children, 2025</div></div>" +
        table(["Month", "Father's scheduled days", "Days exercised", "Late or missed exchanges", "Notes"],
              [["Jan", "8", "7", "1 missed pickup (1/22)", "Pre-order"], ["Feb", "8", "8", "0", ""], ["Mar", "8", "6", "2 late", ""], ["Apr", "8", "8", "0", "Order 4/24"],
               ["May", "8", "6", "1 swim meet declined", ""], ["Jun", "9", "9", "0", "Cypress Cove weekend 6/7-6/8"], ["Jul", "10", "8", "1 late", ""],
               ["Aug", "8", "8", "0", "Children mention 'Vanessa' 8/14"], ["Sep", "8", "7", "1 late", ""], ["Oct", "8", "8", "0", ""], ["Nov", "9", "8", "1 late", "Order 11/13"],
               ["Dec", "10", "9", "1 late (12/25, 52 min)", ""]])),
]

PLAN_H = ["## PETITIONER'S PROPOSED PARENTING PLAN",
          "1. Legal custody. The parents shall share joint legal custody and shall consult each other in good faith on all decisions about the children's education, health care and religious upbringing.",
          "2. Physical custody. The parents shall share joint physical custody on a 2-2-5-5 schedule: Father on Monday and Tuesday, Mother on Wednesday and Thursday, and alternating weekends from Friday after school until Monday return to school.",
          "3. Exchanges. " + PICKUP[0], "4. Activities. " + PICKUP[1],
          "5. School. The children shall attend Westbrook Preparatory Academy beginning in the 2026-2027 school year. Petitioner's parents have offered to pay tuition.",
          "6. Holidays. The parents shall alternate all holidays by year as set forth in form FL-341(C), with Father to have Thanksgiving and Christmas Day in odd years."]
PLAN_W = ["## RESPONDENT'S PROPOSED PARENTING PLAN",
          "1. Legal custody. The parents shall share joint legal custody, except that Respondent shall have sole authority to decide the children's school.",
          "2. Physical custody. Respondent shall have primary physical custody. Petitioner shall have the children on alternating weekends from Friday after school until Sunday at 6:00 p.m., and every Wednesday from after school until 7:30 p.m.",
          "3. Exchanges. " + PICKUP[0], "4. Activities. " + PICKUP[1],
          "5. School. The children shall remain at St. Brigid Catholic School.",
          "6. Communication. All communication between the parents regarding the children shall take place through the OurFamily co-parenting application, except in an emergency.",
          "7. Holidays. Holidays shall be shared as set forth in form FL-341(C) and as recommended by Family Court Services."]

DOCS = [
dict(id="H30", date="2025-03-14", author="CV", kind="pleading", title=["PETITIONER'S PROPOSED PARENTING", "PLAN (ATTACHMENT 2 TO REQUEST", "FOR ORDER)"], hearing="Date: April 24, 2025 | Time: 8:30 a.m. | Dept.: 4", party="Petitioner",
     attach=[("A", "Petitioner's written account of the marriage and the children", ["R-GSTORY"])], body=PLAN_H),
dict(id="W233", date="2025-04-02", author="LF", kind="pleading", title=["RESPONDENT'S PROPOSED PARENTING", "PLAN"], hearing="Date: April 24, 2025 | Time: 8:30 a.m. | Dept.: 4", party="Respondent",
     attach=[("1", "Respondent's written account of the marriage and the children", ["R-NSTORY"]), ("2", "Text messages between the parties", ["R-TEXTS1"])], body=PLAN_W),
dict(id="H31", date="2026-02-24", author="CV", kind="form", form_no="FL-341(C)", form_title="CHILDREN'S HOLIDAY SCHEDULE ATTACHMENT", party="Petitioner",
     items=[(f"{h[0]}", f"Odd years: {h[1]}.  Even years: {h[2] or 'same'}.") for h in HOLIDAYS], sign=False),
dict(id="H32", date="2026-02-24", author="CV", kind="form", form_no="FL-341", form_title="CHILD CUSTODY AND VISITATION (PARENTING TIME) ORDER ATTACHMENT", party="Petitioner",
     items=[("1. Jurisdiction", "This court has jurisdiction to make child custody orders in this case under the UCCJEA."),
            ("4. Legal custody", "☒ Joint legal custody to Petitioner and Respondent; Respondent has final authority on school enrollment through grade 8."),
            ("5. Physical custody", "☒ Respondent (Mother)."),
            ("6. Parenting time", "Father: alternating weekends from Friday after school until Monday return to school; every Wednesday from after school until 7:30 p.m."),
            ("7. Transportation and exchanges", PICKUP[0]), ("8. Activities", PICKUP[1]),
            ("9. Holidays", "☒ As stated in Children's Holiday Schedule Attachment (form FL-341(C))."),
            ("10. Other", "Neither parent shall have an overnight guest with whom that parent has a dating relationship while the children are present, for twelve months after entry of judgment. All communication through the OurFamily application.")], sign=False),
dict(id="W234", date="2026-01-05", author="RP", kind="pleading", title=["RESPONDENT'S REPLY DECLARATION RE", "CUSTODY; MISSED AND LATE EXCHANGES"], hearing="Date: January 20, 2026 | Time: 8:30 a.m. | Dept.: 4",
     party="Respondent", decl="NATALIE MARIE HALE",
     attach=[("1", "Custody calendar 2025", ["R-CAL"]), ("2", "Text messages between the parties", ["R-TEXTS"]), ("3", "Family Court Services recommending counseling report", ["R-CCRC"])],
     body=["I, Natalie Marie Hale, declare:",
           "1. I am the Respondent in this case. I have personal knowledge of the facts in this declaration and could testify to them if called as a witness.",
           "2. Gregory asks for a 2-2-5-5 schedule. In 2025 he exercised 92 of his 102 scheduled days under the current order, was late to nine exchanges, and missed Olivia's swim meet on his own weekend. On Christmas Day he arrived 52 minutes late.",
           "3. The girls need predictability. They have it now. I ask the Court to keep the current schedule and the holiday schedule recommended by Family Court Services."]),
# lawyers telling their clients the likely outcome
dict(id="H33", date="2025-01-17", author="CV", kind="memo", frm="Calder & Voss LLP", to="Gregory Hale", cc="Brent Calder; Howard Voss",
     re="What to expect: custody, support and Hale Properties",
     body=["## CUSTODY",
           "Courts in California start from the children's best interest. With two school-age girls who have lived in one home, and a mother who has organized their schooling and medical care, the most likely temporary order is primary physical custody to Natalie with substantial time to you. A 2-2-5-5 schedule is achievable but is not the likely starting point. Your consistent school transportation helps; missed or late exchanges will hurt.",
           "## SUPPORT",
           "Your request for spousal support from Natalie faces two problems. First, the court can consider regular and continuing gifts as income for support purposes, and $15,000 a month for more than ten years is regular and continuing. Second, the court can impute income based on earning capacity, and your experience managing the company's finances will be used against you. Realistically, expect no spousal support to you and a child support order against you.",
           "## HALE PROPERTIES",
           "This is the largest issue in the case. Property acquired during marriage is presumed community. If the 2011 money was documented as a loan to both of you and repaid from rents, the separate property claim is weak. If it was a gift to you alone, it is strong. We need the 2011 documents before we take a position. In addition, Natalie's management of the buildings will support a claim that the community is entitled to the growth in value even if part of the business is separate.",
           "## COST",
           "A contested case on these issues, with forensic accountants and appraisers on both sides, will likely cost each side $150,000 to $300,000 through trial."]),
dict(id="H34", date="2025-12-19", author="CV", kind="letter", to=["Gregory Hale", "22 Ridgeline Court", "Crestview, CA 94903"],
     re="Assessment before the January 20 hearing on characterization",
     body=["Dear Greg:",
           "You asked for my candid assessment before the hearing on the character of Hale Properties.",
           "The promissory note your parents' lawyer prepared names both you and Natalie as borrowers, and the trust's payment records show it was repaid from rents, with interest, by 2019. Your father's declaration that the note was a formality will be tested on cross-examination against those documents. In my judgment the Court is more likely than not to find the buildings are community property.",
           "If the Court so finds, the realistic range for an equalizing payment to Natalie is $3,200,000 to $3,700,000, plus reimbursement of one-half of the $187,400 Meridian has traced to Ms. Royce and VR Wellness, and the $61,000 in the Bayview account, which the Court may award entirely to Natalie.",
           "I recommend that we make a settlement proposal before the hearing."], sign="Brent Calder"),
dict(id="W235", date="2025-02-20", author="LF", kind="letter", to=["Natalie Marie Hale", "c/o Coldwell Ridge Realty", "900 Shoreline Boulevard", "Laurel Bay, CA 94901"],
     re="What to expect in your case",
     body=["Dear Natalie:",
           "Thank you for the written account you sent me. It is very helpful, and I know it was not easy to write.",
           "Custody. Based on what you have told me, the most likely outcome is joint legal custody and primary physical custody to you, with Greg having alternating weekends and a midweek visit. Westbrook uses recommending counseling, so the mediator's report will matter a great deal. Be calm, child-focused and specific.",
           "Support. Greg's request for spousal support from you is unlikely to succeed. His parents' monthly payments of about $15,000 can be treated as income, and the court can impute income to him based on his ability to work.",
           "The buildings. If the 2011 note was signed by both of you and repaid from rents, the buildings are very likely community property, and your thirteen years of unpaid management strengthens your position further.",
           "The house. You may be able to keep the house through a buyout or a deferred sale order for the girls. The value will be disputed, and each side will hire an appraiser.",
           "Cost. Cases like this, with forensic accountants and appraisers, often cost $75,000 to $150,000 per side. I will do my best to keep your costs down."], sign="Martin Linden"),
dict(id="W236", date="2025-09-30", author="RP", kind="memo", frm="Reyes Prescott LLP", to="Natalie Hale", cc="Diana Reyes; Thomas Prescott; Marcus Bell",
     re="Case assessment after review of the file",
     body=["## WHERE THE CASE STANDS",
           "We have now reviewed the complete file received from Linden Family Law. The temporary custody order is favorable and consistent with the Family Court Services recommendation. Discovery on the business card charges was compelled in August, and Petitioner has produced eighteen months of statements.",
           "## LIKELY OUTCOMES",
           "Custody: primary physical custody to you is likely to continue. The school dispute is likely to be resolved in favor of St. Brigid, given the children's history there and Olivia's wishes.",
           "Hale Properties: the promissory note and payment history make a separate property finding unlikely. We expect the Court to find the buildings community property.",
           "Reimbursement: the $187,400 traced by Meridian is very likely recoverable. The VR Wellness accounts may show more, and the subpoenas we served on September 26 are designed to find out.",
           "Spousal support: Petitioner's request is unlikely to succeed.",
           "## BUDGET",
           "We estimate fees and costs of $180,000 to $240,000 through trial, including experts. Changing counsel mid-case adds the cost of our review of the file and of bringing a new team up to speed."]),
dict(id="W237", date="2026-01-26", author="RP", kind="letter", to=["Natalie Marie Hale", "c/o Coldwell Ridge Realty", "900 Shoreline Boulevard", "Laurel Bay, CA 94901"],
     re="Settlement evaluation before the Mandatory Settlement Conference",
     body=["Dear Natalie:",
           "With the Court's ruling of January 20 that Hale Properties is community property, your position at the settlement conference on January 29 is strong.",
           "Our evaluation of a trial outcome: an equalizing payment to you of $3,300,000 to $3,600,000; reimbursement of $93,700 (one-half of $187,400) and an award of the $61,000 Bayview account to you; the house at $2,300,000 to $2,450,000; no spousal support to Greg; primary physical custody to you with the Family Court Services holiday schedule; St. Brigid through eighth grade.",
           "A trial would cost an additional $60,000 to $90,000. We recommend accepting a settlement within the ranges above."], sign="Diana Reyes"),
]

DOCS += [
dict(id="W238", date="2025-10-15", author="CLIENT_W", kind="email", frm="Natalie Hale <natalie.hale.realtor@example.com>", to="Diana Reyes <dreyes@reyesprescott.example>",
     sent="Wed, Oct 15, 2025, 10:31 PM", subject="It's MY business",
     body=["Diana,",
           "I read Greg's responsive declaration three times. He says the buildings are his because his parents put up the money, and now his lawyer says that at the very least half is his because he 'participated in management.' Do you know what his participation was? On the first of the month he drove to the leasing office at Crestview Gardens and picked up the rent checks that I had already logged. That's it. Once a month.",
           "I practically lived in those offices. I had a desk at Crestview Gardens and a desk at my real estate office and I went back and forth between them twelve hours a day for thirteen years. I signed every lease. I went to every eviction. I know every tenant's name.",
           "He never worked a day. Not in the buildings and not anywhere else. Why is it a 'family business' when I'm the only one in the family who worked in it? It's my business. I built it. I want the court to know that.",
           "Natalie"]),
dict(id="W239", date="2025-10-17", author="RP", kind="letter", to=["Natalie Marie Hale", "c/o Coldwell Ridge Realty", "900 Shoreline Boulevard", "Laurel Bay, CA 94901"],
     re="Privileged and confidential - Your rights in Hale Properties LLC",
     body=["Dear Natalie:",
           "Thank you for your email of October 15. I want to explain, privately and plainly, how a California court will look at the buildings, because it is not quite the way either you or Greg sees it.",
           "In California, what matters is not who did the work but when the property was acquired and with what. Earnings and property acquired by either spouse during the marriage are community property, owned one-half by each spouse, regardless of which spouse earned them or worked for them. That is true of the buildings, and it is equally true of your real estate commissions and your real estate business. The court will not award the buildings to you alone because you worked and Greg did not, just as it would not award your commissions to Greg if the roles were reversed.",
           "Your sixty-hour weeks still matter a great deal. First, they defeat Greg's separate property claim: even if some of the money could be traced to his parents, the growth of the business came from your labor, and that growth belongs to the community. Second, they support our position on spousal support and imputed income. Third, they are powerful facts on credibility, the house, and the children.",
           "Greg's claim that half is his because he collected rent once a month is also not the law. He would receive one-half because the buildings are community property, not because of anything he did. His real goal is more than half, through his separate property claim, and that is the claim we are going to defeat.",
           "The likely outcome: the buildings are found to be community property and divided equally, with Greg ordered to account for the money spent on Ms. Royce. I know that half of something you built alone feels unfair. It is the law, and it is a far better result than the sixty percent Greg is asking for."], sign="Diana Reyes"),
dict(id="H35", date="2025-10-20", author="CLIENT_H", kind="email", frm="Greg Hale <ghale.properties@example.com>", to="Brent Calder <bcalder@caldervoss.example>",
     sent="Mon, Oct 20, 2025, 7:12 AM", subject="Natalie claims the buildings are HERS",
     body=["Brent,",
           "Natalie is telling everyone the buildings are hers because she 'ran' them. That's ridiculous. I went to the buildings on the first of every month and collected the rent. Every month for thirteen years. I dealt with the banks. My family put up every dollar to start it.",
           "At the very least half of it is mine, right? And with my parents' money it should be more. She can't just take my family's company because she answered tenant calls.",
           "Greg"]),
dict(id="H36", date="2025-10-22", author="CV", kind="letter", to=["Gregory Hale", "22 Ridgeline Court", "Crestview, CA 94903"],
     re="Privileged and confidential - Your rights in Hale Properties LLC",
     body=["Dear Greg:",
           "You asked whether at least half of Hale Properties is yours because you collected the rent each month. I want to be direct with you about how the court will analyze this.",
           "Whether you collected rent, or Natalie ran the leasing office, does not decide who owns the buildings. In California, property acquired during the marriage is community property, owned one-half by each of you, no matter which spouse did the work. If the court finds the buildings are community property, you will receive one-half, not because of the rent collection, but because the law divides community property equally. Natalie will not receive all of it because she did more of the work.",
           "The only route to more than one-half is your separate property claim based on your parents' 2011 money. That claim depends on the documents. The note is signed by both of you as borrowers and was repaid from rents. Unless there is evidence that your parents made a gift to you alone, that claim is weak, and the court may find the entire business is community.",
           "You should also understand that Natalie's management of the buildings for thirteen years is a strong fact for her even on the separate property issue. If any part of the business were separate, the court would allocate the growth produced by her labor to the community.",
           "My advice: we should not argue that the buildings are 'family' property because you collected rent. That argument will not help and may hurt your credibility. We should focus on the 2011 documents and on reaching a settlement that protects your interest in managing the buildings going forward."], sign="Brent Calder"),
dict(id="H37", date="2025-12-12", author="CV", kind="pleading", title=["DECLARATION OF GREGORY ALAN HALE", "RE: HIS ROLE IN HALE PROPERTIES LLC"], hearing="Date: January 20, 2026 | Time: 8:30 a.m. | Dept.: 4",
     party="Petitioner", decl="GREGORY ALAN HALE", attach=[("A", "Petitioner's written account for counsel", ["R-GSTORY"])],
     body=["I, Gregory Alan Hale, declare:",
           "1. I am the Petitioner in this case. I have personal knowledge of the facts in this declaration and could testify to them if called as a witness.",
           "2. I found each of the four buildings, negotiated each purchase, and handled every relationship with the lenders. On the first of every month for thirteen years I went to the leasing office at Crestview Gardens, collected the rent, and took the deposits to the bank.",
           "3. Natalie handled leasing and tenant calls. She also had a full-time real estate career, which always came first for her. The day-to-day maintenance was done by the company's maintenance staff.",
           "4. The company exists because my parents provided the money to start it. It is my family's company."]),
]
