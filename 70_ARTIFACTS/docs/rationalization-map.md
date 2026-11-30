# Rationalization (TIME)

Every assessed system in the four TIME boxes, Invest, Tolerate, Migrate and Eliminate, shaded by criticality. Check the Migrate and Eliminate boxes for heavy borders: a critical system that is leaving needs a successor and a work package, and the rationalization report says which have neither.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Rationalization (TIME)
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Eliminate["Eliminate"]
    direction LR
    SYS_STATEMENTS["Statement Generation"]
  end

  subgraph grp_Invest["Invest"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_SIEM["Security Monitoring<br/>[Microsoft Sentinel]"]
  end

  subgraph grp_Migrate["Migrate"]
    direction LR
    SYS_CORE_LEDGER["Core Card Ledger"]
  end

  subgraph grp_Tolerate["Tolerate"]
    direction LR
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_CREDIT_BUREAU["Experian Credit Bureau<br/>[Experian]"]
  end

  SYS_AUTH_SWITCH --> SYS_CORE_LEDGER
  SYS_COLLECT_API --> SYS_CORE_LEDGER
  SYS_CRM --> SYS_CORE_LEDGER
  SYS_CORE_LEDGER --> SYS_DATA_INGEST
  SYS_CORE_LEDGER --> SYS_STATEMENTS

  classDef s_systems__high fill:#9aa0ed,stroke:#4338ca,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__medium fill:#b1bbf6,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class SYS_AUTH_SWITCH,SYS_CORE_LEDGER,SYS_CREDIT_BUREAU,SYS_SIEM s_systems__high;
  class SYS_COLLECT_API,SYS_CRM,SYS_DATA_INGEST,SYS_STATEMENTS s_systems__medium;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Eliminate,grp_Invest,grp_Migrate,grp_Tolerate boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Rationalization (TIME)](../svg/rationalization-map.svg)

**criticality** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | High |
| 1.4px | Medium |

## Flows across this diagram

Each flow is a recorded sequence of interfaces. The steps drawn on this diagram are numbered; a step whose interface is not on it is marked.

**Card Authorization**: A card presented at a merchant, authorized or declined inside the scheme timeout. The tightest latency budget in the estate, and the reason the screening call has a circuit breaker rather than a retry.

1. Authorization Switch → NICE Actimize Screening Integration Gateway (HTTPS) — not on this diagram
2. NICE Actimize Screening Integration Gateway → NICE Actimize Screening Private Egress (HTTPS) — not on this diagram
3. NICE Actimize Screening Private Egress → NICE Actimize Screening (PrivateLink) — not on this diagram
4. Authorization Switch → Core Card Ledger (MQ)

**Dispute and Chargeback**: A cardholder disputes a transaction. Raised in the contact center, handled in the vendor platform, settled back through the ledger.

1. Dynamics 365 Customer Service → Core Card Ledger (HTTPS)
2. Core Card Ledger → Dispute Management Platform Integration Gateway (HTTPS) — not on this diagram
3. Dispute Management Platform Integration Gateway → Pega Smart Dispute (HTTPS) — not on this diagram
4. Pega Smart Dispute → Enterprise Data Ingestion Hub (SFTP) — not on this diagram

**Regulatory Return**: The monthly supervisory return. Entirely batch, and the only flow whose deadline is external and non-negotiable.

1. Core Card Ledger → Enterprise Data Ingestion Hub (FileTransfer)
2. Enterprise Data Ingestion Hub → Customer 360 Pipeline (Snowpipe) — not on this diagram
3. Customer 360 Pipeline → Customer 360 Semantic Layer (SQL) — not on this diagram
4. Customer 360 Semantic Layer → Regulatory Reporting Engine (SQL) — not on this diagram

8 entities, 5 relationships. Generated from the model; edit the model, not this file.
