"""Read a matching message from an InboxIt application inbox."""

import argparse
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

API = "https://api.inboxit.wtf/api/v2"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(NoRedirect())


def request(path):
    headers = {
        "Authorization": "Bearer " + os.environ["INBOXIT_API_KEY"],
        "X-Workspace-Id": str(UUID(os.environ["INBOXIT_WORKSPACE_ID"])),
    }
    with OPENER.open(Request(API + path, headers=headers), timeout=15) as response:
        return json.load(response)


def matching_message(messages, subject, after_id):
    matches = []
    for message in messages:
        uid = str(message.get("id", ""))
        if not re.fullmatch(r"[1-9][0-9]{0,14}", uid) or int(uid) <= after_id:
            continue
        if subject and subject.casefold() not in str(message.get("subject", "")).casefold():
            continue
        matches.append(message)
    # With a checkpoint, handle the oldest eligible item on this page first.
    return min(matches, key=lambda item: int(item["id"])) if after_id and matches else next(iter(matches), None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inbox-id", required=True, help="Application inbox UUID")
    parser.add_argument("--subject", default="", help="Optional case-insensitive subject substring")
    parser.add_argument("--after-id", type=int, default=0, help="Only consider message IDs greater than this value")
    parser.add_argument("--uid-validity", help="Mailbox epoch saved with --after-id")
    parser.add_argument("--wait-seconds", type=int, default=0, help="Poll for up to 300 seconds; default checks once")
    parser.add_argument("--show-text", action="store_true", help="Include the untrusted plain-text body in output")
    args = parser.parse_args(argv)
    if args.after_id < 0 or not 0 <= args.wait_seconds <= 300:
        parser.error("--after-id must be non-negative and --wait-seconds must be 0–300")
    if args.after_id and not args.uid_validity:
        parser.error("--uid-validity is required with --after-id")
    inbox_id = UUID(args.inbox_id)
    deadline = time.monotonic() + args.wait_seconds
    while True:
        page = request(f"/inboxes/{inbox_id}/messages?limit=20")
        uid_validity = str(page.get("uid_validity") or "")
        if args.uid_validity and uid_validity != args.uid_validity:
            raise SystemExit("Mailbox epoch changed or is unavailable; reconcile before using the checkpoint.")
        before = page.get("next_before")
        if args.after_id and before:
            if not re.fullmatch(r"[1-9][0-9]{0,14}", str(before)) or int(before) > args.after_id:
                raise SystemExit("More messages may be newer than the checkpoint; paginate before advancing it.")
        match = matching_message(page["messages"], args.subject, args.after_id)
        if match:
            uid = str(match["id"])
            message = request(f"/inboxes/{inbox_id}/messages/{uid}")
            result = {key: message.get(key, "") for key in ("id", "from", "subject", "date")}
            result["uid_validity"] = uid_validity or None
            if args.show_text:
                result["text"] = message.get("text", "")
            # JSON escapes control characters in untrusted email before terminal output.
            print(json.dumps(result, ensure_ascii=True))
            return 0
        if time.monotonic() >= deadline:
            raise SystemExit("No matching message on the first page before the wait ended.")
        time.sleep(min(2, max(0, deadline - time.monotonic())))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except HTTPError as error:
        raise SystemExit(f"InboxIt returned HTTP {error.code}") from None
    except (URLError, TimeoutError):
        raise SystemExit("Could not reach the InboxIt API.") from None
    except (KeyError, ValueError):
        raise SystemExit("Check INBOXIT_API_KEY and the workspace and inbox UUIDs.") from None
