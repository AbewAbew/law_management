# 10. Creating and Maintaining Clients

This chapter covers Customer, Contact, Address, and TBeST KYC data.

Legal Partners and Legal Associates can create and edit Customers. Legal Finance can also create and edit Customer profiles for billing administration, but cannot delete Customers or change the Customer Group and Territory master lists. Access to Contact and Address records is controlled separately by the user's other assigned roles.

[Back to the table of contents](README.md) | [Clients](https://lpms.tbestlaw.com/app/customer/) | [Contacts](https://lpms.tbestlaw.com/app/contact/) | [Addresses](https://lpms.tbestlaw.com/app/address/)

## Customer, Contact, and Address

- **Customer** is the client or billing entity.
- **Contact** is a person connected to that Customer.
- **Address** is a physical, mailing, or billing address connected to that Customer.

A company client normally has one Customer, one or more Contacts, and one or more Addresses. Do not create a separate Customer for every employee of the client.

## Check for Duplicates

Search by legal name, trading name, email, phone, tax number, and registration number. Also check whether an IP Trademark Owner has already created or linked a billing Customer.

## Create the Customer

1. Open [Clients](https://lpms.tbestlaw.com/app/customer/) and select **Add Customer**.
2. Enter the official Customer Name.
3. Select Customer Type: **Individual** or **Company**.
4. Use Company for partnerships, associations, and other entities, then identify the precise form in **Legal Form**.
5. Select the approved Customer Group and Territory.
6. Set default currency and print language where available.
7. Enter Tax ID and tax settings from verified documents.
8. Save before creating linked Contacts and Addresses.

## Contact and Billing Address

Create a primary Contact with full name, work email, and telephone. Link it to the Customer and mark it primary when appropriate. Create the full Address, link it to the Customer, and mark the billing/primary address.

Legal Bills pull Customer Name, primary billing address, primary Contact name, and Contact email. Incomplete links produce blank invoice recipient fields.

## Referral and Profile

Complete the KYC & Compliance tab:

- Referral Source: IFLR, Legal500, Social Media/Web, Another Client, Event, or Partner;
- Referred By Client or Partner when shown;
- Legal Form;
- Date and Place of Incorporation/Birth;
- Nationality/Jurisdiction;
- Official Tax/Registration Number;
- occupation, employer, and intended nature of business for individuals.

## Identification and AML

Record the verified ID Type, ID Number, issue/expiry dates, and issuing authority. Available ID types include National ID, Passport, Driving License, Trade License, and Certificate of Competence.

Set AML Risk Rating to Low, Medium, or High and record whether the client is a Politically Exposed Person. High-risk or PEP clients require **Senior Mgmt Approval By** under firm policy.

Record Source of Funds and Source of Wealth Description. Do not mark KYC Verified until evidence and approval are complete.

## Ownership and Related Entities

For company clients, add Beneficial Owners with name, shareholding percentage, PEP status, ID number, and residential address. Add Related Entities and relationship where relevant. Verify totals and source documents outside the table.

## Verification

Complete:

- Customer Declaration Signed;
- Address Verified;
- KYC Status: Pending, Verified, or Rejected;
- Date of Verification.

Record the reviewer and evidence in the approved location. Avoid putting sensitive identity data in comments or email.

## Update or Disable

Update existing Customers when names, contacts, addresses, ownership, or KYC status changes. Do not create a duplicate. Disable an inactive client when supported, but preserve Cases, IP Cases, Legal Bills, and audit history.

## Client Checklist

- [ ] Duplicate search completed.
- [ ] Legal name, Customer Type, group, and territory are correct.
- [ ] Primary Contact and billing Address are linked.
- [ ] Currency, print language, and tax details are correct.
- [ ] Identity, AML, PEP, funds, and ownership checks are complete.
- [ ] Required senior approval is recorded.
- [ ] KYC status and verification date are correct.
- [ ] Invoice recipient details were tested before opening a Case.

[Next: Creating and Managing Legal Cases](11-legal-cases.md)
