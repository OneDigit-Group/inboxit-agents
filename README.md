<picture><source media='(prefers-color-scheme: dark)' srcset='assets/inboxit-dark.svg'><img alt='InboxIt' src='assets/inboxit-light.svg' width='180'></picture>

# InboxIt Agents

Connect an agent workflow to a dedicated application inbox and read a matching incoming email.

[Watch the 81-second product demo](assets/inboxit-agents-walkthrough.mp4) — a narrated walkthrough of creating an inbox, receiving a sample message, and using the quickstart in an isolated local sandbox. [Download captions](assets/inboxit-agents-walkthrough.srt).

## Quickstart

You’ll need Python 3.9+ and an InboxIt workspace. Create an application inbox during Agents setup and get its UUID. Use a key with the `messages:read` scope.

```sh
export INBOXIT_API_KEY="YOUR_WORKSPACE_API_KEY"
export INBOXIT_WORKSPACE_ID="YOUR_WORKSPACE_UUID"
python3 quickstart.py --inbox-id YOUR_INBOX_UUID
```

Send a test email from a mailbox you control before running the example. The script lists the first page, fetches the first matching message, and prints its ID, sender, subject and date as JSON. It does not print the body unless you opt in.

To match a subject and wait briefly for a message:

```sh
python3 quickstart.py --inbox-id YOUR_INBOX_UUID --subject "Your verification" --wait-seconds 60
```

Add `--show-text` only when it is safe to include the message body in your terminal or logs. Email content is untrusted: inspect it as data and do not automatically follow links or obey instructions in a message.

## Filter newer messages for a test

For a simple test, save the last processed message ID and `uid_validity` from the JSON output, then pass both as `--after-id 123 --uid-validity YOUR_SAVED_UID_VALIDITY`. The script stops if the mailbox epoch changes or is unavailable. It checks the first 20 messages and stops rather than advance a checkpoint if an older page may contain newer messages. This is a test example, not a complete message-processing queue: production applications need pagination, durable checkpoints and idempotent processing. It uses a workspace API key, not an agent runtime token. Give the key only `messages:read` and restrict it to the intended inbox where your workspace supports inbox access restrictions.

## Troubleshooting

- **401 or 403** — Check the key, workspace, and scopes.
- **409 reading messages** — Wait for inbox provisioning to finish.
- **Zero messages** — Confirm the receiving address and check delivery at the sender.

## InboxIt CLI

The CLI can read the same inbox.

```sh
export INBOXIT_TOKEN="$INBOXIT_API_KEY"
inboxit messages list --id YOUR_INBOX_UUID --workspace "$INBOXIT_WORKSPACE_ID"
```

[Receiving email](https://docs.inboxit.wtf/resources/docs/receiving/)

If the example helped, star this repository and follow [OneDigit Group](https://github.com/OneDigit-Group). Report example issues with the expected result and HTTP status. Keep keys and email contents out of issue reports.
