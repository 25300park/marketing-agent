import json
from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer,
)


LISTINGS = [
    {
        "listing_id": "API-L001",
        "property_name": "API Test Condo A",
        "location": "BGC",
        "bedrooms": "2",
        "rent": "90000",
    },
    {
        "listing_id": "API-L002",
        "property_name": "API Test Condo B",
        "location": "Makati",
        "bedrooms": "1",
        "rent": "70000",
    },
]


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path != "/listings":
            self.send_response(404)
            self.end_headers()
            return

        body = json.dumps(
            {
                "records": LISTINGS
            }
        ).encode("utf-8")

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8",
        )
        self.send_header(
            "Content-Length",
            str(len(body)),
        )
        self.end_headers()

        self.wfile.write(body)

    def log_message(
        self,
        format,
        *args
    ):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(
        (
            "127.0.0.1",
            5051,
        ),
        Handler,
    )

    print(
        "MOCK_REST_API_READY = "
        "http://127.0.0.1:5051/listings"
    )

    server.serve_forever()
