import time
import json
import statistics
from typing import List, Dict, Any
from algosdk import account, transaction
from algosdk.mnemonic import to_private_key, from_private_key
from algosdk.v2client import algod

import ssl

# Bypass SSL certificate verification for local environments with certificate issues
ssl_context = ssl._create_unverified_context()

ALGOD_ADDRESS = "https://testnet-api.algonode.cloud"
ALGOD_TOKEN = ""

ISSUER_MNEMONIC = "often pilot scrub find assist mesh insane ship ripple humor club because satisfy sure feel merit rose rally snack soup police leisure cool abstract among"

def get_client() -> algod.AlgodClient:
    # Use the unverified context to bypass SSL issues
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context))
    urllib.request.install_opener(opener)
    return algod.AlgodClient(ALGOD_TOKEN, ALGOD_ADDRESS)

def wait_for_confirmation(client: algod.AlgodClient, txid: str) -> dict:
    last_round = client.status().get('last-round')
    while True:
        txinfo = client.pending_transaction_info(txid)
        if txinfo.get('confirmed-round', 0) > 0:
            return txinfo
        elif txinfo.get('pool-error'):
            raise Exception(f"Transaction Pool Error: {txinfo['pool-error']}")
        client.status_after_block(last_round + 1)
        last_round += 1

def create_asa(client: algod.AlgodClient, issuer_private_key: str, issuer_address: str) -> int:
    params = client.suggested_params()
    txn = transaction.AssetConfigTxn(
        sender=issuer_address,
        sp=params,
        total=1_000_000,
        default_frozen=False,
        unit_name="CRED",
        asset_name="Micro-Credential",
        manager=issuer_address,
        reserve=issuer_address,
        freeze=issuer_address,
        clawback=issuer_address,
        url="https://example.com/credential",
        decimals=0
    )
    signed_txn = txn.sign(issuer_private_key)
    txid = client.send_transaction(signed_txn)
    txinfo = wait_for_confirmation(client, txid)
    return txinfo['asset-index']

def fund_accounts(client: algod.AlgodClient, funder_private_key: str, funder_address: str, receivers: List[str], amount: int):
    print(f"Funding {len(receivers)} accounts with {amount} microAlgos each...")
    params = client.suggested_params()
    txids = []
    
    # We can group them, but to avoid group size limit, just send them concurrently and wait for the last one
    for receiver in receivers:
        txn = transaction.PaymentTxn(funder_address, params, receiver, amount)
        signed_txn = txn.sign(funder_private_key)
        txid = client.send_transaction(signed_txn)
        txids.append(txid)
        
    if txids:
        wait_for_confirmation(client, txids[-1])
    print("Funding complete.")

def measure_single_issuance(client: algod.AlgodClient, issuer_pk: str, issuer_addr: str, asset_id: int, student_pk: str, student_addr: str) -> Dict[str, Any]:
    metrics = {}
    
    # 1. Opt-in
    params = client.suggested_params()
    start_time = time.time()
    optin_txn = transaction.AssetTransferTxn(student_addr, params, student_addr, 0, asset_id)
    optin_txid = client.send_transaction(optin_txn.sign(student_pk))
    wait_for_confirmation(client, optin_txid)
    metrics['optin_latency'] = time.time() - start_time
    metrics['optin_fee'] = params.fee

    # 2. Transfer
    params = client.suggested_params()
    start_time = time.time()
    transfer_txn = transaction.AssetTransferTxn(issuer_addr, params, student_addr, 1, asset_id)
    transfer_txid = client.send_transaction(transfer_txn.sign(issuer_pk))
    wait_for_confirmation(client, transfer_txid)
    metrics['transfer_latency'] = time.time() - start_time
    metrics['transfer_fee'] = params.fee

    # 3. Freeze
    params = client.suggested_params()
    start_time = time.time()
    freeze_txn = transaction.AssetFreezeTxn(issuer_addr, params, asset_id, student_addr, True)
    freeze_txid = client.send_transaction(freeze_txn.sign(issuer_pk))
    wait_for_confirmation(client, freeze_txid)
    metrics['freeze_latency'] = time.time() - start_time
    metrics['freeze_fee'] = params.fee

    metrics['total_latency'] = metrics['optin_latency'] + metrics['transfer_latency'] + metrics['freeze_latency']
    metrics['total_fee'] = metrics['optin_fee'] + metrics['transfer_fee'] + metrics['freeze_fee']
    
    return metrics

def measure_batch_issuance(client: algod.AlgodClient, issuer_pk: str, issuer_addr: str, asset_id: int, students: List[tuple]) -> Dict[str, Any]:
    # We will do batch opt-ins, then batch transfers, then batch freezes
    metrics = {}
    
    # Batch Opt-in
    params = client.suggested_params()
    start_time = time.time()
    optin_txids = []
    for stud_pk, stud_addr in students:
        optin_txn = transaction.AssetTransferTxn(stud_addr, params, stud_addr, 0, asset_id)
        optin_txids.append(client.send_transaction(optin_txn.sign(stud_pk)))
    if optin_txids:
        wait_for_confirmation(client, optin_txids[-1])
    metrics['batch_optin_latency'] = time.time() - start_time
    metrics['optin_fee_per_student'] = params.fee
    
    # Batch Transfer
    params = client.suggested_params()
    start_time = time.time()
    transfer_txids = []
    for _, stud_addr in students:
        transfer_txn = transaction.AssetTransferTxn(issuer_addr, params, stud_addr, 1, asset_id)
        transfer_txids.append(client.send_transaction(transfer_txn.sign(issuer_pk)))
    if transfer_txids:
        wait_for_confirmation(client, transfer_txids[-1])
    metrics['batch_transfer_latency'] = time.time() - start_time
    metrics['transfer_fee_per_student'] = params.fee
    
    # Batch Freeze
    params = client.suggested_params()
    start_time = time.time()
    freeze_txids = []
    for _, stud_addr in students:
        freeze_txn = transaction.AssetFreezeTxn(issuer_addr, params, asset_id, stud_addr, True)
        freeze_txids.append(client.send_transaction(freeze_txn.sign(issuer_pk)))
    if freeze_txids:
        wait_for_confirmation(client, freeze_txids[-1])
    metrics['batch_freeze_latency'] = time.time() - start_time
    metrics['freeze_fee_per_student'] = params.fee
    
    metrics['total_batch_latency'] = metrics['batch_optin_latency'] + metrics['batch_transfer_latency'] + metrics['batch_freeze_latency']
    metrics['throughput_cred_per_sec'] = len(students) / metrics['total_batch_latency']
    metrics['batch_size'] = len(students)
    return metrics

def verification_scenario(client: algod.AlgodClient, asset_id: int, student_addr: str) -> Dict[str, Any]:
    metrics = {}
    start_time = time.time()
    
    # Verify holding and frozen status
    account_info = client.account_info(student_addr)
    assets = account_info.get('assets', [])
    
    has_asset = False
    is_frozen = False
    amount = 0
    for asset in assets:
        if asset['asset-id'] == asset_id:
            has_asset = True
            is_frozen = asset['is-frozen']
            amount = asset['amount']
            break
            
    metrics['verification_latency'] = time.time() - start_time
    metrics['has_asset'] = has_asset
    metrics['is_frozen'] = is_frozen
    metrics['amount'] = amount
    
    return metrics

def revocation_scenario(client: algod.AlgodClient, issuer_pk: str, issuer_addr: str, asset_id: int, student_addr: str) -> Dict[str, Any]:
    metrics = {}
    params = client.suggested_params()
    
    # Clawback (Revoke)
    start_time = time.time()
    clawback_txn = transaction.AssetTransferTxn(
        sender=issuer_addr,
        sp=params,
        receiver=issuer_addr,
        amt=1,
        index=asset_id,
        revocation_target=student_addr
    )
    clawback_txid = client.send_transaction(clawback_txn.sign(issuer_pk))
    wait_for_confirmation(client, clawback_txid)
    
    metrics['revocation_latency'] = time.time() - start_time
    metrics['revocation_fee'] = params.fee
    return metrics

def run_experiments():
    client = get_client()
    issuer_private_key = to_private_key(ISSUER_MNEMONIC)
    issuer_address = account.address_from_private_key(issuer_private_key)
    
    account_info = client.account_info(issuer_address)
    balance = account_info.get('amount', 0)
    print(f"Issuer Address: {issuer_address}")
    print(f"Issuer Balance: {balance / 1e6} ALGO")
    
    # We need to fund 20 (single) + 25 + 50 + 75 = 170 students
    # Each needs 0.2 ALGO = 200,000 microAlgos
    # Total needed = 195 * 0.2 = 39 ALGO + some fees for issuer = ~40 ALGO.
    # So if balance is < 40_000_000, we warn.
    if balance < 40_000_000:
        print(f"WARNING: Issuer balance is low ({balance / 1e6} ALGO). Please fund {issuer_address} with at least 40 ALGO via Testnet Dispenser.")
        return
    
    print("Creating ASA...")
    asset_id = create_asa(client, issuer_private_key, issuer_address)
    print(f"Created ASA ID: {asset_id}")

    # Generate all students
    all_students = [account.generate_account() for _ in range(170)]
    
    # Fund all students in batches of 16 to avoid congestion
    print("Funding all 170 students...")
    receivers = [s[1] for s in all_students]
    for i in range(0, len(receivers), 16):
        fund_accounts(client, issuer_private_key, issuer_address, receivers[i:i+16], 202_000)
    
    # 1. Single Issuance (20 students)
    print("Running Single Issuance Experiments (N=20)...")
    single_students = all_students[:20]
    single_metrics = []
    for i, (stud_pk, stud_addr) in enumerate(single_students):
        try:
            m = measure_single_issuance(client, issuer_private_key, issuer_address, asset_id, stud_pk, stud_addr)
            single_metrics.append(m)
            print(f"  Run {i+1}/20 completed. Total latency: {m['total_latency']:.2f}s")
        except Exception as e:
            print(f"  Run {i+1}/20 failed: {e}")

    # 2. Batch Issuance
    print("Running Batch Issuance Experiments (N=25, 50, 100)...")
    batch_metrics = {}
    
    batch_25_students = all_students[20:45]
    batch_metrics['25'] = measure_batch_issuance(client, issuer_private_key, issuer_address, asset_id, batch_25_students)
    print(f"  Batch 25 throughput: {batch_metrics['25']['throughput_cred_per_sec']:.2f} cred/s")
    
    batch_50_students = all_students[45:95]
    batch_metrics['50'] = measure_batch_issuance(client, issuer_private_key, issuer_address, asset_id, batch_50_students)
    print(f"  Batch 50 throughput: {batch_metrics['50']['throughput_cred_per_sec']:.2f} cred/s")
    
    batch_75_students = all_students[95:170]
    batch_metrics['75'] = measure_batch_issuance(client, issuer_private_key, issuer_address, asset_id, batch_75_students)
    print(f"  Batch 75 throughput: {batch_metrics['75']['throughput_cred_per_sec']:.2f} cred/s")

    # 3. Verification Scenario
    print("Running Verification Scenario...")
    verification_student = single_students[0][1]
    verif_metrics = verification_scenario(client, asset_id, verification_student)
    print(f"  Verification latency: {verif_metrics['verification_latency']:.4f}s")

    # 4. Revocation Scenario
    print("Running Revocation Scenario...")
    revoke_student = single_students[0]
    revoc_metrics = revocation_scenario(client, issuer_private_key, issuer_address, asset_id, revoke_student[1])
    print(f"  Revocation latency: {revoc_metrics['revocation_latency']:.2f}s")

    # Save all metrics
    final_results = {
        "single_metrics": single_metrics,
        "batch_metrics": batch_metrics,
        "verification_metrics": verif_metrics,
        "revocation_metrics": revoc_metrics
    }
    with open("metrics.json", "w") as f:
        json.dump(final_results, f, indent=2)

    print("All experiments completed successfully.")

if __name__ == "__main__":
    run_experiments()
