# Idempotency and reconciliation

**Idempotency is the host's job.** `idempotency_key` binds a call to your intent; anyshipping does not
deduplicate calls. EasyPost and Shippo document no idempotency mechanism, so two `purchase` calls for the
same intent (two workers, a retry after a crash, a double click) can buy two labels. Before a purchase or a
refund:
- reserve the intent durably and atomically, e.g. insert a row with a unique constraint on the key and
  commit it before the paid call;
- let only the caller that created the reservation make the call; others wait for its recorded outcome;
- record the outcome. After `OperationOutcomeUnknown`, never call again for that intent: reconcile with
  `get_purchase`, or review manually when `reconciliation_ref` is `None`.

The fake backend deduplicates keys in memory, for tests only. Shippo receives the key as the transaction
`metadata` (at most 100 characters), so a label can be traced back to its intent.

The [quickstart](quickstart.md) shows the reconciliation branch:

```python
try:
    purchase = shipping.purchase(request, quote, idempotency_key="order-1001-label-1")
except PurchaseOutcomeUnknown as exc:
    if exc.reconciliation_ref is None:  # the provider gave no reference (e.g. Shippo timeout):
        raise                           # escalate to manual review, never retry blindly
    purchase = shipping.get_purchase(exc.reconciliation_ref)  # reconcile; never retry blindly
```

In a Django project, the read-only `reconcile_purchase` task can run the reconciliation in the background:
see [Django Tasks](django.md#django-tasks-django-6-0). There is intentionally no purchase task.
