"""Halbrook Flow Controls' LeanIX workbooks, written as LeanIX exports them.

`60_SOURCES/leanix/` holds an illustrative export: one `.xlsx` per fact sheet
type, the way LeanIX's Inventory writes one (only one type can be imported per
file), each with the attribute's technical key in row 1 and its translation in
row 2, records from row 3. Relations are columns headed by the relation's key,
holding target display names separated by `;`; a display name is the parents'
names and its own joined by ` / `. Every key used here is one LeanIX's own
documentation shows (help.sap.com/docs/leanix/ea, read 2026-11-20); the keys it
does not show -- the lifecycle phases' columns, the relation to the owning
organization, the IT component's provider -- are left out rather than guessed,
and `mapping.yaml` says where to add them.

The company is made up, and so is every value. The ids are made from the names
so that a second run writes the same bytes; LeanIX's own are random UUIDs.

    python 50_ENGINE/tools/make_leanix_sample.py
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))

from terrane.render_excel import workbook_bytes  # noqa: E402

OUT = HERE.parents[2] / "60_SOURCES" / "leanix"
NAMESPACE = uuid.UUID("6f1d2b1e-5c3a-4e7b-9a0d-2f4c8e1b7a55")


def _id(kind: str, name: str) -> str:
    return str(uuid.uuid5(NAMESPACE, "%s/%s" % (kind, name)))


def _capabilities():
    tree = [
        ("Finance", ["General Ledger", "Accounts Receivable", "Tax"]),
        ("Sales", ["Quotation and Configuration", "Order Management", "Distributor Management"]),
        ("Product Engineering", ["Product Data Management"]),
        ("Manufacturing", ["Production Planning", "Shop Floor Execution", "Quality Management"]),
        ("Supply Chain", ["Demand Planning", "Inventory Management", "Warehousing", "Transportation"]),
        ("Procurement", ["Purchasing"]),
        ("Service", ["Warranty", "Field Service", "Installed Base Monitoring"]),
        ("Human Resources", ["Workforce Administration"]),
        ("Analytics", ["Enterprise Reporting"]),
    ]
    rows = []
    for parent, children in tree:
        rows.append((parent, parent, ""))
        for child in children:
            rows.append((child, "%s / %s" % (parent, child), parent))
    return rows


#: name, description, businessCriticality, functionalSuitability,
#: technicalSuitability, parent, capabilities, IT components, data objects
APPLICATIONS = [
    ("SAP ECC", "Finance, sales, materials, production and plant maintenance for all four plants. ECC 6.0 EHP8 on an Oracle database in the Rockford data center.",
     "missionCritical", "appropriate", "inappropriate", "",
     ["Finance / General Ledger", "Finance / Accounts Receivable", "Sales / Order Management", "Manufacturing / Production Planning",
      "Manufacturing / Quality Management", "Supply Chain / Inventory Management", "Procurement / Purchasing"],
     ["SAP NetWeaver 7.5", "Oracle Database 19c", "Red Hat Enterprise Linux 8"],
     ["Material", "Customer", "Sales Order", "Production Order", "Invoice", "Bill of Materials"]),
    ("Warranty Claims", "Custom ABAP transactions in ECC for registering and settling warranty claims from distributors.",
     "businessCritical", "insufficient", "unreasonable", "SAP ECC", ["Service / Warranty"], [], ["Warranty Claim"]),
    ("Distributor Rebates", "Custom pricing user exits in ECC that accrue and settle distributor rebates.",
     "businessCritical", "insufficient", "inappropriate", "SAP ECC", ["Sales / Distributor Management"], [], ["Sales Order"]),
    ("SAP BW", "Enterprise reporting on ECC extracts: margin, backlog, plant performance.",
     "businessCritical", "appropriate", "unreasonable", "", ["Analytics / Enterprise Reporting"],
     ["SAP NetWeaver 7.5", "Oracle Database 19c"], []),
    ("SAP PI/PO", "The integration middleware every ECC interface runs through: IDocs, RFCs and files.",
     "missionCritical", "appropriate", "unreasonable", "", [], ["SAP NetWeaver 7.5"], []),
    ("SAP APO Demand Planning", "Statistical forecast and consensus demand plan, released to ECC monthly.",
     "businessOperational", "insufficient", "inappropriate", "", ["Supply Chain / Demand Planning"], ["SAP NetWeaver 7.5"], []),
    ("Salesforce Sales Cloud", "Accounts, opportunities and the distributor and end-customer pipeline.",
     "businessCritical", "perfect", "fullyAppropriate", "", ["Sales / Quotation and Configuration"], ["Salesforce Platform"], ["Customer"]),
    ("Salesforce CPQ", "Configures engineered pumps and skids and prices them; a won quote becomes an ECC sales order.",
     "businessCritical", "appropriate", "adequate", "", ["Sales / Quotation and Configuration"], ["Salesforce Platform"], ["Sales Order"]),
    ("Distributor Portal", "Where distributors check stock and price, place orders and track them. Built in-house on Azure.",
     "businessCritical", "appropriate", "unreasonable", "", ["Sales / Distributor Management", "Sales / Order Management"],
     ["Azure App Service"], ["Sales Order"]),
    ("Teamcenter PLM", "Engineering bills of materials, drawings and change orders.",
     "businessCritical", "appropriate", "adequate", "", ["Product Engineering / Product Data Management"], ["Microsoft SQL Server 2019"], ["Bill of Materials"]),
    ("Plant MES", "Production order execution, work instructions and machine data in the four plants.",
     "missionCritical", "appropriate", "adequate", "", ["Manufacturing / Shop Floor Execution"], ["Microsoft SQL Server 2019"], ["Production Order"]),
    ("Legacy WMS", "Warehouse management in the Rockford distribution center.",
     "businessCritical", "insufficient", "unreasonable", "", ["Supply Chain / Warehousing"], ["Microsoft SQL Server 2012"], ["Material"]),
    ("Transportation Management", "Carrier selection, tendering and freight settlement, bought as a service.",
     "businessOperational", "appropriate", "adequate", "", ["Supply Chain / Transportation"], [], []),
    ("Salesforce Field Service", "Scheduling and dispatch for service technicians on the installed base.",
     "businessCritical", "perfect", "fullyAppropriate", "", ["Service / Field Service"], ["Salesforce Platform"], ["Warranty Claim"]),
    ("Connected Pump Telemetry", "Readings from connected pumps in the field: pressure, flow, vibration.",
     "businessOperational", "appropriate", "fullyAppropriate", "", ["Service / Installed Base Monitoring"], ["Azure IoT Hub"], ["Telemetry"]),
    ("EDI Gateway", "Purchase orders, acknowledgments, ship notices and invoices with distributors over AS2.",
     "missionCritical", "appropriate", "adequate", "", ["Sales / Order Management"], [], ["Sales Order", "Invoice"]),
    ("Vertex Tax", "Sales and use tax determination for every order and invoice.",
     "businessCritical", "perfect", "fullyAppropriate", "", ["Finance / Tax"], [], ["Invoice"]),
    ("SAP Ariba", "Sourcing, supplier management and purchase requisitions.",
     "businessOperational", "appropriate", "fullyAppropriate", "", ["Procurement / Purchasing"], [], []),
    ("SAP SuccessFactors", "Employee records, organization and payroll input.",
     "businessOperational", "appropriate", "fullyAppropriate", "", ["Human Resources / Workforce Administration"], [], ["Employee"]),
]

IT_COMPONENTS = [
    ("SAP NetWeaver 7.5", "The ABAP and Java application server ECC, BW, PI/PO and APO run on."),
    ("Oracle Database 19c", "The database under ECC and BW."),
    ("Red Hat Enterprise Linux 8", "Operating system of the SAP application servers."),
    ("Microsoft SQL Server 2019", "Database under the PLM and the plant MES."),
    ("Microsoft SQL Server 2012", "Database under the legacy WMS, out of extended support."),
    ("Salesforce Platform", "The platform Sales Cloud, CPQ and Field Service run on."),
    ("Azure App Service", "Where the distributor portal runs."),
    ("Azure IoT Hub", "Where connected pumps send their readings."),
]

DATA_OBJECTS = [
    ("Material", "Parts, assemblies and finished pumps, valves and actuators, with their plant data."),
    ("Customer", "Distributors, OEMs and end customers, with their sold-to and ship-to parties."),
    ("Sales Order", "An order from a distributor or a customer, through delivery and billing."),
    ("Bill of Materials", "What a product is made of, engineering and manufacturing."),
    ("Production Order", "What a plant makes, when, on which line."),
    ("Invoice", "What a customer is billed, with its tax."),
    ("Warranty Claim", "A claim against a failed unit, with its inspection and settlement."),
    ("Telemetry", "A connected pump's readings over time."),
    ("Employee", "A person employed, with organization and pay data."),
]

#: name, description, provider, consumers, data objects. Provider and
#: consumer are ownership in LeanIX, not the direction data flows.
INTERFACES = [
    ("ECC Sales Order Service", "Creates and changes sales orders in ECC; called through PI/PO.", "SAP ECC",
     ["Salesforce CPQ", "Distributor Portal", "EDI Gateway"], ["Sales Order"]),
    ("ECC Price and Availability", "Price, stock and promised date for a material and a customer.", "SAP ECC",
     ["Distributor Portal", "Salesforce CPQ"], ["Material"]),
    ("Production Order IDoc", "Released production orders sent to the plants.", "SAP ECC", ["Plant MES"], ["Production Order"]),
    ("Production Confirmation", "Yields, scrap and goods movements reported back from the plants.", "Plant MES", ["SAP ECC"], ["Production Order"]),
    ("Engineering BOM Transfer", "Released engineering BOMs and material masters into ECC.", "Teamcenter PLM", ["SAP ECC"], ["Bill of Materials", "Material"]),
    ("BW Extraction", "Nightly extractors from ECC into BW.", "SAP ECC", ["SAP BW"], ["Sales Order", "Invoice"]),
    ("Demand Plan Release", "The released demand plan, as planned independent requirements.", "SAP APO Demand Planning", ["SAP ECC"], ["Material"]),
    ("Warehouse Tasks", "Deliveries to pick and goods issues back.", "SAP ECC", ["Legacy WMS"], ["Material"]),
    ("Tax Calculation", "Tax determined for an order or an invoice.", "Vertex Tax", ["SAP ECC"], ["Invoice"]),
    ("Customer Master Sync", "Accounts created in Sales Cloud become customers in ECC.", "Salesforce Sales Cloud", ["SAP ECC"], ["Customer"]),
    ("Warranty Claim Intake", "Field service work orders that become warranty claims.", "Salesforce Field Service", ["SAP ECC / Warranty Claims"], ["Warranty Claim"]),
    ("Employee Replication", "Employees and organization into ECC for cost centers and time.", "SAP SuccessFactors", ["SAP ECC"], ["Employee"]),
]


def _sheet(name: str, header, labels, rows):
    return [(name, [list(header), list(labels)] + [list(r) for r in rows])]


def write(out: Path = OUT) -> list:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    files = {
        "business_capabilities.xlsx": _sheet(
            "Business Capabilities", ("id", "type", "name", "displayName", "relToParent"),
            ("ID", "Type", "Name", "Display Name", "Parents"),
            [(_id("BusinessCapability", d), "BusinessCapability", n, d, p) for n, d, p in _capabilities()]),
        "data_objects.xlsx": _sheet(
            "Data Objects", ("id", "type", "name", "displayName", "description"),
            ("ID", "Type", "Name", "Display Name", "Description"),
            [(_id("DataObject", n), "DataObject", n, n, d) for n, d in DATA_OBJECTS]),
        "it_components.xlsx": _sheet(
            "IT Components", ("id", "type", "name", "displayName", "description"),
            ("ID", "Type", "Name", "Display Name", "Description"),
            [(_id("ITComponent", n), "ITComponent", n, n, d) for n, d in IT_COMPONENTS]),
        "applications.xlsx": _sheet(
            "Applications",
            ("id", "type", "name", "displayName", "description", "businessCriticality", "functionalSuitability",
             "technicalSuitability", "relToParent", "relApplicationToBusinessCapability", "relApplicationToITComponent",
             "relApplicationToDataObject"),
            ("ID", "Type", "Name", "Display Name", "Description", "Business Criticality", "Functional Fit",
             "Technical Fit", "Parents", "Business Capabilities", "IT Components", "Data Objects"),
            [(_id("Application", n), "Application", n, ("%s / %s" % (parent, n)) if parent else n, d, bc, ff, tf, parent,
              ";".join(caps), ";".join(itcs), ";".join(dos))
             for n, d, bc, ff, tf, parent, caps, itcs, dos in APPLICATIONS]),
        "interfaces.xlsx": _sheet(
            "Interfaces",
            ("id", "type", "name", "displayName", "description", "relProviderApplicationToInterface",
             "relConsumerApplicationToInterface", "relInterfaceToDataObject"),
            ("ID", "Type", "Name", "Display Name", "Description", "Provider Application", "Consumer Applications",
             "Data Objects"),
            [(_id("Interface", n), "Interface", n, n, d, provider, ";".join(consumers), ";".join(dos))
             for n, d, provider, consumers, dos in INTERFACES]),
    }
    for name, sheets in files.items():
        path = out / name
        path.write_bytes(workbook_bytes(sheets))
        written.append(path)
    return written


if __name__ == "__main__":
    for path in write():
        print(path)
