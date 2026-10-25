"""Time entries for the three fictional firms. One line per entry:
date | timekeeper | hours | description | document id (the paper the entry produced, if any)
Expense lines: date | EXP | amount | description | markup%  (markup applied by the firm)
Rates change on 2026-01-01 for Calder & Voss and Reyes Prescott."""

RATES_2026 = {"BC": 850, "HV": 995, "ET": 495, "RD": 265, "DR": 950, "TP": 995, "MB": 525, "JO": 285}

CV = """
2025-01-03|BC|1.5|Initial consultation with client re dissolution, custody and Hale Properties.|
2025-01-03|RD|0.4|Open new matter; conflict check; prepare engagement letter.|
2025-01-06|BC|0.3|Review email from client re choice of court.|
2025-01-07|BC|1.2|Research venue options for dissolution filing; residency requirements; county family law procedures.|
2025-01-07|ET|2.4|Research re venue, recommending vs. non-recommending mediation practices in Westbrook and Harbor counties; peremptory challenge procedure.|
2025-01-07|BC|0.6|Draft email to client re venue options with pros and cons.|H02
2025-01-07|HV|0.3|Review email to client re venue.|
2025-01-08|BC|0.5|Telephone call with client re venue options and timing of filing.|
2025-01-08|HV|0.4|Conference with B. Calder re venue strategy.|
2025-01-08|BC|0.4|Conference with H. Voss re venue strategy.|
2025-01-09|BC|0.3|Review email from client re judge assignment and filing first.|
2025-01-09|RD|0.8|Verify client's residency dates; calendar three-month residency date for Harbor County.|
2025-01-10|ET|3.1|Draft memorandum to client re venue options, county comparison and peremptory challenge.|H04
2025-01-10|BC|0.8|Review and revise memorandum re venue.|H04
2025-01-10|HV|0.3|Review memorandum re venue.|
2025-01-13|BC|0.6|Telephone call with client re venue memo; client questions re Judge Albright.|
2025-01-14|BC|0.4|Draft email to client re peremptory challenge.|H05
2025-01-14|HV|0.2|Review email to client re peremptory challenge.|
2025-01-21|ET|2.6|Research re characterization of business funded by parent advances; tracing; Pereira and Van Camp apportionment.|
2025-01-24|ET|1.8|Prepare draft Petition and attachments.|H06
2025-01-27|BC|0.7|Review and revise Petition.|H06
2025-01-28|RD|1.2|Prepare Summons and UCCJEA declaration.|H07
2025-01-28|RD|0.6|Prepare UCCJEA declaration.|H08
2025-01-31|RD|0.3|Prepare monthly invoice.|
2025-02-03|BC|0.5|Meeting with client to sign Petition; review standard restraining orders.|
2025-02-03|RD|0.8|E-file Petition, Summons and UCCJEA declaration; arrange service.|
2025-02-04|ET|0.4|Review case assignment notice; calendar 15-day peremptory challenge deadline.|
2025-02-04|BC|0.4|Analyze assignment to Dept. 4; email to client re peremptory challenge decision.|
2025-02-04|HV|0.3|Conference with B. Calder re Dept. 4 assignment.|
2025-02-04|BC|0.3|Conference with H. Voss re Dept. 4 assignment.|
2025-02-10|RD|0.6|Prepare and file proof of service of summons.|H09
2025-02-14|BC|0.4|Telephone call with client re service and next steps.|
2025-02-24|BC|0.3|Telephone call with client.|
2025-02-28|RD|0.3|Prepare monthly invoice.|
2025-03-05|BC|0.4|Review Response and letter from opposing counsel re preservation of records.|
2025-03-05|HV|0.3|Review Response and preservation letter.|
2025-03-06|BC|0.5|Email and telephone call with client re preservation obligations; Hale Properties records.|
2025-03-07|ET|3.4|Research re temporary spousal support; gifts from parents as income; property control orders.|
2025-03-10|ET|4.2|Draft Request for Order and declaration of client re custody, support, property control and fees.|H11
2025-03-11|BC|1.8|Revise declaration; telephone call with client re facts.|H11
2025-03-12|ET|1.6|Prepare Request for Order form and Income and Expense Declaration.|H10
2025-03-12|ET|1.4|Prepare Income and Expense Declaration.|H12
2025-03-13|BC|1.1|Finalize declaration and Income and Expense Declaration with client.|H12
2025-03-13|HV|0.6|Review Request for Order papers.|
2025-03-14|RD|0.8|E-file Request for Order papers; serve opposing counsel.|
2025-03-31|RD|0.3|Prepare monthly invoice.|
2025-04-03|BC|1.2|Review Responsive Declaration, client declaration and memorandum re spousal support.|
2025-04-03|ET|1.2|Review Responsive Declaration, client declaration and memorandum re spousal support.|
2025-04-03|HV|0.5|Review opposition papers.|
2025-04-07|BC|0.8|Telephone call with client re opposition; reply strategy.|
2025-04-10|ET|3.6|Draft reply declaration.|H13
2025-04-14|BC|1.4|Revise reply declaration; email to client.|H13
2025-04-16|RD|0.6|E-file reply declaration.|
2025-04-22|BC|3.5|Prepare for hearing on Request for Order; outline argument; review all papers.|
2025-04-22|ET|2.8|Prepare hearing binder and argument outline.|
2025-04-24|BC|4.5|Attend hearing on Request for Order, including travel and wait time; conference with client after hearing.|
2025-04-24|ET|4.5|Attend hearing on Request for Order.|
2025-04-25|BC|0.6|Review Findings and Order After Hearing; email to client.|
2025-04-30|RD|0.3|Prepare monthly invoice.|
2025-05-01|RD|2.4|Prepare Schedule of Assets and Debts and Declaration of Disclosure.|H14
2025-05-01|BC|0.7|Review Schedule of Assets and Debts with client.|H14
2025-05-16|BC|0.8|Review special interrogatories and requests for production; email to client.|
2025-05-16|ET|0.8|Review special interrogatories and requests for production.|
2025-05-16|HV|0.4|Review discovery requests.|
2025-05-30|RD|0.3|Prepare monthly invoice.|
2025-06-09|ET|5.2|Draft responses to special interrogatories, set one.|H15
2025-06-12|BC|1.6|Revise responses to special interrogatories; telephone call with client.|H15
2025-06-16|RD|0.5|Serve discovery responses.|
2025-06-26|BC|0.6|Review meet and confer letter; email to client.|
2025-06-26|HV|0.3|Review meet and confer letter.|
2025-06-30|RD|0.3|Prepare monthly invoice.|
2025-07-01|ET|1.8|Draft response to meet and confer letter.|H16
2025-07-02|BC|0.6|Revise and send meet and confer response.|H16
2025-07-21|BC|0.9|Review motion to compel; email to client.|
2025-07-21|ET|0.9|Review motion to compel.|
2025-07-21|HV|0.4|Review motion to compel.|
2025-07-31|RD|0.3|Prepare monthly invoice.|
2025-08-06|ET|4.8|Draft opposition to motion to compel.|
2025-08-08|BC|1.5|Revise opposition to motion to compel.|
2025-08-21|BC|3.8|Attend hearing on motion to compel, including travel and wait time.|
2025-08-21|ET|3.8|Attend hearing on motion to compel.|
2025-08-22|BC|0.5|Email to client re order compelling responses and sanctions.|
2025-08-29|RD|0.3|Prepare monthly invoice.|
2025-09-02|ET|3.5|Prepare further responses to special interrogatories per court order.|
2025-09-04|BC|0.8|Revise further responses; telephone call with client.|
2025-09-10|BC|0.4|Review substitution of attorney; email to client re new opposing counsel.|
2025-09-29|BC|1.1|Review deposition subpoenas to First Coastal Bank and V. Royce; telephone call with client.|
2025-09-29|HV|0.5|Review subpoenas; conference re strategy.|
2025-09-30|RD|0.3|Prepare monthly invoice.|
2025-10-03|BC|1.4|Review Request for Order re school, custody evaluation and deferred sale; telephone call with client.|
2025-10-03|ET|1.4|Review Request for Order re school, custody evaluation and deferred sale.|
2025-10-06|BC|0.8|Telephone call with counsel for V. Royce re subpoenas; coordinate positions.|
2025-10-14|ET|4.6|Draft responsive declaration re school, deferred sale and custody evaluation.|H17
2025-10-17|BC|2.2|Revise responsive declaration; telephone call with client re school and house.|H17
2025-10-20|BC|1.8|Draft settlement proposal re residence and division of assets.|H18
2025-10-21|HV|0.8|Review and revise settlement proposal.|H18
2025-10-23|RD|0.6|E-file responsive declaration.|
2025-10-31|BC|0.5|Review rejection of settlement proposal; email to client.|
2025-10-31|RD|0.3|Prepare monthly invoice.|
2025-11-06|BC|2.0|Attend hearing on motion to quash (observe), including travel.|
2025-11-07|ET|3.8|Research re long-term spousal support factors; marital standard of living.|
2025-11-10|ET|2.8|Draft Request for Order and declaration re long-term spousal support.|H19
2025-11-12|BC|1.0|Revise declaration re spousal support; telephone call with client.|H19
2025-11-13|BC|4.0|Attend hearing on school, custody evaluation and deferred sale, including travel and wait time.|
2025-11-13|ET|4.0|Attend hearing on school, custody evaluation and deferred sale.|
2025-11-14|RD|0.6|E-file Request for Order re spousal support.|
2025-11-21|BC|1.2|Review appraisal of residence by Westbrook Appraisal Group; compare to Pacific Valuation appraisal.|
2025-11-21|ET|1.2|Review Westbrook Appraisal Group report.|
2025-11-28|RD|0.3|Prepare monthly invoice.|
2025-12-05|BC|1.5|Review responsive declaration re spousal support, vocational evaluation request; email to client.|
2025-12-05|HV|0.6|Review responsive declaration re spousal support.|
2025-12-12|BC|2.4|Review Meridian supplemental report and reimbursement claim; telephone call with client re Bayview Credit Union account.|
2025-12-12|HV|1.0|Review supplemental report and reimbursement claim; conference re exposure.|
2025-12-18|BC|4.2|Attend hearing on spousal support, including travel and wait time.|
2025-12-18|ET|4.2|Attend hearing on spousal support.|
2025-12-31|RD|0.3|Prepare monthly invoice.|
2026-01-08|ET|3.2|Draft Mandatory Settlement Conference statement.|H20
2026-01-12|BC|1.2|Revise settlement conference statement.|H20
2026-01-12|HV|1.1|Review settlement conference statement.|
2026-01-29|BC|6.5|Attend mandatory settlement conference, including travel.|
2026-01-29|ET|6.5|Attend mandatory settlement conference.|
2026-01-30|RD|0.3|Prepare monthly invoice.|
2026-02-10|ET|5.4|Draft Marital Settlement Agreement.|H21
2026-02-12|BC|3.6|Revise Marital Settlement Agreement; telephone call with client.|H21
2026-02-13|HV|1.4|Review Marital Settlement Agreement.|H21
2026-02-18|BC|1.2|Review comments on MSA from opposing counsel; revise.|H21
2026-02-24|BC|0.8|Meeting with client to sign MSA.|
2026-02-27|RD|0.3|Prepare monthly invoice.|
2026-03-04|RD|2.2|Prepare Judgment and attachments.|H22
2026-03-05|BC|0.6|Review Judgment.|H22
2026-03-12|RD|0.8|Prepare Notice of Entry of Judgment; serve.|H23
2026-03-12|BC|0.5|Email to client re entry of judgment; close file.|
2026-03-13|RD|0.3|Prepare final invoice.|
2025-02-03|EXP|435.00|Filing fee, Petition.|0
2025-03-14|EXP|60.00|Filing fee, Request for Order.|0
2025-02-10|EXP|185.00|Bayline Process Service.|0
2025-11-20|EXP|3600.00|Pacific Valuation, appraisal of residence.|10
2025-08-25|EXP|2500.00|Sanctions ordered 08/21/2025 (paid by firm, billed to client).|0
"""

LF = """
2025-02-11|ML|1.2|Initial consultation with client.|
2025-02-12|KP|0.4|Open matter; prepare engagement letter.|W101
2025-02-12|ML|0.5|Review and revise engagement letter.|W101
2025-02-14|ML|0.8|Review Petition, Summons and UCCJEA declaration.|
2025-02-18|ML|0.4|Telephone call with client re Petition.|
2025-02-26|ML|1.8|Draft Response.|W102
2025-02-28|KP|0.2|Prepare monthly statement.|
2025-03-04|ML|0.6|Review Response with client.|W102
2025-03-05|ML|0.7|Draft letter to opposing counsel re representation and preservation.|W103
2025-03-05|KP|0.6|File Response with the court.|
2025-03-05|KP|0.4|Serve Response.|
2025-03-17|ML|1.2|Review Request for Order, declaration and Income and Expense Declaration.|
2025-03-18|ML|0.5|Telephone call with client re Request for Order.|
2025-03-19|ML|0.2|Email to client.|
2025-03-20|ML|0.2|Email to client.|
2025-03-24|ML|2.8|Research re imputation of income; regular gifts as income for support.|
2025-03-31|KP|0.2|Prepare monthly statement.|
2025-03-27|ML|3.6|Draft declaration of client in response to Request for Order.|W105
2025-03-28|ML|3.2|Draft memorandum of points and authorities re spousal support.|W106
2025-03-31|ML|1.0|Telephone call with client re declaration.|W105
2025-04-01|ML|1.4|Prepare Responsive Declaration and client's Income and Expense Declaration.|W104
2025-04-02|KP|0.8|File and serve Responsive Declaration, declaration and memorandum.|
2025-04-17|ML|0.8|Review reply declaration.|
2025-04-22|ML|3.0|Prepare for hearing.|
2025-04-24|ML|3.8|Attend hearing on Request for Order, including travel and wait time.|
2025-04-25|ML|0.4|Email to client re Findings and Order After Hearing.|
2025-04-30|KP|0.2|Prepare monthly statement.|
2025-04-29|ML|1.6|Prepare Schedule of Assets and Debts and Declaration of Disclosure.|W107
2025-05-01|KP|0.4|Serve Declaration of Disclosure.|
2025-05-08|ML|2.4|Draft special interrogatories, set one.|W108
2025-05-09|ML|2.0|Draft requests for production, set one.|W109
2025-05-15|KP|0.3|Serve discovery.|
2025-05-21|ML|0.2|Email to client.|
2025-05-27|ML|0.2|Email to client.|
2025-05-30|KP|0.2|Prepare monthly statement.|
2025-06-02|ML|0.8|Draft retention letter to Meridian Forensic Accounting.|W111
2025-06-04|ML|1.0|Conference with L. Hsu re scope of forensic review.|
2025-06-17|ML|0.9|Review responses to special interrogatories.|
2025-06-24|ML|1.6|Draft meet and confer letter.|W110
2025-06-27|ML|0.2|Email to client.|
2025-06-30|KP|0.2|Prepare monthly statement.|
2025-07-03|ML|0.4|Review response to meet and confer letter.|
2025-07-14|ML|4.2|Draft motion to compel further responses and request for sanctions.|W112
2025-07-16|ML|1.1|Revise motion to compel.|W112
2025-07-18|KP|0.6|File and serve motion to compel.|
2025-07-31|KP|0.2|Prepare monthly statement.|
2025-08-11|ML|0.8|Review opposition to motion to compel.|
2025-08-11|ML|1.2|Review preliminary findings from Meridian Forensic Accounting.|
2025-08-15|ML|0.6|Review client email; draft response re subpoena of third party.|W114
2025-08-15|ML|1.6|Research re subpoena of third-party bank records; constitutional right of financial privacy.|
2025-08-20|ML|0.2|Review client email.|
2025-08-21|ML|3.6|Attend hearing on motion to compel, including travel and wait time.|
2025-08-22|ML|0.4|Draft email to client re subpoena.|W116
2025-08-22|ML|0.2|Email to client re order on motion to compel.|
2025-08-29|KP|0.2|Prepare monthly statement.|
2025-09-02|ML|0.5|Review client's termination email; conference with K. Park re file transfer.|
2025-09-11|ML|0.6|Draft letter to successor counsel re substitution and outstanding balance.|W119
2025-09-17|ML|0.8|Review ex parte application for order substituting attorney; prepare opposition argument.|
2025-09-18|ML|1.8|Attend ex parte hearing re substitution of attorney, including travel and wait time.|
2025-09-19|ML|1.0|Review file in preparation for transfer to successor counsel.|
2025-09-19|KP|2.5|Copy and organize client file for transfer to successor counsel.|
2025-09-22|KP|0.6|Deliver client file to Reyes Prescott LLP.|
2025-09-26|ML|0.6|Prepare final statement and notice of right to fee arbitration.|W118
2025-09-26|KP|0.2|Prepare final statement.|
2025-02-26|EXP|435.00|Filing fee, Response.|0
2025-07-18|EXP|60.00|Filing fee, motion to compel.|0
"""

RP = """
2025-09-08|DR|1.5|Initial consultation with client re change of counsel; review status.|
2025-09-08|DR|0.6|Prepare engagement agreement.|W201
2025-09-09|JO|0.4|Prepare substitution of attorney.|W202
2025-09-09|DR|0.5|Draft letter to prior counsel re substitution and client file.|W203
2025-09-12|DR|0.4|Review letter from prior counsel refusing to sign substitution; telephone call with client.|
2025-09-15|MB|3.2|Research re substitution of attorney without consent of former attorney; Code Civ. Proc. section 284; draft ex parte application.|W221
2025-09-15|MB|1.6|Draft declaration of D. Reyes in support of ex parte application.|W222
2025-09-15|MB|0.4|Draft declaration of client.|W223
2025-09-16|DR|1.2|Revise ex parte application and declarations.|W221
2025-09-16|JO|0.6|Prepare proposed order.|W224
2025-09-16|DR|0.4|Give ex parte notice to prior counsel and opposing counsel.|
2025-09-16|JO|0.8|File ex parte application.|
2025-09-18|DR|2.0|Attend ex parte hearing re substitution of attorney, including travel and wait time.|
2025-09-18|MB|2.0|Attend ex parte hearing re substitution of attorney.|
2025-09-23|DR|9.5|Review entire client file received from prior counsel.|
2025-09-24|MB|14.0|Review entire client file received from prior counsel; prepare chronology.|
2025-09-25|TP|3.0|Review client file; conference re strategy.|
2025-09-25|DR|1.5|Conference with T. Prescott and M. Bell re case strategy.|
2025-09-25|MB|1.5|Conference with T. Prescott and D. Reyes re case strategy.|
2025-09-25|TP|1.5|Conference with D. Reyes and M. Bell re case strategy.|
2025-09-18|DR|1.2|Conference with L. Hsu re preliminary findings and VR Wellness transfers.|
2025-09-18|MB|1.2|Conference with L. Hsu re preliminary findings.|
2025-09-19|MB|4.8|Research re third-party subpoenas for bank records; consumer notice; right of financial privacy.|
2025-09-23|MB|2.6|Draft deposition subpoena for business records, Attachment 3 and notice to consumer.|W204
2025-09-23|MB|1.4|Draft Attachment 3 to subpoena.|W205
2025-09-23|JO|0.8|Prepare notice to consumer.|W206
2025-09-24|JO|0.6|Prepare deposition subpoena for personal appearance of V. Royce.|W207
2025-09-25|DR|0.6|Review and revise subpoenas.|W205
2025-09-26|JO|1.2|Arrange service of subpoenas and notice to consumer.|
2025-09-29|DR|0.3|Prepare monthly statement.|
2025-09-30|JO|0.4|Prepare monthly statement.|
2025-09-26|MB|3.5|Research re legal custody disputes over school choice; deferred sale of home; custody evaluations.|
2025-09-29|MB|5.6|Draft Request for Order and client declaration re school, custody evaluation and deferred sale.|W211
2025-09-30|DR|2.4|Revise client declaration; telephone call with client.|W211
2025-10-01|MB|1.0|Prepare Request for Order form.|W210
2025-10-02|JO|0.8|File and serve Request for Order.|
2025-10-13|DR|1.4|Review motion to quash and request for protective order.|
2025-10-13|MB|1.4|Review motion to quash.|
2025-10-13|TP|0.8|Review motion to quash; conference re response.|
2025-10-15|MB|6.4|Research re privacy balancing for third-party financial records; Family Code section 1101 remedies.|
2025-10-20|MB|5.2|Draft opposition to motion to quash.|W208
2025-10-21|MB|2.4|Draft declaration of L. Hsu.|W209
2025-10-22|DR|2.2|Revise opposition and Hsu declaration; conference with L. Hsu.|W208
2025-10-23|TP|0.8|Review opposition to motion to quash.|W208
2025-10-24|JO|0.8|File and serve opposition.|
2025-10-24|DR|1.6|Review responsive declaration re school and deferred sale; review settlement proposal.|
2025-10-24|MB|1.6|Review responsive declaration and settlement proposal.|
2025-10-28|DR|1.2|Draft response to settlement proposal.|W212
2025-10-31|JO|0.4|Prepare monthly statement.|
2025-11-03|DR|0.4|Draft retention letter to appraisers.|W213
2025-11-05|DR|3.8|Prepare for hearing on motion to quash.|
2025-11-05|MB|3.2|Prepare hearing binder for motion to quash.|
2025-11-06|DR|3.5|Attend hearing on motion to quash, including travel and wait time.|
2025-11-06|MB|3.5|Attend hearing on motion to quash.|
2025-11-06|TP|3.5|Attend hearing on motion to quash.|
2025-11-10|DR|4.5|Take deposition of V. Royce.|
2025-11-10|MB|4.5|Attend deposition of V. Royce.|
2025-11-11|MB|3.0|Research re need-based attorney's fees; prepare FL-319 and FL-158.|W214
2025-11-12|DR|1.6|Prepare for hearing on school, custody evaluation and deferred sale.|
2025-11-13|DR|4.0|Attend hearing on school, custody evaluation and deferred sale, including travel and wait time.|
2025-11-13|MB|4.0|Attend hearing on school, custody evaluation and deferred sale.|
2025-11-14|JO|0.8|File and serve request for attorney's fees.|
2025-11-17|DR|1.8|Review Request for Order re long-term spousal support.|
2025-11-17|MB|1.8|Review Request for Order re long-term spousal support.|
2025-11-21|DR|1.4|Review appraisal reports for residence.|
2025-11-21|MB|1.4|Review appraisal reports for residence.|
2025-11-25|JO|0.6|Review and process Meridian invoice.|
2025-11-28|JO|0.4|Prepare monthly statement.|
2025-11-28|DR|0.5|Review monthly statement.|
2025-12-02|MB|3.6|Draft responsive declaration and memorandum re spousal support, vocational evaluation and Gavron warning.|W215
2025-12-03|DR|1.4|Revise memorandum re spousal support.|W215
2025-12-04|JO|0.8|File and serve responsive declaration.|
2025-12-05|DR|1.2|Review custody evaluation summary; telephone call with client.|
2025-12-05|MB|1.2|Review custody evaluation summary.|
2025-12-10|DR|1.8|Review Meridian supplemental report; conference with L. Hsu.|
2025-12-10|MB|1.8|Review Meridian supplemental report.|
2025-12-11|MB|5.8|Draft claim for reimbursement for breach of fiduciary duty.|W216
2025-12-12|DR|2.2|Revise reimbursement claim.|W216
2025-12-17|DR|3.2|Prepare for hearing on spousal support.|
2025-12-18|DR|4.2|Attend hearing on spousal support, including travel and wait time.|
2025-12-18|MB|4.2|Attend hearing on spousal support.|
2025-12-31|JO|0.4|Prepare monthly statement.|
2025-12-31|DR|0.5|Review monthly statement.|
2026-01-07|DR|1.6|Review vocational evaluation report.|
2026-01-07|MB|1.6|Review vocational evaluation report.|
2026-01-09|MB|4.2|Draft Mandatory Settlement Conference statement.|W217
2026-01-13|DR|1.6|Revise settlement conference statement.|W217
2026-01-14|TP|0.8|Review settlement conference statement.|W217
2026-01-16|DR|1.4|Review Petitioner's settlement conference statement.|
2026-01-16|MB|1.4|Review Petitioner's settlement conference statement.|
2026-01-29|DR|6.5|Attend mandatory settlement conference, including travel.|
2026-01-29|MB|6.5|Attend mandatory settlement conference.|
2026-01-29|TP|6.5|Attend mandatory settlement conference.|
2026-01-30|JO|0.4|Prepare monthly statement.|
2026-01-30|DR|0.5|Review monthly statement.|
2026-01-21|MB|6.2|Draft trial brief.|W218
2026-01-27|DR|2.4|Revise trial brief.|W218
2026-01-28|TP|1.0|Review trial brief.|W218
2026-01-30|JO|2.6|Prepare witness and exhibit list; assemble trial exhibits.|W219
2026-02-02|JO|1.2|File and serve trial brief and witness and exhibit list.|
2026-02-05|DR|2.4|Trial preparation; outline direct examination of L. Hsu.|
2026-02-06|MB|6.8|Trial preparation; prepare exhibit binders and cross-examination outline.|
2026-02-16|DR|1.8|Review draft Marital Settlement Agreement.|
2026-02-16|MB|1.8|Review draft Marital Settlement Agreement.|
2026-02-17|DR|1.0|Draft comments on Marital Settlement Agreement.|W220
2026-02-24|DR|0.8|Meeting with client to sign MSA.|
2026-02-27|JO|0.4|Prepare monthly statement.|
2026-02-27|DR|0.5|Review monthly statement.|
2026-03-11|DR|0.5|Review Judgment and Notice of Entry; email to client; close file.|
2026-03-13|JO|0.4|Prepare final statement.|
2025-09-26|EXP|450.00|Bayline Process Service, subpoenas.|10
2025-11-10|EXP|1850.00|Laurel Bay Court Reporters, deposition of V. Royce.|10
2025-11-25|EXP|28400.00|Meridian Forensic Accounting, invoice 2025-114.|10
2025-11-20|EXP|3800.00|Westbrook Appraisal Group, residential appraisal.|10
2025-12-08|EXP|14500.00|Summit Commercial Appraisal, appraisal of four apartment buildings.|10
2025-12-15|EXP|19600.00|Meridian Forensic Accounting, invoice 2025-139.|10
2026-01-05|EXP|6500.00|Sandra Mills, vocational evaluation.|10
2025-11-14|EXP|60.00|Filing fee, request for attorney's fees.|0
"""

# client payments and trust activity: (date, kind, amount, note)
#   kinds: trust_in (retainer deposited to trust), paid (payment applied to invoices),
#          missing (payment the client made that the firm never credited)
PAY = {
    "CV": [("2025-01-03", "trust_in", 15000.00, "Retainer"),
           *[(d, "paid_all", 0, "Wire from client, prior statement paid in full") for d in
             ("2025-02-10", "2025-03-10", "2025-04-10", "2025-05-09", "2025-06-10", "2025-07-10", "2025-08-08", "2025-09-10",
              "2025-10-10", "2025-11-10", "2025-12-10", "2026-01-09", "2026-02-10", "2026-03-10")]],
    "LF": [("2025-02-12", "trust_in", 7500.00, "Advance fee retainer"),
           ("2025-03-12", "paid_all", 0, "Check from client"),
           ("2025-04-11", "paid_all", 0, "Check from client"),
           ("2025-05-12", "paid_all", 0, "Check from client"),
           ("2025-06-10", "missing", 5000.00, "Check No. 4417 from client, replenishment of retainer (cleared 06/12/2025)"),
           ("2025-07-11", "paid", 3000.00, "Check from client"),
           ("2025-08-12", "paid", 3000.00, "Check from client")],
    "RP": [("2025-09-08", "trust_in", 25000.00, "Evergreen retainer"),
           *[(d, "evergreen", 0, "Statement paid from trust; client replenished trust to $25,000") for d in
             ("2025-10-10", "2025-11-10", "2025-12-10", "2026-01-09", "2026-02-10", "2026-03-10")],
           ("2026-03-20", "close", 0, "Final statement paid from trust; remaining trust balance refunded to client")],
}

CV += """
2025-01-03|BC|0.6|Review client's written notes re marriage and business.|
2025-01-17|ET|1.5|Research re characterization; draft memorandum to client re likely outcomes.|H33
2025-01-17|BC|1.0|Revise memorandum to client re likely outcomes custody, support, property.|H33
2025-03-12|ET|1.2|Draft proposed parenting plan.|H30
2025-03-12|RD|0.6|Assemble exhibits to Request for Order.|
2025-09-03|RD|6.5|Bates-stamp and prepare document production.|
2025-09-03|ET|4.2|Review documents for production; privilege review.|
2025-09-04|ET|3.0|Bates stamp and index production.|
2025-09-05|BC|1.0|Draft production letter.|H24
2025-10-20|BC|0.4|Review client email re ownership of buildings.|
2025-10-22|BC|1.2|Draft letter to client re rights in Hale Properties.|H36
2025-10-22|HV|0.5|Review letter to client re Hale Properties.|
2025-11-24|BC|0.9|Draft letter to opposing counsel re residence buyout and Watts credits.|H27
2025-12-03|BC|0.6|Review letter re residence; email to client.|
2025-12-08|BC|0.8|Review Pacific Valuation rebuttal.|
2025-12-10|ET|3.5|Draft declaration of Richard Hale; telephone calls with R. Hale.|H26
2025-12-11|ET|2.8|Draft client declaration re role in company.|H37
2025-12-12|ET|5.5|Draft memorandum re characterization.|H25
2025-12-14|BC|2.0|Revise memorandum re characterization.|H25
2025-12-14|HV|1.0|Review memorandum re characterization.|
2025-12-19|BC|1.2|Draft assessment letter to client.|H34
2026-01-06|BC|1.6|Review Respondent's characterization papers and declarations.|
2026-01-06|ET|1.6|Review Respondent's characterization papers and declarations.|
2026-01-06|HV|0.8|Review Respondent's characterization papers.|
2026-01-09|ET|2.6|Draft reply re characterization.|H29
2026-01-10|BC|0.9|Revise reply re characterization.|H29
2026-01-16|ET|3.6|Draft trial brief re residence and deferred sale.|H28
2026-01-19|BC|1.4|Revise trial brief re residence.|H28
2026-01-20|BC|6.0|Attend hearing on bifurcated issue of characterization, including travel and wait time.|
2026-01-20|ET|6.0|Attend hearing on bifurcated issue of characterization.|
2026-02-20|RD|1.4|Prepare holiday schedule attachment.|H31
2026-02-20|RD|1.2|Prepare custody order attachment.|H32
2026-02-21|BC|0.5|Review custody attachments.|H32
"""

LF += """
2025-02-14|ML|0.8|Review client's written account.|
2025-02-20|ML|1.4|Draft letter to client re what to expect.|W235
2025-03-26|ML|1.2|Draft proposed parenting plan.|W233
2025-03-31|KP|0.8|Assemble exhibits to responsive declaration.|
2025-04-08|ML|1.0|Prepare client for recommending counseling.|
2025-04-10|ML|0.6|Review Family Court Services report.|
2025-07-17|ML|1.2|Assemble exhibits to motion to compel.|
2025-08-15|ML|0.5|Review client's marked card statements.|
"""

RP += """
2025-09-11|DR|0.8|Review client's email and marked card statements.|
2025-09-11|MB|2.4|Review client's marked card statements; compare to Meridian schedules.|
2025-09-26|MB|7.5|Review Petitioner's document production HALE 000001-000108.|
2025-09-26|DR|4.0|Review Petitioner's document production.|
2025-09-29|JO|3.0|Index document production.|
2025-09-30|MB|2.6|Draft case assessment memo to client.|W236
2025-09-30|DR|1.8|Revise case assessment memo.|W236
2025-09-30|TP|0.8|Review case assessment memo.|
2025-10-16|DR|0.5|Review client email re ownership of buildings.|
2025-10-17|DR|1.6|Draft letter to client re rights in Hale Properties.|W239
2025-10-17|TP|0.5|Review letter to client.|
2025-10-22|MB|2.8|Prepare exhibits to opposition.|
2025-10-22|JO|1.5|Assemble and tab exhibits.|
2025-11-25|DR|0.6|Review letter re residence buyout.|
2025-12-01|DR|1.0|Draft response re residence.|W231
2025-12-11|MB|3.5|Review subpoenaed VR Wellness and Bayview statements.|
2025-12-11|DR|3.5|Review subpoenaed VR Wellness and Bayview statements.|
2025-12-11|JO|2.0|Prepare exhibits to reimbursement claim.|
2025-12-16|DR|1.6|Review Petitioner's characterization papers and R. Hale declaration.|
2025-12-16|MB|1.6|Review Petitioner's characterization papers and R. Hale declaration.|
2025-12-16|TP|0.8|Review characterization papers.|
2025-12-22|MB|3.4|Interview L. Ortega; draft declaration.|W228
2025-12-29|MB|5.8|Draft memorandum re characterization; Pereira and Van Camp.|W229
2026-01-02|DR|2.6|Draft client declaration re management of buildings.|W227
2026-01-03|DR|1.8|Revise characterization memorandum.|W229
2026-01-04|TP|1.2|Review characterization papers.|
2026-01-04|MB|1.4|Draft reply declaration re custody.|W234
2026-01-05|JO|1.2|File and serve characterization papers.|
2026-01-13|DR|1.4|Review Petitioner's reply.|
2026-01-13|MB|1.4|Review Petitioner's reply.|
2026-01-19|DR|4.0|Prepare for hearing on characterization.|
2026-01-20|DR|6.0|Attend hearing on bifurcated issue of characterization, including travel and wait time.|
2026-01-20|MB|6.0|Attend hearing on bifurcated issue of characterization.|
2026-01-20|TP|6.0|Attend hearing on bifurcated issue of characterization.|
2026-01-15|MB|3.2|Draft trial brief re residence and deferred sale.|W232
2026-01-17|DR|1.4|Revise trial brief re residence.|W232
2026-01-26|DR|1.2|Draft settlement evaluation letter to client.|W237
2026-01-30|MB|5.2|Bates stamp and tab trial exhibits 101-108.|
2026-01-30|DR|2.0|Review and organize trial exhibits.|
"""

# the client's near-daily calls: (firm, timekeeper, first day, last day, calls per week)
CALLS = [("LF", "ML", "2025-06-10", "2025-06-30", 2), ("LF", "ML", "2025-08-14", "2025-09-01", 5),
         ("RP", "DR", "2025-09-10", "2025-12-23", 3), ("RP", "MB", "2025-10-01", "2025-12-19", 1),
         ("CV", "BC", "2025-08-25", "2025-10-31", 1)]
CALL_DESC = {"W": ["Telephone conference with client re concerns.", "Lengthy telephone call with client re husband's affair and the children.",
                   "Telephone conference with client; client distressed re card statements.", "Call with client re status and concerns.",
                   "Telephone conference with client re Ms. Royce and children.", "Extended call with client re emotional concerns and next steps."],
             "H": ["Telephone conference with client re concerns.", "Call with client re Natalie's claims."]}

# per-word escalation: billed time on a paper = original words / typical pace x this multiplier (by firm and date)
PACE = {"pleading": 270, "memo": 270}           # words per hour; everything else 600
RAMP = {"CV": [("2025-04-01", 1.0), ("2025-07-01", 1.6), ("2025-10-01", 2.4), ("2026-01-01", 3.4), ("2099-01-01", 4.2)],
        "LF": [("2025-05-01", 1.0), ("2025-07-01", 1.7), ("2099-01-01", 2.6)],
        "RP": [("2025-10-01", 1.0), ("2025-11-01", 2.0), ("2026-01-01", 3.2), ("2099-01-01", 4.5)]}
