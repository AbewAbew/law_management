# 16. IP Administration and Master Data

[Back to the table of contents](README.md) | [IP Management](https://lpms.tbestlaw.com/app/ip-management/) | [IP Case Statuses](https://lpms.tbestlaw.com/app/ip-case-status/) | [Trademark Owners](https://lpms.tbestlaw.com/app/trademark-owner/)

## Roles

IP Manager has create/read/write/delete access to IP Cases, Trademark Owners, and statuses. IP Staff can create/read/write IP Cases, Trademark Owners, and Patent Applications but cannot delete them. Only IP Manager and System Manager can create draft IP invoices. Legal Finance and HR Manager can read the linked IP Case and complete the Legal Bill.

## Naming

IP Cases are named automatically:

- New Trademark: `TBeST/NR/26/00001`;
- Trademark Renewal: `TBeST/RW/26/00001`;
- Recordals: `TBeST/RC/26/00001`;
- Disputes & Surrenders: `TBeST/DS/26/00001`.

The two-digit year and five-digit sequence come from Frappe naming series.

## Status Master

IP Case Status contains Status Name and Color. Create only statuses used by the IP Case stage logic, including New, Filed, Office Action Received, Response Filed, Advertised, Opposed, Registration Fee Due, Registered, Renewal Filed, Renewed, Published, and Cancelled as applicable.

The retired IP Request Type, IP Workflow Rule, and IP Task records are not part of the current process. Deadlines and reminder history stay with the IP Case. The daily scheduler sends Case-linked emails from the actual dated stage fields; its complete trigger and recipient logic is documented in [Chapter 23](23-ip-deadlines-tasks-and-billing.md).

## Trademark Owners

Create the owner with:

- Owner Name;
- Owner Type: Individual, Company, or Association;
- Nationality;
- Full Address;
- POA Status: Specific or General;
- Master POA and expiry for General POA.

If the owner will be billed, select **Create Linked Customer** or link an existing Customer. The button creates an Individual/Company Customer using default groups/territory. Search first to prevent duplicates.

Selecting an owner on an IP Case fills owner data. A General POA is added to Initiation Documents; Specific POA prompts the user to attach a case-specific document. For National Cases, the linked Customer becomes Firm Name/Payer.

## Administration Checklist

- [ ] IP roles tested with non-administrator Users.
- [ ] Required statuses exist with consistent names/colors.
- [ ] Stage dates and calculated deadlines were tested for each Case Type.
- [ ] Daily deadline emails and every configured reminder interval were tested.
- [ ] Trademark Owners were checked for duplicates.
- [ ] Billing Customers and POAs are linked correctly.

[Next: Creating and Managing IP Cases](17-ip-cases.md)
