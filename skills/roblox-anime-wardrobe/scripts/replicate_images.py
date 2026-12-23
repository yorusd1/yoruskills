"""Generate one 2D image pass on a user-selected Replicate model. Python 3.10+."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4


API = "https://api.replicate.com/v1"
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*(?::[a-fA-F0-9]{64})?")
JOB = re.compile(r"[a-zA-Z0-9_-]+")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api(path, token, body=None, content_type="application/json"):
    # Only internal, validated API paths reach this function. Do not forward
    # bearer headers across redirects or echo provider errors that may contain inputs.
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    req = Request(API + path, data=data, headers={"Authorization": "Bearer " + token,
                                                "Content-Type": content_type})
    with build_opener(NoRedirect()).open(req, timeout=60) as response:
        return json.load(response)


def raster_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp", ".webp"
    raise ValueError("Expected PNG, JPEG or WebP image bytes.")


def local_files(value, folder, replace):
    if isinstance(value, dict):
        if "$file" in value:
            if set(value) != {"$file"} or not isinstance(value["$file"], str):
                raise ValueError("A local image input must be an object with a single $file path.")
            path = (folder / value["$file"]).resolve(strict=True)
            if not path.is_file() or path.stat().st_size > 100_000_000:
                raise ValueError(f"Reference must be an image file within the provider's 100 MB upload limit: {path.name}")
            with path.open("rb") as f:
                mime, extension = raster_type(f.read(16))
            return replace(path, mime, extension)
        return {k: local_files(v, folder, replace) for k, v in value.items()}
    if isinstance(value, list):
        return [local_files(v, folder, replace) for v in value]
    return value


def upload(path, mime, extension, token):
    boundary = uuid4().hex
    # Fixed safe multipart name. Replicate's Files API expects the field "content".
    prefix = (f'--{boundary}\r\nContent-Disposition: form-data; name="content"; '
              f'filename="reference{extension}"\r\nContent-Type: {mime}\r\n\r\n').encode()
    payload = prefix + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return api("/files", token, payload, f"multipart/form-data; boundary={boundary}")["urls"]["get"]


def write_atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def remember(out, receipt):
    write_atomic(out / "prediction.json", json.dumps(receipt, indent=2).encode())


def choose_route(model, fields, token):
    name, _, version = model.partition(":")
    path = "/models/" + name
    if version:
        record = api(path + "/versions/" + version, token)
        endpoint, spec = "/predictions", {"version": version}
    else:
        record = api(path, token).get("latest_version") or {}
        endpoint, spec = path + "/predictions", {}
    schema = (record.get("openapi_schema") or {}).get("components", {}).get("schemas", {}).get("Input", {})
    if schema:
        missing = set(schema.get("required", [])) - set(fields)
        unknown = set(fields) - set(schema.get("properties", {}))
        if missing or (unknown and schema.get("properties") and not schema.get("additionalProperties")):
            raise ValueError(f"Check the selected model's input schema. Missing {sorted(missing)}, unknown {sorted(unknown)}.")
    return endpoint, spec


def download(url):
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme != "https" or parts.username or parts.password or parts.port not in (None, 443):
        raise ValueError("Expected a secure Replicate delivery URL.")
    if host != "replicate.delivery" and not host.endswith(".replicate.delivery"):
        raise ValueError("This output uses a different storage host. Inspect its URL in the Replicate prediction.")
    # Delivery is separate from the authenticated API. Fail closed on redirects.
    with build_opener(NoRedirect()).open(Request(url), timeout=90) as response:
        return response.read()


def save_outputs(job, args, receipt):
    output = job["output"]
    if args.output_key:
        output = output[args.output_key]
    urls = [output] if isinstance(output, str) else output
    if not isinstance(urls, list) or not urls or not all(isinstance(url, str) for url in urls):
        raise ValueError("Expected an image URL or list of URLs. For an object output supply --output-key.")
    images = []
    for i, url in enumerate(urls, 1):
        data = download(url)
        _, extension = raster_type(data)
        path = args.out / ("image-" + str(i).zfill(2) + extension)
        write_atomic(path, data)
        images.append({"path": path.name, "sha256": hashlib.sha256(data).hexdigest()})
        print(path)
    receipt.update(status="succeeded", images=images)
    remember(args.out, receipt)


def run(args):
    if args.timeout < 0:
        raise ValueError("--timeout must be at least zero.")
    receipt_file = args.out / "prediction.json"
    if args.resume:
        if not JOB.fullmatch(args.resume) or args.model or args.input or args.dry_run:
            raise ValueError("--resume takes a prediction ID and --out, independently of create options.")
    else:
        if not args.model or not MODEL.fullmatch(args.model) or not args.input:
            raise ValueError("Specify --model owner/name or owner/name:version and --input JSON.")
        fields = json.loads(args.input.read_text(encoding="utf-8-sig"))
        if not isinstance(fields, dict):
            raise ValueError("The input JSON must be an object containing model input fields.")
        refs = []
        def inspect(path, mime, extension):
            refs.append({"file": path.name, "mime": mime})
            return str(path)
        local_files(fields, args.input.parent, inspect)
        if args.dry_run:
            print(json.dumps({"model": args.model, "fields": sorted(fields), "references": refs,
                              "out": str(args.out), "network": False}, indent=2))
            return
    token = os.environ.get("REPLICATE_API_TOKEN")
    if not token:
        raise ValueError("Set REPLICATE_API_TOKEN in the local environment.")
    args.out.mkdir(parents=True, exist_ok=True)
    existing = json.loads(receipt_file.read_text()) if receipt_file.exists() else {}
    if not existing and any(args.out.iterdir()):
        raise ValueError("Use an empty pass directory to avoid overwriting existing artwork.")

    if args.resume:
        if existing.get("id") not in (None, args.resume):
            raise ValueError("This pass directory belongs to a different prediction.")
        receipt = {**existing, "id": args.resume}
        job = api("/predictions/" + args.resume, token)
    else:
        if existing:
            raise ValueError("This pass already has a receipt. Resume its prediction by ID instead of submitting again.")
        endpoint, body = choose_route(args.model, fields, token)
        body["input"] = local_files(fields, args.input.parent, lambda p, m, e: upload(p, m, e, token))
        receipt = {"model": args.model, "status": "submitting"}
        # Exclusive reservation prevents two callers paying for the same pass.
        with receipt_file.open("x", encoding="utf8") as f:
            json.dump(receipt, f)
        try:
            job = api(endpoint, token, body)
        except (OSError, ValueError) as exc:
            raise ValueError("Create did not return a usable prediction. Check the Replicate dashboard before submitting again.") from exc
    job_id = job.get("id", "")
    if not JOB.fullmatch(job_id):
        raise ValueError("Missing prediction ID. Check the Replicate dashboard before retrying.")
    receipt.update(id=job_id, model=job.get("model") or receipt.get("model"), version=job.get("version"))
    print("Prediction ID:", job_id, flush=True)
    deadline = time.monotonic() + args.timeout
    while True:
        receipt["status"] = job["status"]
        remember(args.out, receipt)
        if job["status"] == "succeeded":
            save_outputs(job, args, receipt)
            return
        if job["status"] not in ("starting", "processing"):
            raise ValueError(f"Prediction {job_id} ended with status {job['status']}. Review its dashboard entry.")
        if time.monotonic() >= deadline:
            raise ValueError(f"Still running. Resume with --resume {job_id} --out \"{args.out}\".")
        time.sleep(min(2, max(0, deadline - time.monotonic())))
        job = api("/predictions/" + job_id, token)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model")
    parser.add_argument("--input", type=Path, help="JSON with the selected model's own input fields")
    parser.add_argument("--out", type=Path, required=True, help="dedicated directory for this prediction")
    parser.add_argument("--resume", help="existing prediction ID, skips creation")
    parser.add_argument("--dry-run", action="store_true", help="validate local inputs offline")
    parser.add_argument("--output-key", help="field containing image URL(s) in an object output")
    parser.add_argument("--timeout", type=int, default=300, help="seconds to poll before returning the job ID")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        run(cli())
    except HTTPError as exc:
        sys.exit(f"Replicate request failed with HTTP {exc.code}. Inspect the saved receipt before retrying.")
    except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc))
