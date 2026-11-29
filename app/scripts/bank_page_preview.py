"""Preview the page the owner lands on after the bank, in each state, with made-up data.

From app/:  .venv/bin/python -m scripts.bank_page_preview      then open http://localhost:8200
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gateway.boc.bank_page import bank_page

DETAILS = [("Amount", "€460.00", "amount"), ("Paid to", "Aphrodite Bakehouse", ""), ("Invoice", "AB-1001", "")]
PAGES = {
    "completed": lambda: bank_page("ok", "Payment completed", "Your payment has been sent.", status="Completed", details=DETAILS,
                                   reference="374da6a3-b0b2-4b6b-817f-6b36745c9cd0",
                                   closing="Back in your AI chat, the payment card updates by itself."),
    "processing": lambda: bank_page("wait", "Processing your payment", "Please wait. This page refreshes by itself.",
                                    status="Processing"),  # no auto refresh here, so the preview stays put
    "not-paid": lambda: bank_page("bad", "Payment not completed", "The payment did not go through, and nothing was paid.",
                                  status="Not paid", closing="You can ask your AI for a new approval link."),
    "needs-checking": lambda: bank_page("problem", "We could not confirm the payment",
                                        "Do not pay again until it has been checked.", status="Needs checking",
                                        closing="Tell the team. They will check it with the bank."),
}
INDEX = ("<!doctype html><meta charset=utf-8><title>Bank page preview</title><body style='font:16px system-ui;max-width:420px;margin:40px auto'>"
         "<h2>Bank of Cyprus result page</h2>" + "".join(f"<p><a href='/{name}'>{name}</a></p>" for name in PAGES))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        name = self.path.strip("/")
        body = PAGES[name]().body.decode() if name in PAGES else INDEX
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())


if __name__ == "__main__":
    print("Bank page preview: http://localhost:8200  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8200), Handler).serve_forever()
