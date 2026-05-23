# API Documentation

## Shared Secret and Signature

- Shared secret: `test_secret`
- Signature header: `X-Razorpay-Signature`
- Signature algorithm: `HMAC-SHA256`
- Computed as:

```python
import hmac, hashlib
expected = hmac.new(b"test_secret", raw_body, hashlib.sha256).hexdigest()
```

---

## POST /webhook/payments

### Description
Accepts payment webhook events from mocked payment providers, validates the request, deduplicates by `event_id`, and stores the full payload.

### Headers
- `Content-Type: application/json`
- `X-Razorpay-Signature: <signature>`

### Request Body
Accepts JSON payloads in Razorpay style and generic PayPal-like style.

### Success Response
- Status: `201 Created`
- Body:
```json
{
  "status": "accepted",
  "event_id": "evt_auth_014",
  "payment_id": "pay_014"
}
```

### Duplicate Event Response
- Status: `200 OK`
- Body:
```json
{
  "status": "duplicate",
  "event_id": "evt_auth_014"
}
```

### Error Responses
- `400 Bad Request`: invalid JSON or unsupported payload format
- `403 Forbidden`: missing or invalid signature

---

## GET /payments/{payment_id}/events

### Description
Returns all stored webhook events for the requested payment ID, sorted by receipt time.

### Path Parameters
- `payment_id` (string): payment identifier to query

### Success Response
- Status: `200 OK`
- Body:
```json
[
  {
    "event_type": "payment_authorized",
    "received_at": "2025-07-08T12:00:00Z"
  },
  {
    "event_type": "payment_captured",
    "received_at": "2025-07-08T12:01:23Z"
  }
]
```

### Notes
- If no events exist for the payment ID, an empty array is returned.

---

## Sample Webhook Payloads

`mock_payloads/payment_authorized.json`
```json
{
  "event": "payment.authorized",
  "payload": {
    "payment": {
      "entity": {
        "id": "pay_014",
        "status": "authorized",
        "amount": 5000,
        "currency": "INR"
      }
    }
  },
  "created_at": 1751889865,
  "id": "evt_auth_014"
}
```

`mock_payloads/payment_captured.json`
```json
{
  "event": "payment.captured",
  "payload": {
    "payment": {
      "entity": {
        "id": "pay_004",
        "status": "captured",
        "amount": 4000,
        "currency": "INR"
      }
    }
  },
  "created_at": 1751886985,
  "id": "evt_cap_004"
}
```

`mock_payloads/payment_failed.json`
```json
{
  "event": "payment.failed",
  "payload": {
    "payment": {
      "entity": {
        "id": "pay_001",
        "status": "failed",
        "amount": 1000,
        "currency": "INR"
      }
    }
  },
  "created_at": 1751886085,
  "id": "evt_fail_001"
}
```
