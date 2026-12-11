"""Small client for the Xendit Payouts API (POST /v2/payouts)."""
import requests


BASE_URL = "https://api.xendit.co"


class XenditError(Exception):
    def __init__(self, message, definitive):
        super().__init__(message)
        # True  = Xendit refused the request, so no money was sent.
        # False = outcome unknown (timeout, server error), so do not pay again blindly.
        self.definitive = definitive


def _request(method, path, secret_key, **kwargs):
    try:
        response = requests.request(
            method, BASE_URL + path, auth=(secret_key, ""), timeout=30, **kwargs
        )
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise XenditError("No clear answer from Xendit. Check the status before retrying.", False) from error
    if response.status_code >= 400:
        message = data.get("message") or data.get("error_code") or "Xendit request failed"
        code = response.status_code
        raise XenditError(message, code < 500 and code not in (408, 409, 429))
    return data


def create_payout(secret_key, reference_id, channel_code, holder_name, account_number, amount, description):
    return _request(
        "POST", "/v2/payouts", secret_key,
        headers={"Idempotency-key": reference_id},
        json={
            "reference_id": reference_id,
            "channel_code": channel_code,
            "channel_properties": {
                "account_holder_name": holder_name,
                "account_number": account_number,
            },
            "amount": amount,
            "currency": "PHP",
            "description": description,
        },
    )


def get_payout(secret_key, payout_id):
    return _request("GET", f"/v2/payouts/{payout_id}", secret_key)


def find_payout(secret_key, reference_id):
    data = _request("GET", "/v2/payouts", secret_key, params={"reference_id": reference_id})
    matches = data.get("data") or []
    return matches[0] if matches else None
