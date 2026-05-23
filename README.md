# Payment Webhook Listener

A minimal webhook system for mock payment provider events. It accepts webhook calls, validates a simulated HMAC signature, deduplicates events, stores incoming payloads in SQLite, and exposes a query API by payment ID.

## Setup

1. Activate the workspace virtual environment:
   - PowerShell: `.\.env\Scripts\Activate.ps1`
   - Command Prompt: `.\.env\Scripts\activate.bat`

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the app:
   ```bash
   python app.py
   ```

The service will listen on `http://localhost:8000`.

## Testing

Send a webhook to the listener:

```bash
curl -X POST http://localhost:8000/webhook/payments \
  -H "Content-Type: application/json" \
  -H "X-Razorpay-Signature: $(python -c "import hmac,hashlib; print(hmac.new(b'test_secret', open('mock_payloads/payment_authorized.json','rb').read(), hashlib.sha256).hexdigest())")" \
  -d @mock_payloads/payment_authorized.json
```

Fetch events for a payment:

```bash
curl http://localhost:8000/payments/pay_014/events
```

## Notes

- Shared secret: `test_secret`
- The listener supports Razorpay-style mock payloads and a generic PayPal-like structure.
- Duplicate `event_id` values are ignored and return a safe `duplicate` response.
