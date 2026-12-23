"""Archive a built pack as a GitHub Release on this repo.

    python scripts/release_pack.py --tag C22 --pack out/C22.apk [--notes notes.md]

A release is how a finished build is kept: the tag is the build's name, the asset is the signed
APK that shipped, and the notes say what went into it. The repo stays light because the pack never
enters git, and the build is never lost because the release is permanent.

The token comes from GITHUB_TOKEN, or from a file given with --token-file (one line, no newline
needed). A fine-grained token scoped to this repo with "Contents: read and write" is enough.

Re-running with a tag that already exists adds the asset to that release instead of failing, so a
half-finished upload can be retried safely.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = 'https://api.github.com'
UPLOADS = 'https://uploads.github.com'
OWNER = 'MenuM7D'
REPO = 'icons-gen'


def request(url, token, data=None, method='GET', content_type='application/json'):
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Authorization', 'Bearer ' + token)
    req.add_header('Accept', 'application/vnd.github+json')
    req.add_header('X-GitHub-Api-Version', '2022-11-28')
    req.add_header('User-Agent', 'icons-gen-release')
    if data is not None:
        req.add_header('Content-Type', content_type)
    try:
        with urllib.request.urlopen(req) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        return e.code, {'error': body}


def find_release(tag, token):
    status, out = request('%s/repos/%s/%s/releases/tags/%s' % (API, OWNER, REPO, tag), token)
    return out if status == 200 else None


def create_release(tag, name, notes, token):
    payload = json.dumps({
        'tag_name': tag,
        'name': name,
        'body': notes,
        'draft': False,
        'prerelease': False,
    }).encode()
    status, out = request('%s/repos/%s/%s/releases' % (API, OWNER, REPO), token,
                          data=payload, method='POST')
    if status not in (200, 201):
        raise SystemExit('could not create release %s: %s %s' % (tag, status, out.get('error')))
    return out


def upload_asset(release, path, token):
    name = os.path.basename(path)
    existing = {a['name']: a for a in release.get('assets', [])}
    if name in existing:
        return existing[name]
    size = os.path.getsize(path)
    with open(path, 'rb') as f:
        data = f.read()
    url = '%s/repos/%s/%s/releases/%d/assets?name=%s' % (
        UPLOADS, OWNER, REPO, release['id'], urllib.parse.quote(name))
    status, out = request(url, token, data=data, method='POST',
                          content_type='application/vnd.android.package-archive')
    if status not in (200, 201):
        raise SystemExit('could not upload %s (%d bytes): %s %s' % (name, size, status,
                                                                   out.get('error')))
    return out


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', required=True, help='build name, e.g. C22')
    ap.add_argument('--pack', required=True, help='path to the signed APK')
    ap.add_argument('--name', default=None, help='release title (defaults to the tag)')
    ap.add_argument('--notes', default=None, help='file with the release notes')
    ap.add_argument('--token-file', default=None, help='file holding the token')
    args = ap.parse_args(argv)

    token = os.environ.get('GITHUB_TOKEN')
    if not token and args.token_file:
        token = open(args.token_file).read().strip()
    if not token:
        raise SystemExit('no token: set GITHUB_TOKEN or pass --token-file')

    path = args.pack
    if not os.path.exists(path):
        raise SystemExit('no such pack: %s' % path)
    notes = open(args.notes).read() if args.notes else ''
    size, digest = os.path.getsize(path), md5(path)
    if 'md5' not in notes.lower():
        notes = (notes + '\n\n' if notes else '') + '- `%s`\n- %s bytes\n- md5 `%s`\n' % (
            os.path.basename(path), format(size, ','), digest)

    release = find_release(args.tag, token) or create_release(
        args.tag, args.name or args.tag, notes, token)
    asset = upload_asset(release, path, token)
    print('%s: %s' % (args.tag, release['html_url']))
    print('asset %s, %s bytes, state %s' % (asset.get('name'), format(asset.get('size', size), ','),
                                            asset.get('state')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
