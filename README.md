# PyGDO Payment Admin

A checkout processor modelled after PHPGDO PaymentAdmin. Administrators can
complete their own purchases without sending money to an external provider.
This is a payment processor, not an administration interface.

## Installation

Clone this repository into `gdo/payment_admin` in your PyGDO installation and
install the `payment_admin` module using `gdoadm.py install payment_admin`.
Requires the `payment` module with `PaymentModule` and
`GDO_Order.complete(capture_id, processor=None)` support.

## Configuration

`paymentadmin_allow_staff` defaults to `0`. Enable it to also allow users with
the `staff` permission to buy for free. Administrators are always eligible.
Other users cannot select or invoke this processor. Install only where this
privilege is intended; purchases can grant real products or credits.

## Checkout

Uses the normal POST/CSRF-protected payment chooser. Roles and order ownership
are checked again during execution. The normal order fulfilment runs in the
same database transaction as the paid marker and processor attribution.
Replaying an order does not fulfil it twice. No external money moves; a paid
order here means administrative fulfilment, not receipt of funds.

User settings and the credits display are refreshed after completion.

## Tests

From the PyGDO root:

```sh
.venv/bin/python -m unittest gdo.payment_admin.test.test_processor -v
```
