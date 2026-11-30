# Prospect to Funded Account — Stages and Capabilities

The Prospect to Funded Account value stream, its stages, and the capabilities each stage depends on. A capability used in several stages is on the stream's critical path: if it fails, every one of those stages stops.

![Prospect to Funded Account — Stages and Capabilities](../svg/value-stream-capabilities.svg)

| Value stream stage | | Capability | Detail |
|---|---|---|---|
| Activate & First Use <br>`VS-ACQUIRE-CUSTOMER-S07` | stage crosses capability | Authorization Processing <br>`CAP-PAY-01` L1 | needs |
| Activate & First Use <br>`VS-ACQUIRE-CUSTOMER-S07` | stage crosses capability | Digital Self-Service <br>`CAP-SERV-03` L1 | needs |
| Apply <br>`VS-ACQUIRE-CUSTOMER-S02` | stage crosses capability | Application Capture <br>`CAP-ORIG-01` L1 | needs |
| Decide <br>`VS-ACQUIRE-CUSTOMER-S04` | stage crosses capability | Application Underwriting <br>`CAP-ORIG-04` L1 | needs |
| Decide <br>`VS-ACQUIRE-CUSTOMER-S04` | stage crosses capability | Authorization Strategy Management <br>`CAP-CRED-06` L1 | needs |
| Decide <br>`VS-ACQUIRE-CUSTOMER-S04` | stage crosses capability | Credit Line Management <br>`CAP-CRED-03` L1 | needs |
| Decide <br>`VS-ACQUIRE-CUSTOMER-S04` | stage crosses capability | Credit Strategy Management <br>`CAP-CRED-01` L1 | needs |
| Fulfill Card <br>`VS-ACQUIRE-CUSTOMER-S06` | stage crosses capability | Card Production <br>`CAP-ORIG-07` L1 | needs |
| Fulfill Card <br>`VS-ACQUIRE-CUSTOMER-S06` | stage crosses capability | Card Token Management <br>`CAP-PAY-07` L1 | needs |
| Fulfill Card <br>`VS-ACQUIRE-CUSTOMER-S06` | stage crosses capability | Digital Wallet Provisioning <br>`CAP-ORIG-08` L1 | needs |
| Open Account <br>`VS-ACQUIRE-CUSTOMER-S05` | stage crosses capability | Account Establishment <br>`CAP-ORIG-06` L1 | needs |
| Open Account <br>`VS-ACQUIRE-CUSTOMER-S05` | stage crosses capability | Adverse Action Notification <br>`CAP-ORIG-05` L1 | needs |
| Target & Offer <br>`VS-ACQUIRE-CUSTOMER-S01` | stage crosses capability | Campaign Execution <br>`CAP-ACQ-03` L1 | needs |
| Target & Offer <br>`VS-ACQUIRE-CUSTOMER-S01` | stage crosses capability | Marketing Material Review <br>`CAP-ACQ-04` L1 | needs |
| Target & Offer <br>`VS-ACQUIRE-CUSTOMER-S01` | stage crosses capability | Offer Management <br>`CAP-ACQ-02` L1 | needs |
| Target & Offer <br>`VS-ACQUIRE-CUSTOMER-S01` | stage crosses capability | Prospect Management <br>`CAP-ACQ-01` L1 | needs |
| Verify Identity <br>`VS-ACQUIRE-CUSTOMER-S03` | stage crosses capability | Applicant Identity Verification <br>`CAP-ORIG-02` L1 | needs |
| Verify Identity <br>`VS-ACQUIRE-CUSTOMER-S03` | stage crosses capability | Application Fraud Screening <br>`CAP-ORIG-03` L1 | needs |
| Verify Identity <br>`VS-ACQUIRE-CUSTOMER-S03` | stage crosses capability | Financial Crime Compliance <br>`CAP-RGOV-07` L1 | needs |

19 relationships across 26 entities. Generated from the model; this is a report rather than a diagram, so it is a table.
