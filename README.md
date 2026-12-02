<picture><source media='(prefers-color-scheme: dark)' srcset='assets/inboxit-dark.svg'><img alt='InboxIt' src='assets/inboxit-light.svg' width='180'></picture>

# InboxIt Agents

Connect an agent to a dedicated application inbox and read its first incoming email.

## Quickstart

You’ll need Python 3.9+ and an InboxIt workspace. Create an application inbox during Agents setup and get its UUID. Use a key with the `messages:read` scope.

```sh
export INBOXIT_API_KEY="YOUR_WORKSPACE_API_KEY"
export INBOXIT_WORKSPACE_ID="YOUR_WORKSPACE_UUID"
python3 quickstart.py --inbox-id YOUR_INBOX_UUID
```

Send a test email from a mailbox you control before running the example. A successful test reports at least one message on the first page.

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

[Receiving email](https://inboxit.wtf/resources/docs/receiving/)

If the example helped, star this repository and follow [OneDigit Group](https://github.com/OneDigit-Group). Report example issues with the expected result and HTTP status. Keep keys and email contents out of issue reports.
