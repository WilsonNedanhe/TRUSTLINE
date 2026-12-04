# TrustLine ZW — Tariff Registry

The tariff registry lives in `app/data/tariffs.json`. It is the single
source of truth for every expected-charge calculation.

## ⚠ Current state: synthetic demonstration data only

**Every entry currently in the registry is a SYNTHETIC_DEMO.** No real
Econet, EcoCash, NetOne, or Telecel tariff has been published in
TrustLine. The demonstration entries exist so the calculation engine,
API, and frontend can be developed and tested end-to-end. Results
computed from them are illustrative only and are labelled as such in
every API response (`tariff_verification: "SYNTHETIC_DEMO"`) and in the
UI ("Synthetic demonstration tariff — not an official operator rate").

## Registry schema

| Field | Type | Notes |
|---|---|---|
| `id` | string | Unique, stable identifier |
| `operator` | string | Econet, EcoCash, NetOne, Telecel |
| `service_category` | string | One of the supported service types |
| `currency` | string | USD or ZWG (no conversion ever) |
| `rate` | decimal string or null | Per `billing_unit` charge |
| `billing_unit` | string | minute, sms, MB, per_transaction, ... |
| `fixed_fee` | decimal string | Flat component |
| `percentage_fee` | decimal string or null | Percent of transaction amount |
| `tiers` | array | `{ up_to, charge }` — last tier has `up_to: null` |
| `minimum_charge` | decimal string or null | Floor |
| `maximum_charge` | decimal string or null | Cap |
| `tax_included` | boolean | Whether rates include tax |
| `rounding_rule` | string | `UP_2`, `DOWN_2`, or `HALF_UP_2` |
| `effective_date` | ISO date | Entry activates on this date |
| `expiry_date` | ISO date or null | Entry expires after this date |
| `source_url` | string | Official published source |
| `verification_status` | `SYNTHETIC_DEMO` or `VERIFIED` | See below |
| `last_verified` | ISO date or null | Last verification against source |

## How to add an independently verified tariff

1. **Find the official published source.** Acceptable sources: the
   operator's own website, an official USSD tariff listing, POTRAZ
   publications, or a printed schedule bearing the operator's name.
   Blog posts, social media, and third-party aggregators are NOT
   acceptable.

2. **Record the source URL and the date you checked it.** These go into
   `source_url` and `last_verified`.

3. **Add the entry to `app/data/tariffs.json`** with
   `"verification_status": "VERIFIED"`. Copy the field structure from an
   existing entry. Decimal values are strings (e.g. `"0.15"`), never
   numbers, to preserve exactness in JSON.

4. **Expire or supersede carefully.** If an existing entry covers the
   same operator/service/currency, give the new entry a later
   `effective_date` and set the old entry's `expiry_date` to the day
   before. The lookup picks the active entry; expired entries are
   excluded automatically.

5. **Add a regression test** in `tests/test_charge_explainer.py`
   asserting the expected charge for a typical transaction under the new
   entry, so future edits cannot silently change the calculation.

6. **Set a re-verification cadence.** Operators revise tariffs; treat
   `last_verified` older than 90 days as stale, re-check the source, and
   either confirm or expire the entry.

## Verification policy

- `SYNTHETIC_DEMO` — fabricated demonstration data. Never presented as
  an official rate; UI and API both label it.
- `VERIFIED` — checked against an official published source, with URL
  and date recorded. Only these should exist in a production deployment.
- No other status values are accepted; the loader skips entries with
  unknown statuses.
- Tariff entries are never invented, interpolated, or converted between
  currencies.

## Supported services

`send_money`, `cash_out`, `wallet_topup`, `bank_to_wallet`, `voice_call`,
`sms`, `data_bundle`, `data_payg`

Adding a new service type requires updating
`SERVICE_CATEGORIES` in `app/core/tariff_registry.py`, the extraction
prompt's allowed list, and the frontend `CHARGE_SERVICES` constant.
