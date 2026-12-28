"""Looks for keys and tokens in the files and in the whole Git history. Shows where, never what.

python -m quality secrets            the files
python -m quality secrets history    every version of every file, on every branch that is here"""

import re
import subprocess as sp

from . import config

KINDS = {
    'ElevenLabs key': r'\bsk_[a-f0-9]{40,}\b',
    'OpenAI key': r'\bsk-(?!ant-)(?:proj-)?[A-Za-z0-9_\-]{32,}',
    'Anthropic key': r'\bsk-ant-[A-Za-z0-9_\-]{20,}',
    'GitHub token': r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})',
    'Google key': r'\bAIza[0-9A-Za-z_\-]{35}\b',
    'Google client secret': r'\bGOCSPX-[A-Za-z0-9_\-]{20,}',
    'Google refresh token': r'\b1//0[A-Za-z0-9_\-]{30,}',
    'Meta token': r'\bEAA[A-Za-z0-9]{60,}',
    'Instagram token': r'\bIGAA[A-Za-z0-9_\-]{60,}',
    'AWS key': r'\bAKIA[0-9A-Z]{16}\b',
    'private key': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'login token': r'\beyJ[A-Za-z0-9_\-]{20,}\.eyJ[A-Za-z0-9_\-]{20,}\.',
}
FIND = {k: re.compile(v) for k, v in KINDS.items()}


def look(text):
    return [k for k, r in FIND.items() if r.search(text)]


def files():
    names = sp.run(
        ['git', '-C', str(config.ROOT), 'ls-files', '-z'], capture_output=True, text=True, check=True
    ).stdout.split('\0')
    out = []
    for n in filter(None, names):
        f = config.ROOT / n
        if f.is_file() and f.stat().st_size < 3_000_000:
            out += [(k, n) for k in look(f.read_text(encoding='utf-8', errors='replace'))]
    return out


def history():
    out, commit, name = {}, '', ''
    cmd = ['git', '-C', str(config.ROOT), 'log', '--all', '-p', '--no-color', '--format=COMMIT %h']
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        for raw in p.stdout:
            x = raw.decode('utf-8', 'replace')
            if x.startswith('COMMIT '):
                commit = x[7:].strip()
            elif x.startswith('+++ '):
                name = x[6:].strip()
            elif x.startswith('+'):
                for k in look(x):
                    out.setdefault((k, name), commit)
    return [(k, f'{n} (since {c})') for (k, n), c in out.items()]
