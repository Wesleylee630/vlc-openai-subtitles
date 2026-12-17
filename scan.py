"""Offline checks for tracked content. No credentials, network or third party modules."""
import re
import subprocess
import sys
from pathlib import PurePosixPath

RULES = {
    'provider key': rb'(?i)\b(?:sk-|gh[pousr]_|github_pat_|xox[bapsr]-|AKIA|ASIA|hf_(?!hub_))[a-z0-9_\-]{15,}',
    'authorization': rb'(?i)\bbearer\s+[a-z0-9_.+/=-]{12,}',
    'private key': rb'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'credential': rb"""(?i)\b(?:api[_-]?key|access[_-]?token|password|secret|token)\b["']?\s*[:=]\s*["'][^\s"']{12,}""",
    'local path': rb'(?i)(?:/(?:Users|home|Volumes)/[^/\s]+/|/var[/]folders/|[a-z]:\\Users\\)',
    'email': rb'(?i)[a-z0-9._+%-]+@[a-z0-9.-]+\.[a-z]{2,}',
    'URL credential': rb'https?://[^/\s]+@',
}
def inspect_blob(path, raw):
    leaf=PurePosixPath(path)
    if not (path in ('LICENSE','.gitignore','requirements.txt','.github/workflows/privacy.yml')
            or leaf.suffix in {'.swift','.py','.sh','.md','.lua','.plist'}):
        raise ValueError('Unexpected file type')
    if len(raw)>1_000_000 or b'\0' in raw:
        raise ValueError('Binary or oversized file')
    raw.decode('utf-8')
    for kind,rule in RULES.items():
        if re.search(rule,raw):
            raise ValueError(kind)

def git(*args):
    return subprocess.check_output(['git',*args])

def scan(history):
    refs=git('rev-list','--all').decode().split() if history else [git('write-tree').decode().strip()]
    done=set()
    for ref in refs:
        if history:
            message=git('log','-1','--format=%B',ref)
            inspect_blob('message.md',message)
        for record in git('ls-tree','-rz',ref).split(b'\0'):
            if not record:continue
            header, name=record.split(b'\t',1)
            mode,kind,oid=header.split()
            if kind!=b'blob' or mode not in (b'100644',b'100755'):
                raise ValueError('Linked or unexpected file')
            if (name,oid) in done:continue
            if int(git('cat-file','-s',oid))>1_000_000:
                raise ValueError('Oversized file')
            inspect_blob(name.decode(),git('cat-file','blob',oid))
            done.add((name,oid))
    print('Checked',len(done),'file versions in',len(refs),'trees')

if __name__=='__main__':
    try:scan('--history' in sys.argv)
    except ValueError as exc:
        print('Review required:',type(exc).__name__ if isinstance(exc,UnicodeError) else str(exc))
        sys.exit(1)
