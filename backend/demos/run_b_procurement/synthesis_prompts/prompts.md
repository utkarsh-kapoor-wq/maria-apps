# Document Synthesis Prompts — Run B: Ship-Spares Procurement

The following documents were synthesized to simulate a fleet technical management purchasing system.

## 1. ship_spares_catalogue.csv
**Prompt:**
Generate a structured marine engineering spare parts inventory catalogue CSV containing:
- Part_Number, Component_Name, Equipment_System, Vessel_Class, OEM_Supplier, Lead_Time_Days, Unit_Price_USD, Minimum_Order_Qty, Stock_Status.
- High-value and consumable spares: Cylinder Liner (MAN B&W 6S50ME-C), Fuel Injector Nozzle, Turbocharger Ball Bearing Kit, Main Sea Water Pump Impeller, Oily Water Separator Coalescer Element, Exhaust Valve Spindle, Piston Ring Set, Bilge Strainer Basket.

## 2. SUP-GUIDE-01_Approved_Suppliers_and_Ordering_Terms.pdf
**Prompt:**
Generate a formal Fleet Purchasing Guideline & Approved Supplier Directory. Include:
- Approved Class-1 marine equipment suppliers: Wartsila Marine Services, MAN Energy Solutions, Alfa Laval Nordic, Danfoss Fluid Power, ScanRope Rigging.
- Standard payment terms: Net 45 days upon port delivery confirmation.
- Expedited air-freight surcharge rules (25% surcharge for dispatch under 72 hours).
- Bulk volume discounts: 5% discount for orders exceeding $10,000, 10% discount for orders exceeding $25,000.
- Quality certificates required: DNV / Lloyd's Register Mill Test Certificate 3.1 for all pressure-retaining parts.

## 3. SUP-GUIDE-02_Import_Tariffs_and_Port_Delivery.pdf
**Prompt:**
Generate a Technical Superintendent's Logistics and Customs Tariffs Manual. Include:
- Standard transit VAT & customs handling fees by key bunkering ports: Rotterdam (0% bonded transit), Singapore (9% GST exempt with bonded store manifest), Busan (customs bond broker fee $180 flat).
- Port agent delivery fee: flat $350 per launch barge delivery to anchorage.
- Hazardous cargo handling fees for lithium battery packs and chemical reagents.
- Strict scope boundary: Excludes vessel charter-party bunker settlements, crew wages, or port berthing tonnage dues.
