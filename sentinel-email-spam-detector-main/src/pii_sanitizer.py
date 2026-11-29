"""Enhanced PII and Sensitive Data Sanitization Module for SENTINEL.

Provides rigorous regex-based detection, masking, and audit logging for personal
identifiable information (PII) including:
- Personal email addresses
- Telephone numbers (US, international, spaced, parenthesized)
- Credit card and financial account numbers
- US Social Security numbers
- Physical street addresses and P.O. Boxes
- Bank routing and account numbers (ABA, IBAN)
- Corporate employee, badge, staff, and payroll identifiers
- Personal names in email salutations and sign-off signatures
- Internal corporate routing and forwarding metadata
"""

import re
from typing import Tuple, Dict, Any, List
from collections import Counter


class PIISanitizer:
    """Enterprise-grade PII detection and redaction engine with multi-entity audit tracking."""

    # 1. Email Addresses
    EMAIL_PATTERN = re.compile(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
        re.IGNORECASE
    )

    # 2. Telephone numbers: Standard US, international prefixes, dots, and spaced formats
    PHONE_PATTERN = re.compile(
        r'(?:(?:\b|(?<=\s)|\A)(?:\+?1[-.\s]*)?\(?[2-9]\d{2}\)?[-.\s]*\d{3}[-.\s]*\d{4}\b|\b\d{3}\s*-\s*\d{3}\s*-\s*\d{4}\b)'
    )

    # 3. Credit card numbers: 16 digits formatted with hyphens or spaces
    CARD_PATTERN = re.compile(
        r'\b(?:\d{4}[-\s]){3}\d{4}\b|\b\d{16}\b'
    )

    # 4. US Social Security numbers
    SSN_PATTERN = re.compile(
        r'\b\d{3}-\d{2}-\d{4}\b'
    )

    # 5. Physical street addresses and P.O. Boxes
    ADDRESS_PATTERN = re.compile(
        r'(?:\b\d{1,5}\s+[A-Za-z0-9\s.,]{2,25}?\b(?:Street|St\b|Avenue|Ave\b|Road|Rd\b|Boulevard|Blvd\b|Lane|Ln\b|Drive|Dr\b|Plaza|Plz\b|Court|Ct\b|Way\b|Circle|Cir\b|Highway|Hwy\b|Parkway|Pkwy\b|Pl\b)(?:\s*,?\s*(?:Suite|Ste|Apt|Unit|Floor|Fl)\s*[A-Za-z0-9#-]+)?(?:\s*,?\s*[A-Za-z\s]+,?\s*[A-Z]{2}\s+\d{5}(?:-\d{4})?)?|\b(?:P\.?\s*O\.?\s*Box\s+\d+)\b)',
        re.IGNORECASE
    )

    # 6. Bank routing and account numbers (ABA, ACH, IBAN)
    BANK_PATTERN = re.compile(
        r'(\b(?:routing\s*(?:#|number|num|no\.?)|aba\s*(?:#|number|num|no\.?)|bank\s*account\s*(?:#|number|num|no\.?)|account\s*(?:#|number|num|no\.?)|iban\s*[:#]?)\s*[:#]?[ \t]*)([0-9A-Za-z]{6,28})\b',
        re.IGNORECASE
    )

    # 7. Corporate employee IDs, badge numbers, staff IDs, payroll numbers
    EMPLOYEE_ID_PATTERN = re.compile(
        r'(\b(?:employee\s*(?:id|#|no\.?)|emp\s*(?:id|#|no\.?)|badge\s*(?:#|no\.?)|staff\s*(?:id|#|no\.?)|payroll\s*(?:id|#|no\.?))\s*[:#]?[ \t]*)([A-Za-z0-9_-]{4,12})\b',
        re.IGNORECASE
    )

    # 8. Person signatures in closing sign-offs (e.g., "Best regards,\nJohnathan Doe")
    SIG_PATTERN = re.compile(
        r'((?:\b(?:Best regards|Warm regards|Kind regards|Regards|Sincerely|Yours truly|Thanks & regards|Thanks|Thank you)[,:]?[ \t]*[\r\n]+[ \t]*)(?:Dr\.?\s+|Mr\.?\s+|Ms\.?\s+|Mrs\.?\s+)?)([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+){0,2})\b'
    )

    # 9. Person names in formal salutations (e.g., "Dear Vince Kaminski,")
    SALUT_PATTERN = re.compile(
        r'(\bDear\s+(?:Dr\.?\s+|Mr\.?\s+|Ms\.?\s+|Mrs\.?\s+)?)([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+){0,2})(?=[,:\n])'
    )

    # 10. Corporate internal routing & forwarding lines common in Enron memos
    ENRON_FORWARDING_PATTERN = re.compile(
        r'-+\s*forwarded by\s+[^/]+/[^/]+/[^/]+\s+on\s+\d{2}/\d{2}/\d{4}[^\n]*',
        re.IGNORECASE
    )

    def __init__(self):
        self.total_records_processed: int = 0
        self.records_with_pii: int = 0
        self.redaction_counts: Counter = Counter()

    def sanitize(self, text: str) -> Tuple[str, Dict[str, int]]:
        """Sanitize personal identifiable information from text.

        Args:
            text: Raw input string from email subject and/or body.

        Returns:
            Tuple of (sanitized_text, count_dict_of_redactions)
        """
        if not text:
            return "", {}

        local_counts: Dict[str, int] = {}
        cleaned = text

        # 1. Redact corporate internal forwarding headers
        fw_matches = len(self.ENRON_FORWARDING_PATTERN.findall(cleaned))
        if fw_matches:
            cleaned = self.ENRON_FORWARDING_PATTERN.sub('[INTERNAL_ROUTING_REDACTED]', cleaned)
            local_counts["internal_routing"] = fw_matches

        # 2. Redact Employee IDs
        emp_matches = len(self.EMPLOYEE_ID_PATTERN.findall(cleaned))
        if emp_matches:
            cleaned = self.EMPLOYEE_ID_PATTERN.sub(r'\1[ID_REDACTED]', cleaned)
            local_counts["employee_id"] = emp_matches

        # 3. Redact Bank details
        bank_matches = len(self.BANK_PATTERN.findall(cleaned))
        if bank_matches:
            cleaned = self.BANK_PATTERN.sub(r'\1[BANK_DETAILS_REDACTED]', cleaned)
            local_counts["bank_details"] = bank_matches

        # 4. Redact Physical Addresses
        addr_matches = len(self.ADDRESS_PATTERN.findall(cleaned))
        if addr_matches:
            cleaned = self.ADDRESS_PATTERN.sub('[ADDRESS_REDACTED]', cleaned)
            local_counts["physical_address"] = addr_matches

        # 5. Redact Social Security Numbers
        ssn_matches = len(self.SSN_PATTERN.findall(cleaned))
        if ssn_matches:
            cleaned = self.SSN_PATTERN.sub('[SSN_REDACTED]', cleaned)
            local_counts["ssn"] = ssn_matches

        # 6. Redact Credit Card Numbers
        card_matches = len(self.CARD_PATTERN.findall(cleaned))
        if card_matches:
            cleaned = self.CARD_PATTERN.sub('[CARD_REDACTED]', cleaned)
            local_counts["credit_card"] = card_matches

        # 7. Redact Email Addresses
        email_matches = len(self.EMAIL_PATTERN.findall(cleaned))
        if email_matches:
            cleaned = self.EMAIL_PATTERN.sub('[EMAIL_REDACTED]', cleaned)
            local_counts["email_address"] = email_matches

        # 8. Redact Phone Numbers
        phone_matches = len(self.PHONE_PATTERN.findall(cleaned))
        if phone_matches:
            cleaned = self.PHONE_PATTERN.sub('[PHONE_REDACTED]', cleaned)
            local_counts["phone_number"] = phone_matches

        # 9. Redact Sign-off Signature Names
        sig_matches = len(self.SIG_PATTERN.findall(cleaned))
        if sig_matches:
            cleaned = self.SIG_PATTERN.sub(r'\1[NAME_REDACTED]', cleaned)
            local_counts["person_name"] = local_counts.get("person_name", 0) + sig_matches

        # 10. Redact Salutation Names
        salut_matches = len(self.SALUT_PATTERN.findall(cleaned))
        if salut_matches:
            cleaned = self.SALUT_PATTERN.sub(r'\1[NAME_REDACTED]', cleaned)
            local_counts["person_name"] = local_counts.get("person_name", 0) + salut_matches

        # Update cumulative audit tracking
        self.total_records_processed += 1
        if local_counts:
            self.records_with_pii += 1
            for k, v in local_counts.items():
                self.redaction_counts[k] += v

        return cleaned, local_counts

    def get_audit_summary(self) -> Dict[str, Any]:
        """Return cumulative audit metrics of all sanitization operations."""
        return {
            "total_records_processed": self.total_records_processed,
            "records_with_pii": self.records_with_pii,
            "pct_records_with_pii": (
                round(self.records_with_pii / self.total_records_processed * 100, 2)
                if self.total_records_processed > 0 else 0.0
            ),
            "redactions_by_type": dict(self.redaction_counts),
            "total_pii_elements_redacted": sum(self.redaction_counts.values()),
        }
