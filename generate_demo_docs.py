import csv
from pathlib import Path
from fpdf import FPDF

class PDFDoc(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(24, 76, 120)
        self.cell(0, 10, self.title if hasattr(self, 'title') else 'Ocean Maritime Logistics Ltd.', border=False, new_x="LMARGIN", new_y="NEXT", align='L')
        self.set_draw_color(24, 76, 120)
        self.set_line_width(0.5)
        self.line(10, 22, 200, 22)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}} - Controlled Document - Confidential', align='C')

def create_pdf(filename: Path, title: str, sections: list[tuple[str, str]]):
    pdf = PDFDoc()
    pdf.title = title
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    for heading, text in sections:
        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(0, 7, heading, new_x="LMARGIN", new_y="NEXT", align='L')
        
        pdf.set_font('Helvetica', '', 9)
        pdf.set_text_color(60, 60, 60)
        pdf.multi_cell(0, 5, text)
        pdf.ln(3)
        
    pdf.output(str(filename))
    print(f"Created {filename}")

# Run A Docs
hr_dir = Path("demos/run_a_hr/documents")
hr_dir.mkdir(parents=True, exist_ok=True)

create_pdf(
    hr_dir / "HR-POL-01_Leave_and_Absence_Policy.pdf",
    "Ocean Maritime - Shore Staff Leave & Absence Policy (Ref: HR-POL-01)",
    [
        ("1. Purpose & Application",
         "This policy governs statutory and contractual leave entitlements for all permanent and fixed-term shore-based personnel operating across corporate offices and port agency stations. Notice: Offshore crew, vessel masters, and seafarers are strictly excluded from this policy and are governed by individual Maritime Labour Convention (MLC 2006) contracts and collective bargaining agreements."),
        ("2. Annual Leave Entitlement",
         "The standard annual leave entitlement is 25 working days per calendar year (January 1 to December 31), exclusive of statutory bank holidays. For every 2 continuous years of recognized service, employees accrue 1 additional day of annual leave, capped at a maximum of 30 working days. Unused leave of up to 5 days may be carried over into the next calendar year with written Line Manager approval, but must be utilized prior to March 31."),
        ("3. Probationary Period Constraints",
         "New employees subject to a probationary period (typically 6 months) may only request accrued leave in exceptional emergencies. General recreational leave during probation requires approval from the Regional HR Director."),
        ("4. Sickness Reporting & Medical Certification",
         "Employees unable to attend work due to illness or injury must notify their immediate Line Manager via telephone or official email by no later than 08:30 AM on the first day of absence. Self-certification is permitted for sickness absences lasting up to 5 consecutive calendar days. For absences of 6 calendar days or more, a formal Statement of Fitness for Work (Fit Note) or medical certificate from a licensed medical practitioner is mandatory."),
        ("5. Compassionate & Special Leave",
         "Paid compassionate leave of up to 5 consecutive working days is granted upon the death or terminal illness of an immediate family member (spouse, partner, child, parent, sibling). In the case of extended relatives (grandparent, in-law), up to 2 working days of paid leave is authorized. Additional unpaid leave may be granted at operational discretion."),
        ("6. Parental & Maternity Provisions",
         "Eligible shore personnel are entitled to up to 26 weeks of full-pay maternity leave followed by 13 weeks of statutory maternity pay, subject to 12 months continuous service prior to the expected week of childbirth. Paternity leave provides up to 2 weeks at full salary.")
    ]
)

create_pdf(
    hr_dir / "HR-POL-02_Shore_Working_Hours_and_Overtime.pdf",
    "Ocean Maritime - Shore Working Hours & Overtime Policy (Ref: HR-POL-02)",
    [
        ("1. Standard Working Hours",
         "Standard working hours for full-time shore staff are 40 hours per week, Monday through Friday, 08:30 to 17:00, inclusive of a 30-minute unpaid lunch interval. Core collaboration hours when all staff must be available are 10:00 to 15:30."),
        ("2. Overtime Eligibility & Authorization",
         "Overtime provisions apply exclusively to operational staff in Job Bands 1 through 3 (port coordinators, documentation clerks, and logistics expediters). Senior managers and technical superintendents in Bands 4 and above are exempt from overtime pay. All overtime hours must be pre-authorized in writing by the Duty Operations Director prior to commencement."),
        ("3. Overtime Compensation Rates",
         "Authorized overtime on standard weekdays is compensated at 1.5 times (1.5x) the employee base hourly rate. Authorized overtime worked on Sundays or gazetted public holidays is compensated at double time (2.0x)."),
        ("4. Time Off in Lieu (TOIL)",
         "Employees may elect to receive Time Off In Lieu (TOIL) instead of cash overtime. TOIL accrues at equivalent overtime multiplier rates and must be scheduled and taken within 60 calendar days of accrual, after which it will be liquidated as payroll cash compensation."),
        ("5. Hybrid & Remote Work Arrangement",
         "Upon successful completion of the probationary period, shore employees in eligible office roles may request up to two (2) days per week of remote home-working, subject to station coverage requirements and Line Manager sign-off.")
    ]
)

create_pdf(
    hr_dir / "HR-POL-03_Code_of_Conduct_and_Travel_Expenses.pdf",
    "Ocean Maritime - Code of Conduct & Travel Expenses (Ref: HR-POL-03)",
    [
        ("1. Business Ethics & Anti-Bribery Compliance",
         "Ocean Maritime maintains zero tolerance for bribery, improper facilitation payments to port officials or customs agents, and commercial extortion. Employees violating anti-bribery standards will face immediate summary dismissal and statutory reporting to maritime authorities."),
        ("2. Workplace Harassment & Whistleblowing",
         "All shore personnel have the right to a respectful and dignified working environment free from harassment, discrimination, or intimidation. Formal grievances and whistleblowing reports can be submitted confidentially to whistleblower@ocean-maritime.corp or via the external confidential reporting portal."),
        ("3. Business Travel Allowances & Per Diem",
         "Shore staff traveling on approved company business are eligible for daily subsistence meal allowances: Domestic travel is reimbursed up to a maximum per diem cap of GBP 45 per day. International travel allowance is capped at USD 75 per day. Itemized receipts are mandatory for all subsistence claims; alcohol expenditure is strictly non-reimbursable."),
        ("4. Hotel Accommodation Caps",
         "Standard hotel room rate ceilings are GBP 140 per night for regional ports and GBP 200 per night for designated Tier-1 international commercial maritime hubs (London, Singapore, Tokyo, Rotterdam, New York)."),
        ("5. Strict Exclusion & Confidentiality Notice",
         "Company executive remuneration tables, salary grading curves, bonus multiplier algorithms, and equity incentive plans are strictly confidential corporate proprietary assets. Such details are not published in public HR policies and will not be disclosed by internal assistance desks.")
    ]
)

# Run B Docs
proc_dir = Path("demos/run_b_procurement/documents")
proc_dir.mkdir(parents=True, exist_ok=True)

# 1. Catalogue CSV
csv_path = proc_dir / "ship_spares_catalogue.csv"
rows = [
    ["Part_Number", "Component_Name", "Equipment_System", "Vessel_Class", "OEM_Supplier", "Lead_Time_Days", "Unit_Price_USD", "Minimum_Order_Qty", "Stock_Status"],
    ["MAN-CL-50442", "Cylinder Liner 500mm Bore", "Main Engine MAN B&W 6S50ME", "Panamax Bulk Carrier", "MAN Energy Solutions", "21", "12500.00", "1", "In Stock (Rotterdam)"],
    ["MAN-FI-88219", "Fuel Injector Nozzle Complete", "Main Engine Fuel Injection", "Panamax Bulk Carrier", "MAN Energy Solutions", "7", "840.00", "4", "In Stock (Singapore)"],
    ["AL-TB-90114", "Turbocharger Ceramic Ball Bearing", "ABB VTR / TCR Turbocharger", "Aframax Tanker", "Alfa Laval Nordic", "14", "4200.00", "1", "In Stock (Rotterdam)"],
    ["WAR-WP-10492", "Centrifugal Sea Water Pump Impeller", "Auxiliary Cooling System", "Capesize Bulker", "Wartsila Marine Services", "10", "1650.00", "2", "In Stock (Busan)"],
    ["DAN-OWS-4401", "Oily Water Separator Coalescer Element", "Environmental Bilge System", "Universal Fleet", "Danfoss Fluid Power", "5", "520.00", "2", "In Stock (Singapore)"],
    ["MAN-EV-33100", "Exhaust Valve Spindle Nimonic 80A", "Main Engine Cylinder Head", "Panamax Bulk Carrier", "MAN Energy Solutions", "30", "3100.00", "2", "Backorder (Copenhagen)"],
    ["WAR-PR-77290", "Main Piston Ring Set (Pack of 4)", "Main Engine Combustion Chamber", "Aframax Tanker", "Wartsila Marine Services", "7", "1150.00", "1", "In Stock (Rotterdam)"],
    ["SCAN-BS-6612", "Duplex Bilge Strainer Basket 150mm", "Machinery Bilge Suction", "Universal Fleet", "ScanRope Rigging", "3", "380.00", "1", "In Stock (Houston)"],
]

with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(rows)
print(f"Created {csv_path}")

create_pdf(
    proc_dir / "SUP-GUIDE-01_Approved_Suppliers_and_Ordering_Terms.pdf",
    "Technical Fleet Management - Approved Suppliers & Terms (SUP-GUIDE-01)",
    [
        ("1. Approved Class-1 Marine Equipment Suppliers",
         "The fleet technical department maintains contractual frame agreements with verified Class-1 marine equipment manufacturers: MAN Energy Solutions (Diesel propulsion), Wartsila Marine Services (Auxiliary power and fluid systems), Alfa Laval Nordic (Separators, boilers, plate heat exchangers), Danfoss Fluid Power (Hydraulics & environmental systems), and ScanRope Rigging (Deck machinery & valves)."),
        ("2. Standard Commercial Payment Terms",
         "Standard commercial credit terms are Net 45 calendar days following verified receipt of goods and accompanying clean bill of lading or port launch delivery docket. Advance payments exceeding USD 5,000 require written sign-off from the Fleet Finance Director."),
        ("3. Volume Tier Discounts",
         "Orders placed under corporate frame agreements qualify for automatic volume discounts applied at invoice: Total PO value exceeding USD 10,000 qualifies for a 5% discount on line items. Total PO value exceeding USD 25,000 qualifies for a 10% discount on line items."),
        ("4. Expedited Dispatch & Air-Freight Surcharge",
         "Critical breakdown orders requiring warehouse dispatch within 72 hours from notification incur a mandatory 25% expedited logistics surcharge on base component prices. International air courier freight is invoiced at cost plus 5% handling."),
        ("5. Quality Assurance & Certification Standards",
         "All pressure-retaining components, cylinder heads, liners, and fuel injection assemblies must be accompanied by an authentic Mill Test Certificate 3.1 compliant with EN 10204 and endorsed by an IACS classification society (DNV, Lloyd's Register, or ABS).")
    ]
)

create_pdf(
    proc_dir / "SUP-GUIDE-02_Import_Tariffs_and_Port_Delivery.pdf",
    "Technical Fleet Management - Customs Tariffs & Delivery Manual (SUP-GUIDE-02)",
    [
        ("1. Transit Customs & Bonded Store Provisions",
         "Marine spares consigned to ocean-going commercial vessels in active international voyage qualify for transit bonded status: Rotterdam & Europort: 0% transit VAT on bonded sea freight consignments upon presentation of valid Ship Outward Clearance. Singapore Anchorage: Singapore 9% GST is exempt when spare parts are placed directly into bonded marine logistics storage with approved customs manifest. Busan New Port: Duty exemption applies with a flat Korea Customs clearance and bond filing fee of USD 180 per consignment."),
        ("2. Anchorage Launch Barge Delivery Charges",
         "For delivery of spare parts to vessels berthed at outer anchorage locations via launch barge or harbor workboat, a standard fixed delivery tariff of USD 350 per launch trip applies during daylight hours. Night operations (20:00 to 06:00) incur a 50% night supplement (USD 525 total)."),
        ("3. Hazardous Materials & Battery Surcharges",
         "Shipment of dangerous goods (lithium batteries, pyrotechnics, chemicals) incurs a mandatory USD 150 hazardous goods declaration and packing compliance fee."),
        ("4. Explicit Scope Limitation",
         "This procurement manual governs solely machinery spare parts and consumable technical stores. Vessel charter-party demurrage rates, bunker fuel oil spot purchasing, crew salaries, and port harbor master pilotage dues are strictly outside procurement assistant scope.")
    ]
)
print("All demo document sets synthesized successfully.")
