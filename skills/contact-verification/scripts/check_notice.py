"""Compare a private delivery-status report to a sent message, offline."""
import argparse
from email import policy
from email.errors import MessageError
from email.message import EmailMessage
from email.parser import BytesParser, BytesHeaderParser
import json
from pathlib import Path
import re
import sys

from check_routes import mailbox


class ReportPart(EmailMessage):
    def get_content_maintype(self):
        # Keep encoded header-only MIME parts intact until transfer decoding.
        # Python otherwise parses quoted-printable lines as nested headers.
        if self.get_content_type() == "message/global-headers":
            return "text"
        return super().get_content_maintype()


def require(condition):
    if not condition:
        raise ValueError("ambiguous report")


def field(part, name):
    values = part.get_all(name, [])
    require(len(values) == 1 and not getattr(values[0], "defects", ()))
    return str(values[0]).strip()


def identity(headers):
    mid = field(headers, "Message-ID")
    require(re.fullmatch(r"<[^<>\s@]+@[^<>\s@]+>", mid))
    return mid


def recipient(headers):
    field(headers, "To")
    require(len(headers["To"].addresses) == 1)
    return mailbox(headers["To"].addresses[0].addr_spec)


def compare(original, notice):
    """Match only a single-recipient DSN with the returned original headers."""
    sent = BytesHeaderParser(policy=policy.default).parsebytes(original)
    report = BytesParser(ReportPart, policy=policy.default).parsebytes(notice)
    require(not sent.defects and "Cc" not in sent and "Bcc" not in sent)
    target = recipient(sent)
    require(target and report.get_content_type() == "multipart/report"
            and report.get_param("report-type") == "delivery-status")
    parts = list(report.iter_parts())
    require(len(parts) == 3 and parts[1].get_content_type() == "message/delivery-status")
    blocks = parts[1].get_payload()
    require(isinstance(blocks, list) and len(blocks) == 2)
    headers = parts[2]
    if headers.get_content_type() in {"text/rfc822-headers", "message/global-headers"}:
        returned = BytesHeaderParser(policy=policy.default).parsebytes(headers.get_payload(decode=True))
    else:
        require(headers.get_content_type() == "message/rfc822" and len(headers.get_payload()) == 1)
        returned = headers.get_payload(0)
    require(not any(p.defects for p in report.walk()) and not returned.defects)
    require(identity(sent) == identity(returned))
    require("Cc" not in returned and "Bcc" not in returned)
    if "To" in returned:
        require(recipient(returned) == target)
    delivery = blocks[1]
    for name in ("Final-Recipient", "Original-Recipient"):
        if name == "Original-Recipient" and name not in delivery:
            continue
        kind, _, address = field(delivery, name).partition(";")
        require(kind.strip().lower() == "rfc822" and mailbox(address.strip()) == target)
    action = field(delivery, "Action").lower()
    status = field(delivery, "Status")
    require(re.fullmatch(r"[45]\.\d{1,3}\.\d{1,3}", status))
    require(action == "failed" or (action == "delayed" and status.startswith("4.")))
    category = {"1": "address", "4": "routing", "7": "policy"}.get(status.split(".")[1], "other")
    return dict(action=action, status=status, category=category, decision="block" if action == "failed" else "hold",
                mailbox="unknown")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sent", type=Path)
    parser.add_argument("notice", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.sent.read_bytes(), args.notice.read_bytes())
    except (ValueError, TypeError, LookupError, AttributeError, IndexError, OSError, MessageError):
        parser.error("Unmatched or unsupported evidence. Hold for manual reconciliation.")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
