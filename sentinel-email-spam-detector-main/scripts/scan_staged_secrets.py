"""Staged file security and hygiene scanner for SENTINEL."""

import re
import subprocess
import sys

def main():
    res = subprocess.run(["git", "diff", "--name-only", "--cached"], capture_output=True, text=True)
    staged_files = [f.strip() for f in res.stdout.splitlines() if f.strip()]
    print(f"Total staged files to scan: {len(staged_files)}")

    forbidden_path_patterns = [
        re.compile(r"\.env($|\.(?!example|production\.example))", re.I),
        re.compile(r"scratch/", re.I),
        re.compile(r"backups/", re.I),
        re.compile(r"data/(raw|staging)/", re.I),
        re.compile(r"quarantined", re.I),
        re.compile(r"logs/", re.I),
        re.compile(r"\.log$", re.I),
        re.compile(r"__pycache__", re.I),
        re.compile(r"\.venv", re.I),
        re.compile(r"models/candidates/.*\.joblib$", re.I),
    ]

    path_violations = []
    for f in staged_files:
        for pat in forbidden_path_patterns:
            if pat.search(f):
                path_violations.append((f, pat.pattern))

    if path_violations:
        print(f"[FAIL] Found {len(path_violations)} forbidden file path violations:")
        for pv in path_violations:
            print(f"  - File: {pv[0]} (matched: {pv[1]})")
        sys.exit(1)
    else:
        print("[PASS] Zero forbidden file paths found among staged files.")

    secret_content_patterns = [
        re.compile(r"gh[opsu]_[0-9a-zA-Z]{36}"),
        re.compile(r"-----BEGIN (?:RSA )?PRIVATE KEY-----"),
        re.compile(r"SENTINEL_ADMIN_KEY=(?!(\${|REPLACE_WITH|\"\"|\'\'|$))[^\s]+"),
        re.compile(r"xox[baprs]-[0-9a-zA-Z]{10,48}"),
        re.compile(r"AKIA[0-9A-Z]{16}"),
    ]

    placeholder_indicators = [
        "REPLACE_WITH",
        "generateValue",
        "CHANGE_THIS",
        "CHANGE_ME",
        "PASTE_",
        "<gener",
        "<your",
        "YOUR_",
        "EXAMPLE",
        "mock",
        "placeholder",
    ]

    content_violations = []
    for f in staged_files:
        if f.endswith((".joblib", ".png", ".svg", ".ico", ".jpg", ".jpeg")):
            continue
        try:
            content = subprocess.run(
                ["git", "show", f":{f}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
            ).stdout
            for pat in secret_content_patterns:
                match = pat.search(content)
                if match:
                    matched_str = match.group(0)
                    if not any(ph in matched_str for ph in placeholder_indicators):
                        content_violations.append((f, pat.pattern, matched_str[:25]))
        except Exception as ex:
            print(f"Warning: could not inspect {f}: {ex}")

    if content_violations:
        print(f"[FAIL] Found {len(content_violations)} secret content violations:")
        for cv in content_violations:
            print(f"  - File: {cv[0]} (pattern: {cv[1]}, sample: {cv[2]})")
        sys.exit(1)
    else:
        print("[PASS] Zero secret tokens, private keys, or admin passwords found in staged content.")

    print("\nALL PRE-PUSH STAGED FILE CHECKS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    main()
