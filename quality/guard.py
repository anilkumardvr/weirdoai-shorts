"""After a writing step of Claude: only the story file may have changed. Everything else is put back, because the writer reads pages of the
open web and must not be able to change the code, the workflows or the lists of what is published."""

import subprocess as sp

from . import config


def git(*a):
    return sp.run(['git', '-C', str(config.ROOT), *a], capture_output=True, text=True, check=True).stdout


def clean(sid, ignore=('out/',), tracked=False):
    """tracked: files that are new are left alone (the render job makes many)"""
    mine = f'{config.settings()["stories"]}/{sid}.yaml'
    rows = [x for x in git('status', '--porcelain', '-z', '--untracked-files=all', '--no-renames').split('\0') if x]
    wrong = [x for x in rows if (tracked or x[3:] != mine) and not x[3:].startswith(tuple(ignore))]
    if tracked:
        wrong = [x for x in wrong if not x.startswith('??')]
    for x in wrong:
        if x.startswith('??'):
            (config.ROOT / x[3:]).unlink(missing_ok=True)
        else:
            git('checkout', 'HEAD', '--', x[3:])
    return [x[3:] for x in wrong]
