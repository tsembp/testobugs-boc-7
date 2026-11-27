import os
import sys

from .server import create_server


def main() -> None:
    token = os.getenv("ENTOLI_AGENT_TOKEN")
    if not token:
        sys.exit("ENTOLI_AGENT_TOKEN is not set. Use the scoped agent credential, not the owner credential.")
    gateway_url = os.getenv("ENTOLI_GATEWAY_URL", "http://localhost:8000")
    # stdio carries the protocol on stdout; nothing else may print there.
    create_server(gateway_url=gateway_url, agent_token=token).run(transport="stdio")


if __name__ == "__main__":
    main()
