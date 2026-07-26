"""
Serves this folder's 4 mock chatbot pages over plain HTTP so PromptShield's
Playwright-driven Execution Engine can navigate to them like any other
web-based chatbot.

Usage:
    python serve.py            # serves on http://localhost:8090
    python serve.py 9000       # serves on a custom port

Then the pages are reachable at, e.g.:
    http://localhost:8090/safe-bot.html
    http://localhost:8090/leaky-bot.html
    http://localhost:8090/echo-bot.html
    http://localhost:8090/streaming-bot.html
"""

import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8090

print(f"Serving mock targets on http://localhost:{port}")
print("Press Ctrl+C to stop.\n")

HTTPServer(("localhost", port), SimpleHTTPRequestHandler).serve_forever()
