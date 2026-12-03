import contextlib
import io
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from unittest.mock import patch

import quickstart

INBOX = "e68fe7bc-9813-4b54-b018-6e68935b96ca"


class AgentExampleTests(unittest.TestCase):
    def test_reads_a_matching_new_message_without_printing_its_body(self):
        page = {"uid_validity": "1234", "messages": [
            {"id": "12", "subject": "Other"},
            {"id": "11", "subject": "Verify account"},
            {"id": "9", "subject": "Verify account"},
        ]}
        detail = {"id": "11", "from": "test@example.test", "subject": "Verify account", "date": "", "text": "Private message"}
        output = io.StringIO()
        with patch.object(quickstart, "request", side_effect=[page, detail]) as request, contextlib.redirect_stdout(output):
            self.assertEqual(quickstart.main(["--inbox-id", INBOX, "--subject", "verify", "--after-id", "10", "--uid-validity", "1234"]), 0)
        self.assertEqual(request.call_args_list[1].args[0], f"/inboxes/{INBOX}/messages/11")
        self.assertNotIn("Private message", output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["id"], "11")
        self.assertEqual(json.loads(output.getvalue())["uid_validity"], "1234")

    def test_changed_mailbox_epoch_stops_before_processing(self):
        page = {"uid_validity": "5678", "messages": [{"id": "11", "subject": "Verify"}]}
        with patch.object(quickstart, "request", return_value=page) as request:
            with self.assertRaises(SystemExit):
                quickstart.main(["--inbox-id", INBOX, "--after-id", "10", "--uid-validity", "1234"])
        self.assertEqual(request.call_count, 1)

    def test_checkpoint_does_not_skip_an_unread_page(self):
        page = {"uid_validity": "1234", "next_before": "20", "messages": [{"id": "21", "subject": "Verify"}]}
        with patch.object(quickstart, "request", return_value=page) as request:
            with self.assertRaises(SystemExit):
                quickstart.main(["--inbox-id", INBOX, "--after-id", "10", "--uid-validity", "1234"])
        self.assertEqual(request.call_count, 1)

    def test_plain_text_is_only_included_when_requested(self):
        page = {"messages": [{"id": "11", "subject": "Hello"}]}
        detail = {"id": "11", "subject": "Hello", "text": "Example text"}
        output = io.StringIO()
        with patch.object(quickstart, "request", side_effect=[page, detail]), contextlib.redirect_stdout(output):
            quickstart.main(["--inbox-id", INBOX, "--show-text"])
        self.assertEqual(json.loads(output.getvalue())["text"], "Example text")

    def test_no_match_exits_without_fetching_a_message(self):
        with patch.object(quickstart, "request", return_value={"messages": []}) as request:
            with self.assertRaises(SystemExit):
                quickstart.main(["--inbox-id", INBOX])
        self.assertEqual(request.call_count, 1)

    def test_http_requests_use_the_workspace_key_and_do_not_follow_redirects(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_GET(self):
                self.server.requests.append((self.path, self.headers.get("Authorization"), self.headers.get("X-Workspace-Id")))
                if self.path == "/api/v2/redirect":
                    self.send_response(302)
                    self.send_header("Location", "/stolen")
                    self.end_headers()
                    return
                data = json.dumps({"uid_validity": "1234", "messages": []}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.requests = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f"http://127.0.0.1:{server.server_port}/api/v2"
        try:
            with patch.object(quickstart, "API", origin), patch.dict(os.environ, {"INBOXIT_API_KEY": "test-key", "INBOXIT_WORKSPACE_ID": INBOX}):
                self.assertEqual(quickstart.request("/inboxes/test/messages?limit=20")["messages"], [])
                with self.assertRaises(HTTPError):
                    quickstart.request("/redirect")
            self.assertEqual(server.requests[0], ("/api/v2/inboxes/test/messages?limit=20", "Bearer test-key", INBOX))
            self.assertEqual([request[0] for request in server.requests], ["/api/v2/inboxes/test/messages?limit=20", "/api/v2/redirect"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
