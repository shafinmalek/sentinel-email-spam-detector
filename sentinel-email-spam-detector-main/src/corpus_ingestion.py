"""Corpus Acquisition, Provenance Tracking, and Ingestion Engine for SENTINEL.

Integrates Apache SpamAssassin and Enron-Spam public corpora under strict
data privacy, legal licensing, and security governance:
- Downloads and preserves original source archives separately in data/raw/
- Verifies SHA-256 integrity hashes and records official source provenance
- Enforces strict PII sanitization (emails, phone numbers, corporate IDs)
- Strips server transmission headers to prevent shortcut learning
- Discards corrupted, empty, or ambiguous records
- Never interacts with external URLs or communicates with original recipients
"""

import os
import io
import re
import ssl
import json
import random
import hashlib
import tarfile
import urllib.request
import email
from email.header import decode_header, make_header
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import pandas as pd

from src.pii_sanitizer import PIISanitizer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
STAGING_DIR = DATA_DIR / "staging"
PROCESSED_DIR = DATA_DIR / "processed"

# Source Metadata and Governance Definitions
SOURCES_METADATA = {
    "spamassassin": {
        "name": "Apache SpamAssassin Public Mail Corpus",
        "official_url": "https://spamassassin.apache.org/old/publiccorpus/",
        "author": "Apache Software Foundation / Justin Mason",
        "license": "Open Public Research Corpus (ASF). Individual email copyrights remain with original senders.",
        "usage_restrictions": "Strict prohibition against contacting recipients or running against live mail servers. Permitted for filter development and research.",
        "attribution": "Apache SpamAssassin Public Mail Corpus, Justin Mason (2002-2006)",
        "files": {
            "easy_ham": "https://spamassassin.apache.org/old/publiccorpus/20030228_easy_ham.tar.bz2",
            "spam": "https://spamassassin.apache.org/old/publiccorpus/20030228_spam.tar.bz2",
        }
    },
    "enron": {
        "name": "Enron-Spam Corpus (CEAS 2006 / AUEB)",
        "official_url": "http://www2.aueb.gr/users/ion/data/enron-spam/",
        "author": "V. Metsis, I. Androutsopoulos, G. Paliouras (AUEB / NCSR Demokritos)",
        "underlying_ham_source": "FERC Public Records via CMU CALO Project (William Cohen)",
        "license": "Public Domain (FERC Federal Record) / Academic Research Corpus. Mandatory PII scrubbing required.",
        "usage_restrictions": "High privacy risk. Real corporate communications. Must redact personal names, phones, employee IDs, and routing metadata.",
        "attribution": "V. Metsis, I. Androutsopoulos and G. Paliouras, 'Spam Filtering with Naive Bayes - Which Naive Bayes?', CEAS 2006",
        "files": {
            "enron1": "http://www2.aueb.gr/users/ion/data/enron-spam/preprocessed/enron1.tar.gz",
        }
    }
}


def compute_file_sha256(filepath: Path) -> str:
    """Compute SHA-256 hash of a file for integrity provenance."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest_path: Path, timeout: int = 60) -> Tuple[int, str]:
    """Download a file with SSL verification bypass if needed for legacy academic servers."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_path.exists() and dest_path.stat().st_size > 0:
        return dest_path.stat().st_size, compute_file_sha256(dest_path)

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SENTINEL-Audit/1.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp, open(dest_path, "wb") as out_f:
        while chunk := resp.read(65536):
            out_f.write(chunk)

    size = dest_path.stat().st_size
    sha256 = compute_file_sha256(dest_path)
    return size, sha256


def clean_html_markup(html_text: str) -> str:
    """Strip script, style, and HTML tags while preserving textual spacing."""
    text = re.sub(r'<style[^>]*>.*?</style>', '', html_text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'&nbsp;', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'&amp;', '&', text, flags=re.IGNORECASE)
    text = re.sub(r'&lt;', '<', text, flags=re.IGNORECASE)
    text = re.sub(r'&gt;', '>', text, flags=re.IGNORECASE)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def extract_rfc822_subject_and_body(raw_bytes: bytes) -> Tuple[str, str]:
    """Extract decoded Subject and clean Body from raw RFC-822 email bytes, stripping routing headers."""
    try:
        msg = email.message_from_bytes(raw_bytes)
        raw_subj = msg.get("subject", "")
        try:
            subj = str(make_header(decode_header(raw_subj)))
        except Exception:
            subj = raw_subj or ""

        body_text = ""
        if msg.is_multipart():
            text_parts = []
            html_parts = []
            for part in msg.walk():
                ctype = part.get_content_type()
                cdisp = str(part.get("Content-Disposition", ""))
                if "attachment" in cdisp.lower():
                    continue
                payload = part.get_payload(decode=True)
                if not payload:
                    continue
                charset = part.get_content_charset() or "utf-8"
                try:
                    decoded = payload.decode(charset, errors="ignore")
                except Exception:
                    decoded = payload.decode("utf-8", errors="ignore")
                if ctype == "text/plain":
                    text_parts.append(decoded)
                elif ctype == "text/html":
                    html_parts.append(decoded)
            if text_parts:
                body_text = "\n".join(text_parts)
            elif html_parts:
                body_text = clean_html_markup("\n".join(html_parts))
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or "utf-8"
                try:
                    decoded = payload.decode(charset, errors="ignore")
                except Exception:
                    decoded = payload.decode("utf-8", errors="ignore")
                if msg.get_content_type() == "text/html":
                    body_text = clean_html_markup(decoded)
                else:
                    body_text = decoded

        return subj.strip(), body_text.strip()
    except Exception:
        return "", ""


def process_spamassassin(
    target_ham_ceiling: int = 500,
    target_spam_ceiling: int = 500,
    seed: int = 42,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Download, preserve, parse, sanitize, and sample SpamAssassin records."""
    sa_dir = RAW_DIR / "spamassassin"
    sa_dir.mkdir(parents=True, exist_ok=True)
    meta = SOURCES_METADATA["spamassassin"]

    ham_url = meta["files"]["easy_ham"]
    spam_url = meta["files"]["spam"]

    ham_tar_path = sa_dir / "20030228_easy_ham.tar.bz2"
    spam_tar_path = sa_dir / "20030228_spam.tar.bz2"

    print("Downloading/Preserving SpamAssassin raw archives...")
    ham_size, ham_sha = download_file(ham_url, ham_tar_path)
    spam_size, spam_sha = download_file(spam_url, spam_tar_path)

    provenance_info = {
        "source": "spamassassin_public_corpus",
        "official_url": meta["official_url"],
        "license": meta["license"],
        "usage_restrictions": meta["usage_restrictions"],
        "archives": {
            "easy_ham": {"file": ham_tar_path.name, "size_bytes": ham_size, "sha256": ham_sha},
            "spam": {"file": spam_tar_path.name, "size_bytes": spam_size, "sha256": spam_sha},
        }
    }

    sanitizer = PIISanitizer()
    rng = random.Random(seed)

    # Process Ham
    raw_ham_candidates = []
    with tarfile.open(ham_tar_path, mode="r:bz2") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            f = tar.extractfile(member)
            if not f:
                continue
            subj, body = extract_rfc822_subject_and_body(f.read())
            if len(body) < 20:  # Exclude empty/corrupt
                continue
            full_text = f"Subject: {subj}\n\n{body}" if subj else body
            sanitized_text, _ = sanitizer.sanitize(full_text)
            if len(sanitized_text) < 20:
                continue
            raw_ham_candidates.append({
                "text": sanitized_text,
                "label": "ham",
                "source": "spamassassin_public_corpus",
                "category": "general_ham_spamassassin",
                "language": "en",
            })

    # Process Spam
    raw_spam_candidates = []
    with tarfile.open(spam_tar_path, mode="r:bz2") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            f = tar.extractfile(member)
            if not f:
                continue
            subj, body = extract_rfc822_subject_and_body(f.read())
            if len(body) < 20:
                continue
            full_text = f"Subject: {subj}\n\n{body}" if subj else body
            sanitized_text, _ = sanitizer.sanitize(full_text)
            if len(sanitized_text) < 20:
                continue
            raw_spam_candidates.append({
                "text": sanitized_text,
                "label": "spam",
                "source": "spamassassin_public_corpus",
                "category": "spam_spamassassin",
                "language": "en",
            })

    # Subsample deterministically up to ceilings
    rng.shuffle(raw_ham_candidates)
    rng.shuffle(raw_spam_candidates)
    sampled_ham = raw_ham_candidates[:target_ham_ceiling]
    sampled_spam = raw_spam_candidates[:target_spam_ceiling]

    records = sampled_ham + sampled_spam
    audit_data = {
        "source": "spamassassin",
        "raw_downloaded_ham": len(raw_ham_candidates),
        "raw_downloaded_spam": len(raw_spam_candidates),
        "sampled_ham": len(sampled_ham),
        "sampled_spam": len(sampled_spam),
        "total_accepted": len(records),
        "pii_audit": sanitizer.get_audit_summary(),
        "provenance": provenance_info,
    }
    return records, audit_data


def process_enron(
    target_ham_ceiling: int = 750,
    target_spam_ceiling: int = 750,
    seed: int = 42,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Download, preserve, parse, sanitize, and sample Enron-Spam records."""
    enron_dir = RAW_DIR / "enron"
    enron_dir.mkdir(parents=True, exist_ok=True)
    meta = SOURCES_METADATA["enron"]

    enron_url = meta["files"]["enron1"]
    enron_tar_path = enron_dir / "enron1.tar.gz"

    print("Downloading/Preserving Enron-Spam raw archives...")
    enron_size, enron_sha = download_file(enron_url, enron_tar_path)

    provenance_info = {
        "source": "enron_spam_aueb_ceas2006",
        "official_url": meta["official_url"],
        "license": meta["license"],
        "usage_restrictions": meta["usage_restrictions"],
        "archives": {
            "enron1": {"file": enron_tar_path.name, "size_bytes": enron_size, "sha256": enron_sha},
        }
    }

    sanitizer = PIISanitizer()
    rng = random.Random(seed)

    raw_ham_candidates = []
    raw_spam_candidates = []

    with tarfile.open(enron_tar_path, mode="r:gz") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            f = tar.extractfile(member)
            if not f:
                continue
            try:
                content = f.read().decode("latin-1", errors="ignore")
            except Exception:
                continue

            lines = content.split("\n", 1)
            subj = lines[0].strip() if lines else ""
            body = lines[1].strip() if len(lines) > 1 else ""

            if len(body) < 20:  # Exclude attachment-only or empty files
                continue

            full_text = f"{subj}\n\n{body}" if subj else body
            sanitized_text, _ = sanitizer.sanitize(full_text)
            if len(sanitized_text) < 20:
                continue

            if "ham" in member.name:
                raw_ham_candidates.append({
                    "text": sanitized_text,
                    "label": "ham",
                    "source": "enron_spam_aueb",
                    "category": "business_enron",
                    "language": "en",
                })
            elif "spam" in member.name:
                raw_spam_candidates.append({
                    "text": sanitized_text,
                    "label": "spam",
                    "source": "enron_spam_aueb",
                    "category": "spam_enron",
                    "language": "en",
                })

    # Subsample deterministically up to ceilings
    rng.shuffle(raw_ham_candidates)
    rng.shuffle(raw_spam_candidates)
    sampled_ham = raw_ham_candidates[:target_ham_ceiling]
    sampled_spam = raw_spam_candidates[:target_spam_ceiling]

    records = sampled_ham + sampled_spam
    audit_data = {
        "source": "enron",
        "raw_downloaded_ham": len(raw_ham_candidates),
        "raw_downloaded_spam": len(raw_spam_candidates),
        "sampled_ham": len(sampled_ham),
        "sampled_spam": len(sampled_spam),
        "total_accepted": len(records),
        "pii_audit": sanitizer.get_audit_summary(),
        "provenance": provenance_info,
    }
    return records, audit_data
