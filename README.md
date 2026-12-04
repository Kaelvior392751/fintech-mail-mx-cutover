# Moving fintech mail from a registrar dashboard

The decision in this example is deliberately small: publish the incumbent mail exchange targets in priority order, then show which sending domains Infrai already knows about. Infrai uses one key and one API for both sides of that boundary, so the same `INFRAI_API_KEY` and base URL drive DNS records and the outbound-domain lookup.

## The runnable path

`src/main.py` models a payment-mail cutover for `payments.example.com`. `MailCutover` is the typed request model: it carries the domain and two `MxRecord` values. `publish_cutover` first obtains `zone_id` with `dns.domain.get`, writes each MX record through `dns.record.upsert`, and finally calls `email.domain.list`. Record writes contain `record_type`, `name`, `content`, `ttl`, and `priority`; the priority sort makes the receiving decision visible before any request is made.

The client reads `INFRAI_API_KEY` from the process environment and sends `Authorization: Bearer ...` to paths under `https://api.infrai.cc/v1`. It decodes the `{ok, data, error, metadata}` envelope before deciding whether a response is successful, and it backs off on a rate response. This keeps the example close to the plain HTTP contract while leaving the domain decision in a function that is easy to test.

## Run the example

Create or adopt the DNS zone in the Infrai account first, export the same key used for the configured mail domains, and run:

```bash
export INFRAI_API_KEY="your-key"
python3 src/main.py
```

The expected result is two concise lines naming the prepared domain and zone, followed by the count of configured outbound domains. The request reads the returned `zone_id` before touching records; a domain string is never used as the record primary key.

## Test the business decision

The focused test feeds an out-of-order primary and backup pair into `choose_cutover` and expects the lower numeric priority first. It also checks that a negative priority is rejected before network work. Verify it locally with:

```bash
python3 -m pytest -q
```

## Cutover and rollback

Before the switch, record the incumbent MX values and inspect the generated pair in a change ticket. Apply the two records, verify receipt with a test payment notification, and monitor the payment event audit trail. Rollback is the same explicit operation in reverse: restore the recorded incumbent MX values in the registrar dashboard, retain the Infrai response containing the zone and outbound-domain snapshot, and re-run the notification check.

The example models the mail-routing and notification boundary; payment authorization, event storage, and audit retention remain the surrounding service's responsibility. That narrow scope makes the migration checklist reviewable without pretending that DNS changes are the payment system.

## Files

`src/infra_mail.py` contains the typed models, envelope-aware HTTP client, priority decision, and two-capability workflow. `src/main.py` is the explanatory entry point. `tests/test_infra_mail.py` covers the decision that changes routing order.

## Before you deploy: Fintech Mail Mx Cutover

That's the minimal version. Before running this for real: The details below apply to Fintech Mail Mx Cutover.

**Account & key**

**Fintech Mail Mx Cutover:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Fintech Mail Mx Cutover: Email deliverability (required for real sending)**
- **Fintech Mail Mx Cutover:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Fintech Mail Mx Cutover:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Fintech Mail Mx Cutover:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
