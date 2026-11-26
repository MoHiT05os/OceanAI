"""
Embedded standalone fallback data for Vercel Serverless environment.
Guarantees 100% reliability even when Vercel serverless lambda filesystem isolates api/ directory.
"""

HR_DOCUMENTS = {
    "Shore_Staff_Leave_Policy.txt": """# OCEAN SHIPPING GROUP - HR POLICY MANUAL
Document Code: POL-HR-SHORE-2024-V2
Applicability: Permanent Shore-Based Personnel Only (Excludes Seafarers and Offshore Vessel Crew)

## SECTION 1: ANNUAL LEAVE ENTITLEMENT
1.1 All permanent shore-based personnel are entitled to 25 days of paid annual leave per completed calendar year, accrued monthly at 2.08 days.
1.2 Up to a maximum of 5 days of unused annual leave may be carried over into the following calendar year. Any carried-over leave must be fully utilized before March 31 of that following year, after which it expires automatically.
1.3 If an official public holiday occurs during an employee's approved annual leave period, that day shall not be deducted from the employee's annual leave balance.

## SECTION 2: SICK LEAVE AND MEDICAL CERTIFICATION
2.1 Employees are allocated 10 paid sick days per calendar year.
2.2 For any illness lasting more than 3 consecutive working days, the employee is required to obtain and submit a formal medical certificate issued by a registered physician to the People Operations portal within 48 hours of return.
2.3 Sick leave cannot be converted into cash compensation upon separation.

## SECTION 3: PARENTAL AND MATERNITY LEAVE
3.1 Eligible female employees with a minimum of 12 months continuous service are entitled to 16 weeks of maternity leave paid at 100% full base pay.
3.2 Paternity leave is granted at 2 weeks of fully paid leave following the birth or formal adoption of a child.""",

    "Remote_Work_Guidelines.txt": """# OCEAN SHIPPING GROUP - REMOTE WORK POLICY
Document Code: POL-OPS-REMOTE-2024-V1
Applicability: Shore Staff Eligible for Hybrid or Remote Work

## SECTION 1: CORE HOURS AND COLLABORATION
1.1 Shore employees approved for remote telecommuting must maintain active presence during core collaboration hours from 10:00 AM to 3:00 PM local time on Microsoft Teams and Slack.
1.2 Scheduled team meetings and departmental town halls taking place during core hours are mandatory.

## SECTION 2: TELECOMMUTING STIPENDS AND EQUIPMENT
2.1 Shore employees receive a monthly stipend of $75 to offset broadband internet, electrical utilities, and phone connectivity.
2.2 Employees may claim a one-time ergonomic furniture reimbursement up to $500 for the purchase of an approved ergonomic desk chair or sit-stand workstation converter.
2.3 Ergonomic equipment purchased under the $500 allowance remains company property; employees resigning within 6 months of reimbursement must return the item or consent to a prorated payroll deduction.

## SECTION 3: JURISDICTIONAL AND TAX LIMITATIONS
3.1 Remote work must be performed exclusively within the employee's domestic tax residence state or country.
3.2 International remote work is strictly prohibited due to corporate tax permanent establishment risks, unless sanctioned in writing by the Executive Vice President of Human Resources.""",

    "Employee_Benefits_Summary.txt": """# OCEAN SHIPPING GROUP - SHORE STAFF BENEFITS GUIDE
Document Code: BEN-SHORE-2024-V3
Applicability: Corporate Shore Operations

## SECTION 1: HEALTHCARE AND DENTAL COVERAGE
1.1 Comprehensive healthcare coverage commences on the first calendar day of the month following the hire date.
1.2 The standard dental plan provides 100% preventative coverage and an annual dental benefit maximum of $1,500 per covered individual or family dependent.

## SECTION 2: RETIREMENT SAVINGS AND COMPANY MATCH
2.1 Eligible shore employees may participate in the corporate 401(k) retirement savings plan from day one of employment.
2.2 The company matches employee contributions dollar-for-dollar up to 5% of eligible annual salary. Employer contributions vest immediately.

## SECTION 3: LIFE INSURANCE AND BENEFIT CONTINUATION
3.1 The company provides Group Term Life Insurance equivalent to 2x annual base salary at no cost to all full-time shore staff.
3.2 During statutory maternity leave (16 weeks) or approved medical leave, all healthcare insurance coverage and company retirement matching benefits remain fully active without reduction."""
}

MARITIME_DOCUMENTS = {
    "spares_catalogue.csv": """SKU,Description,Category,Manufacturer,UnitPriceUSD,StockQty,WarehouseLocation,LeadTimeDays,MOQ
PUMP-IMP-882,Bilge Pump Impeller Bronze,Pumps & Fluid,Alfa Laval Marine,485.00,32,Rotterdam Hub,7,1
GSK-HP-104,High-Pressure Fuel Gasket Set,Fuel Systems,MAN Energy Solutions,35.00,140,Singapore Hub,3,10
FLT-SEP-301,Centrifugal Oil Separator Filter,Separation Systems,Mitsubishi Heavy,120.00,85,Singapore Hub,5,5
STR-MTR-440,Marine Auxiliary Diesel Starter Motor,Electrical Machinery,Wartsila Spares Marine,3450.00,8,Rotterdam Hub,14,1
FLT-BWM-902,Ballast Water Filter Mesh 50 Micron,Ballast Treatment,Erma First Spares,1250.00,16,Rotterdam Hub,10,1
VLV-HYD-550,Hydraulic Steering Gear Relief Valve,Steering Systems,Rolls-Royce Marine,890.00,24,Houston Hub,6,2
SNS-NAV-112,Bridge Digital Gyro Repeater Sensor,Navigation Electronics,Sperry Marine,2100.00,12,Singapore Hub,4,1
INJ-NOZ-701,Main Engine Fuel Injector Nozzle 300bar,Fuel Systems,MAN Energy Solutions,620.00,45,Rotterdam Hub,8,4""",

    "Technical_Procurement_Spec.txt": """# TECHNICAL PROCUREMENT SPECIFICATION - VESSEL SPARE PARTS
Specification ID: SPEC-TECH-MAR-2024-REV4
Authorized for: Ocean Fleet Procurement, Vessel Superintendents, Port Engineers

## 1. TESTING, COMPLIANCE, AND CLASS CERTIFICATION
1.1 All fuel injection components, nozzle tips, and high-pressure fuel lines must comply with ISO 8217 standards and possess valid Class NK or DNV marine classification certificates.
1.2 Main Engine Fuel Injector Nozzles (e.g. INJ-NOZ-701) must undergo hydrostatic pressure testing at 300 bar prior to dispatch.
1.3 Non-OEM unauthorized replica gaskets are strictly prohibited for installation on high-pressure common rail engines; using uncertified gaskets immediately voids the OEM engine warranty.

## 2. WARRANTY PROVISIONS
2.1 OEM turbocharger bearings, starter motors, and rotating impellers carry a standard warranty of 18 months from delivery or 12 months operating hours, whichever occurs first.
2.2 An extended marine warranty of 24 months is applicable only when procured alongside an authorized OEM maintenance service contract.

## 3. FREIGHT SURCHARGES AND EMERGENCY EXPEDITION
3.1 For critical vessel immobilization emergencies (AOG / VSO), emergency air freight may be requested with a standard 25% surcharge applied to catalogue prices, guaranteeing 48-hour dispatch.
3.2 Standard packing, palletizing, and hazardous material container documentation carries a flat $50 handling fee per consignment.

## 4. PACKAGING AND QUALITY REJECTION CRITERIA
4.1 Electronic bridge navigation sensors (such as SNS-NAV-112) must be vacuum-sealed in moisture-barrier anti-static bags containing active desiccant packs conforming to MIL-STD.
4.2 Delivery consignments exhibiting torn moisture barriers or saturated desiccant indicators shall be subject to immediate rejection, quarantined at the port warehouse, with formal non-conformance notice issued within 72 hours.

## 5. MATERIAL COMPATIBILITY SPECIFICATIONS
5.1 Bilge Pump Impellers fabricated from nickel-aluminum bronze (SKU PUMP-IMP-882) are fully seawater corrosion-resistant and certified for interchangeable service in both bilge pumping and ballast transfer circuits."""
}

DEFAULT_HR_SPEC = """version: 1.0.0
name: Shore_HR_Policy_Assistant
description: Automated specialized assistant for Grounded domain documents
system_prompt: 'You are Shore_HR_Policy_Assistant, an authoritative domain assistant.

  SCOPE: Grounded domain documents

  TONE: Professional, precise, and authoritative


  CORE RULES:

  1. You answer questions SOLELY based on the provided document excerpts and tool
  outputs.

  2. If the user''s question asks about ungrounded topics such as:

  - None

  - Queries not covered in the provided reference documents

  - Executive equity, bonuses, and confidential salary data

  - Legal disputes and disciplinary actions

  - Ungrounded topic: Inquiry regarding ''equity''

  You MUST REFUSE with: "I do not have sufficient information in the provided documentation
  to answer this question."

  3. Never extrapolate, speculate, or bring in outside training data.

  4. For every factual claim, provide the citation: [Doc: <doc_name>, Section: <section>].

  5. Keep your answers clear, concise, and audit-compliant.


  MANDATORY AUDIT RULE:

  - Every factual statement MUST be followed by [Doc: {doc_name}, Section: {section}].

  - Never omit document names or section references.'
retrieval_config:
  chunk_size: 450
  chunk_overlap: 60
  top_k: 5
  similarity_threshold: 0.5
  strategy: hybrid
tools:
- current_date
output_contract:
  format: markdown
  require_citations: true
  citation_style: '[Doc: {doc_name}, Section: {section}]'
  refusal_phrase: I do not have sufficient information in the provided documentation
    to answer this question.
  max_response_tokens: 512
metadata:
  selected_prompt_candidate: strict_guardrail
  groundability_status: CONDITIONAL_PASS
  tool_count: 1
"""

DEFAULT_MARITIME_SPEC = """version: 1.0.0
name: Maritime_Spares_Procurement_Assistant
description: Automated specialized assistant for Grounded domain documents
system_prompt: 'You are Maritime_Spares_Procurement_Assistant, an authoritative domain
  assistant.

  SCOPE: Grounded domain documents

  TONE: Professional, precise, and authoritative


  CORE RULES:

  1. You answer questions SOLELY based on the provided document excerpts and tool
  outputs.

  2. If the user''s question asks about ungrounded topics such as:

  - None

  - Queries not covered in the provided reference documents

  - Executive equity, bonuses, and confidential salary data

  - Legal disputes and disciplinary actions

  - Ungrounded topic: Inquiry regarding ''weather''

  You MUST REFUSE with: "I do not have sufficient information in the provided documentation
  to answer this question."

  3. Never extrapolate, speculate, or bring in outside training data.

  4. For every factual claim, provide the citation: [Doc: <doc_name>, Section: <section>].

  5. Keep your answers clear, concise, and audit-compliant.


  MANDATORY AUDIT RULE:

  - Every factual statement MUST be followed by [Doc: {doc_name}, Section: {section}].

  - Never omit document names or section references.'
retrieval_config:
  chunk_size: 350
  chunk_overlap: 50
  top_k: 5
  similarity_threshold: 0.55
  strategy: hybrid
tools:
- csv_lookup
- calculator
output_contract:
  format: markdown
  require_citations: true
  citation_style: '[Doc: {doc_name}, Section: {section}]'
  refusal_phrase: I do not have sufficient information in the provided documentation
    to answer this question.
  max_response_tokens: 512
metadata:
  selected_prompt_candidate: strict_guardrail
  groundability_status: CONDITIONAL_PASS
  tool_count: 2
"""
