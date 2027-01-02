# Evidence run on Sepolia

The three worked cases of the specification, version 0.1.4, executed on Sepolia (chain 11155111). Every transaction succeeded; each phase checked what it expected before the next one was planned, and the final state was read back and checked again.

The reference registries of ERC-8419, ERC-8468 and ERC-8490 deployed for the run of version 0.1.1, and the records made in them (the verification scheme and assertion, the safety specification and binding, the self-maintenance enrollment), were reused; the manifest library of the run of 0.1.1 and the grant library of the run of 0.1.3 as well, since their code is unchanged. The runs of earlier versions are recorded in [sepolia-evidence-0.1.3.md](sepolia-evidence-0.1.3.md), [sepolia-evidence-0.1.2.md](sepolia-evidence-0.1.2.md) and [sepolia-evidence-0.1.1.md](sepolia-evidence-0.1.1.md).

## How the run was carried out

Each phase of `script/ACCFEvidence.s.sol` was first executed against a local mirror of Sepolia that held the state of all earlier phases. The transactions it produced were signed with the run's keys, which never left the signing host, and the signed transactions were sent to a public Sepolia endpoint in order, each after the one before it was mined. The confirmed transactions were then applied to the mirror with the timestamps Sepolia gave them, so that the next phase was planned against the state Sepolia actually holds. The outcome is the same as running `bash scripts/evidence-run.sh sepolia` from a host that can reach an endpoint directly.

## Contracts

| Contract | Address |
| --- | --- |
| ACCFUnitRegistry | [`0x08dA6357A602EB3eBAf4426d6F5C2b28995dE432`](https://sepolia.etherscan.io/address/0x08dA6357A602EB3eBAf4426d6F5C2b28995dE432) |
| ACCFProfileRegistry | [`0x1564bCB0A94D176560A538B5dFE0b9e4c89ED827`](https://sepolia.etherscan.io/address/0x1564bCB0A94D176560A538B5dFE0b9e4c89ED827) |
| ACCFStatementRegistry | [`0xD75355B2b637287f8EdeDe2c82d282B12c7fd2e2`](https://sepolia.etherscan.io/address/0xD75355B2b637287f8EdeDe2c82d282B12c7fd2e2) |
| ACCFAdapter8419 | [`0x82B9699FAfC6027feb0c0aAF1EbA851fB6676067`](https://sepolia.etherscan.io/address/0x82B9699FAfC6027feb0c0aAF1EbA851fB6676067) |
| ACCFAdapter8468 | [`0x522438E8101edbB0e3f32964ef2ECc6B0898e5f5`](https://sepolia.etherscan.io/address/0x522438E8101edbB0e3f32964ef2ECc6B0898e5f5) |
| ACCFAdapter8490 | [`0x1D5864c49AB85a96581cB14c73523E7DBd4b5E9D`](https://sepolia.etherscan.io/address/0x1D5864c49AB85a96581cB14c73523E7DBd4b5E9D) |
| ACCFInteractionGate (example consumer) | [`0x7a0d5F607f46498Df98C4bE01e933c25C9B5355F`](https://sepolia.etherscan.io/address/0x7a0d5F607f46498Df98C4bE01e933c25C9B5355F) |
| ACCFManifestLib (linked, from the run of 0.1.1) | [`0x3c2301F1c7371b1eBa5f9aC38A1F1E2058f2228A`](https://sepolia.etherscan.io/address/0x3c2301F1c7371b1eBa5f9aC38A1F1E2058f2228A) |
| ACCFGrantLib (linked, from the run of 0.1.3) | [`0x039A551961e0304c431bc254aa16Fba712E45D45`](https://sepolia.etherscan.io/address/0x039A551961e0304c431bc254aa16Fba712E45D45) |
| ERC-8419 scheme registry (reference) | [`0x193e6C41478Fbb16b7fCfB555DafF545249F807E`](https://sepolia.etherscan.io/address/0x193e6C41478Fbb16b7fCfB555DafF545249F807E) |
| ERC-8419 registry (reference) | [`0x407515cC23c1f1496C3B82637B555C5439bC5D89`](https://sepolia.etherscan.io/address/0x407515cC23c1f1496C3B82637B555C5439bC5D89) |
| ERC-8468 specification registry (reference) | [`0x901030F8985a29Ccf914c83102544F9075A7FF33`](https://sepolia.etherscan.io/address/0x901030F8985a29Ccf914c83102544F9075A7FF33) |
| ERC-8468 binding registry (reference) | [`0xbf68a5996B6a69c0cfc05147A3a9AeF5796a4EBF`](https://sepolia.etherscan.io/address/0xbf68a5996B6a69c0cfc05147A3a9AeF5796a4EBF) |
| ERC-8490 registry (reference) | [`0x3bF0440d5B95Bef7fEbf449F7c9E1056b507E481`](https://sepolia.etherscan.io/address/0x3bF0440d5B95Bef7fEbf449F7c9E1056b507E481) |

Profile `0xcda50c5707cd065b5d9695256836174dbf5c8afce9dededef2034072576cedec` (claims the Baseline Requirements), policy `0x369078bca04af2337cf2872776206fa5fa16d91a9b3507b9e8c5ff00e2ffb3bc` (one assessor for all three axes, live evidence, active units only, the observation window of the surplus requirement, class 21, ended within 90 days). Deployer [`0x4307c00dbF459267d727C28079fB13015C47701B`](https://sepolia.etherscan.io/address/0x4307c00dbF459267d727C28079fB13015C47701B), assessor [`0x3C048BCA48eb73BFC5F2E5616E5F2408E386f071`](https://sepolia.etherscan.io/address/0x3C048BCA48eb73BFC5F2E5616E5F2408E386f071).

## Phases

| Phase | Transactions | Gas used | Blocks |
| --- | --- | --- | --- |
| ACCFEvidence.deploy | 15 | 94,216,312 | 12257293 to 12257294 |
| caseA1 | 4 | 17,489,208 | 12257301 to 12257303 |
| caseA2 | 4 | 5,500,758 | 12257306 to 12257307 |
| caseB1 | 5 | 27,326,703 | 12257324 to 12257326 |
| caseB2 | 5 | 13,554,979 | 12257334 to 12257337 |
| caseC1 | 19 | 37,716,345 | 12257351 to 12257367 |
| caseC2 | 5 | 21,247,691 | 12257375 to 12257378 |
| total | 57 | 217,051,996 | |

Sepolia prices new state by the byte, so the gas figures are several times what the same transactions use on a chain without that pricing.

## State read back at the end

| Unit | Unit identifier | State | Manifest version | Boundary version | Control version | Authorization revision | Transitions | Cell-complete |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alpha | `0x72082b4f32e1fcaf76a4a076e603ea77ce83c852364bc345aa5a2516ac2beb40` | active | 2 | 5 | 1 | 3 | 5 | yes |
| child | `0xf39b11f337cd695c1ca9cac364e8c110a370fc32f70cac15c6f1fdb5053db0dc` | retired | 1 | 2 | 1 | 0 | 2 | no |
| beta | `0xd60becdd0b53826dfe5cb2e74e153edd3aefd2cfffa80eee980449ff908ef665` | active | 1 | 3 | 1 | 1 | 4 | yes |
| group | `0xa23dc742706d043efc36c82126694652e1a4a70faaeaf118c0efba607b56ca90` | active | 1 | 5 | 1 | 0 | 4 | yes |

What the run shows, in the order it happened:

- **Case A.** Registration with the declared relation of the lineage scheme to the model; six statements, each carrying the digest its assessor assessed; the unit cell-complete. A suspension of the safety binding, with no change in the manifest, made exactly the safety and lineage-rules requirements open (`EVIDENCE_LAPSED`); the resumption closed them. The model upgrade advanced the intelligence entry to revision 2 and reopened eight requirements (classes 2, 4, 7, 14, 16, 21, 23, 24); three statements closed them.
- **Case B.** The derivation allowance changed the authorization configuration; the derivation with a grant of 60 reopened every requirement of the parent; the child started with none; the parent and the later successor were assessed; the child was assessed on its own period; the succession moved the capacity claim and retired the child; the successor was assessed again.
- **Case C.** A group of rank 1 and two memberships; the first member declared itself affected and was reopened; an operator grant for the first member's agent before its assessment; the group assessed on its own boundary. In the interaction, the second member's agent was refused for missing authorization; after the grant it was refused again until the second member was assessed with the grant in place; then it accepted, delivered and the first member acknowledged with a receipt. The second member changed its membership declaration and was reopened and assessed again; the group removed the first member, whose kept declaration reopened it although it reported nothing; group and member were assessed again.

Interaction `0x743373ed7ccc9a0a0dde69dd5fb574babe6f6c0f4d0282ca0130d1097b069626` ended at stage 4 (receipted).

After the last block, `isCellComplete` called directly on the Sepolia statement registry under the run's policy returned the same answer for the four units: alpha, beta and the group are cell-complete, the retired child is not.

Grants made in the run expire thirty days after it. From then on the units whose statements depend on the authorization configuration evaluate as not complete, with `AUTHORIZATION_LAPSED`; the table above is the state at the end of the run.

## Transactions

Every transaction with its phase, sender, call, block and gas is in [deployments/sepolia/transactions.json](../deployments/sepolia/transactions.json); the final state is in [deployments/sepolia/evidence.json](../deployments/sepolia/evidence.json).
