"""Call the deployed API with a SigV4-signed request (the API uses IAM auth).

    python scripts/call_api.py https://abc123.execute-api.us-west-2.amazonaws.com/dev/generate \
        "implement binary search returning the first index" --language python
"""

import argparse
import json
import sys
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("task")
    p.add_argument("--language", default="python")
    p.add_argument("--region", default="us-west-2")
    args = p.parse_args()

    body = json.dumps({"task": args.task, "language": args.language})
    req = AWSRequest(method="POST", url=args.url, data=body, headers={"Content-Type": "application/json"})
    SigV4Auth(boto3.Session().get_credentials(), "execute-api", args.region).add_auth(req)
    http = urllib.request.Request(args.url, data=body.encode(), headers=dict(req.headers), method="POST")
    try:
        with urllib.request.urlopen(http, timeout=35) as resp:
            print(json.dumps(json.loads(resp.read()), indent=2))
    except urllib.error.HTTPError as err:
        print(err.code, err.read().decode(), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
