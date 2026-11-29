"""Automated test suite for Enhanced PIISanitizer in SENTINEL.

Validates detection, masking, and metric tracking across:
- Email addresses
- Phone numbers (all formats)
- Credit card numbers
- Social Security numbers
- Physical street addresses and P.O. Boxes
- Bank routing and account numbers
- Employee IDs, badge numbers, staff IDs
- Signature names and salutation names
- False positive prevention on benign technical tokens
"""

import pytest
from src.pii_sanitizer import PIISanitizer


@pytest.fixture
def sanitizer():
    return PIISanitizer()


def test_email_redaction(sanitizer):
    text = "Contact support at helpdesk@company.org or admin+sec@cloud.co.uk."
    cleaned, counts = sanitizer.sanitize(text)
    assert "[EMAIL_REDACTED]" in cleaned
    assert "helpdesk@company.org" not in cleaned
    assert "admin+sec@cloud.co.uk" not in cleaned
    assert counts.get("email_address") == 2


def test_phone_number_formats(sanitizer):
    text = "Call 713 - 853 - 6349 or (800) 555-0199 or +1-202-555-0143 or 512.555.9921."
    cleaned, counts = sanitizer.sanitize(text)
    assert "[PHONE_REDACTED]" in cleaned
    assert "713 - 853 - 6349" not in cleaned
    assert "(800) 555-0199" not in cleaned
    assert "+1-202-555-0143" not in cleaned
    assert counts.get("phone_number") >= 3


def test_credit_card_and_ssn(sanitizer):
    text = "Card 4111-2222-3333-4444 was billed. SSN is 000-12-3456."
    cleaned, counts = sanitizer.sanitize(text)
    assert "[CARD_REDACTED]" in cleaned
    assert "[SSN_REDACTED]" in cleaned
    assert "4111-2222-3333-4444" not in cleaned
    assert "000-12-3456" not in cleaned
    assert counts.get("credit_card") == 1
    assert counts.get("ssn") == 1


def test_physical_address_and_po_box(sanitizer):
    text = "Ship goods to 18 Pale Dawn Pl, Houston, TX 77002 or P.O. Box 4500."
    cleaned, counts = sanitizer.sanitize(text)
    assert "[ADDRESS_REDACTED]" in cleaned
    assert "18 Pale Dawn Pl" not in cleaned
    assert "P.O. Box 4500" not in cleaned
    assert counts.get("physical_address") >= 1


def test_bank_details_and_routing(sanitizer):
    text = "Wire coordinates: Routing number: 021000021, Account Number: 9876543210, IBAN: GB29NWBK60161331926819."
    cleaned, counts = sanitizer.sanitize(text)
    assert "[BANK_DETAILS_REDACTED]" in cleaned
    assert "021000021" not in cleaned
    assert "9876543210" not in cleaned
    assert counts.get("bank_details") >= 2


def test_employee_and_staff_ids(sanitizer):
    text = "Employee ID : 90125268, Staff # 44102, Badge no. BG-8891."
    cleaned, counts = sanitizer.sanitize(text)
    assert "[ID_REDACTED]" in cleaned
    assert "90125268" not in cleaned
    assert "44102" not in cleaned
    assert counts.get("employee_id") >= 2


def test_salutation_and_signature_names(sanitizer):
    text = "Dear Vince Kaminski,\n\nHere are the notes.\n\nBest regards,\nJohnathan Doe"
    cleaned, counts = sanitizer.sanitize(text)
    assert "[NAME_REDACTED]" in cleaned
    assert "Vince Kaminski" not in cleaned
    assert "Johnathan Doe" not in cleaned
    assert counts.get("person_name") >= 2


def test_benign_text_no_false_positives(sanitizer):
    text = "Revenue grew 4.5% in Q3. Port 8080 returned HTTP 200 OK on October 24, 2026."
    cleaned, counts = sanitizer.sanitize(text)
    assert cleaned == text
    assert len(counts) == 0


def test_audit_summary_metrics(sanitizer):
    sanitizer.sanitize("Email me at user@test.com")
    sanitizer.sanitize("Clean benign message.")
    summary = sanitizer.get_audit_summary()
    assert summary["total_records_processed"] == 2
    assert summary["records_with_pii"] == 1
    assert summary["pct_records_with_pii"] == 50.0
    assert summary["total_pii_elements_redacted"] == 1
