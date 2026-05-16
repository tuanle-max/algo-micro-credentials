# Section 4. Implementation and Experimental Evaluation

This section presents the technical implementation details and empirical performance results of the proposed non-transferable micro-credential prototype. The evaluation focuses on assessing the feasibility of using Algorand Standard Assets (ASA) to simulate Soulbound Tokens (SBT) for resource-constrained educational institutions.

## 4.1. Experimental Configuration

The prototype was developed using Python and the `py-algorand-sdk`. Experiments were conducted on the Algorand Testnet to ensure high-fidelity simulation of decentralized network behavior. The system utilizes native Layer-1 functionalities—specifically the `Freeze` and `Clawback` roles—to enforce non-transferability without the overhead of smart contract execution.

Table 1 summarizes the environment parameters utilized during the evaluation.

**Table 1. Experimental Environment and Parameters**

| Parameter | Specification |
| :--- | :--- |
| Blockchain Network | Algorand Testnet |
| Protocol Version | v2 (Algorand Consensus) |
| Client SDK | py-algorand-sdk v2.11.0 |
| Node Interface | AlgoNode API (v2) |
| Asset Type | Non-Fungible ASA (Total: 1, Decimals: 0) |
| Exchange Rate Assumption | 1 ALGO = $0.20 USD |

*Interpretation:* The choice of Testnet as the evaluation environment provides a realistic baseline for latency and cost analysis, as the network protocol and block finality characteristics are identical to the Algorand Mainnet.

## 4.2. Operational Cost Analysis

The cost efficiency of the credentialing system is a primary driver for adoption in small and medium educational enterprises. We measured the precise network fees required for the complete issuance lifecycle, including opt-in, transfer, and institutional locking (freezing).

**Table 2. Measured Operational Costs per Credential**

| Operation Phase | Network Fee (ALGO) | Estimated Cost (USD) | Participant |
| :--- | :--- | :--- | :--- |
| Student Asset Opt-in | 0.001 | $0.0002 | Student / Recipient |
| Credential Issuance (Transfer) | 0.001 | $0.0002 | Educational Institution |
| Administrative Freeze (Locking) | 0.001 | $0.0002 | Educational Institution |
| **Cumulative Issuance Cost** | **0.003** | **$0.0006** | **Total Lifecycle** |
| Administrative Revocation (Clawback) | 0.001 | $0.0002 | Institutional Admin |
| *Minimum Balance (Locked)* | *0.200* | *$0.0400* | *Student Wallet* |

*Interpretation:* The results indicate an extremely low financial barrier to entry. At a cumulative cost of $0.0006 per issuance, an institution could issue 1,000 micro-credentials for a total expenditure of approximately $0.60 USD. Even accounting for the minimum balance requirement ($0.04), which is refundable, the total capital commitment for 10,000 students is only ~$400 USD.

## 4.3. Performance and Latency Metrics

To evaluate the responsiveness and scalability of the system, we measured the end-to-end latency for both single issuance and batch processing.

**Table 3. Single Issuance Latency (N=20 Trials)**

| Metric | Mean (s) | Min (s) | Max (s) | Std. Dev (s) |
| :--- | :--- | :--- | :--- | :--- |
| Opt-in Latency | 5.27 | 5.05 | 5.53 | 0.09 |
| Transfer Latency | 5.24 | 4.72 | 5.37 | 0.12 |
| Freeze Latency | 5.26 | 5.14 | 5.33 | 0.05 |
| **Total Issuance Time** | **15.77** | **15.49** | **16.00** | **0.18** |

**Table 4. Batch Issuance Throughput**

| Batch Size (N) | Total Latency (s) | Throughput (Cred/s) | Avg. Latency/Cred (s) |
| :--- | :--- | :--- | :--- |
| 25 | 31.86 | 0.78 | 1.27 |
| 50 | 48.13 | 1.04 | 0.96 |
| 75 | 64.28 | 1.17 | 0.86 |

*Interpretation:* The measured latency for single issuance (avg. 15.77s) reflects the three-block confirmation cycle inherent in the protocol design. However, batching results show significant throughput optimization. Increasing the batch size from 25 to 75 students improved throughput from 0.78 to 1.17 credentials per second, effectively reducing the time-to-issuance per credential to 0.86s. This suggests the system is highly suitable for large-scale graduation events.

## 4.4. Verification and Reliability

Verification and revocation were tested to ensure end-to-end administrative control.

**Table 5. Verification and Revocation Performance**

| Operation | Measured Latency (s) | Result |
| :--- | :--- | :--- |
| **Credential Verification** | 0.21 | 100% Success |
| **Credential Revocation** | 4.96 | 100% Success |

*Interpretation:* Verification is near-instantaneous (0.21s), enabling seamless checks by third-party platforms. Revocation latency (4.96s) demonstrates that administrative corrections or "clawing back" credentials in cases of academic fraud can be performed within a single block interval.

## 4.5. Implications for ASA-as-SBT Feasibility

The experimental findings support the claim that utilizing ASA role-based controls is a highly practical alternative to complex smart contract-based SBT implementations. The primary advantages identified are:
1.  **Deployment Simplicity:** The system requires no custom smart contract code (TEAL), reducing the surface area for security vulnerabilities and eliminating the need for expensive security audits.
2.  **Cost Predictability:** Unlike gas-based models, Algorand’s fixed-fee structure allows institutions to forecast operational costs with near-perfect accuracy.
3.  **Low Barrier to Integration:** The reliance on standard SDK calls means that existing educational software can integrate blockchain credentialing with minimal modifications.

## 4.6. Limitations of the Current Testnet Evaluation

While the Testnet results are promising, several limitations should be noted:
1.  **Real-world Congestion:** Performance was measured under normal Testnet conditions. Extreme Mainnet congestion could potentially increase latency, though Algorand’s forkless consensus protocol mitigates this risk compared to other PoS networks.
2.  **USD Volatility:** While the ALGO fee is fixed at 0.001, the USD equivalent is subject to market volatility. However, given the low absolute ALGO requirement, the impact remains negligible for most use cases.
3.  **Client-Side Security:** This evaluation focused on on-chain performance. The security of the institution’s manager key and the student's private key remains a critical out-of-band requirement for system integrity.
