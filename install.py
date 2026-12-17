"""Build and deploy only the reviewed extension files. Run with Python 3.12 -I."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

SRC = Path(__file__).resolve().parent
DEFAULT = Path.home()/'Library/Application Support/org.videolan.vlc/lua/extensions'
MODEL = {
    "config.json": "b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e",
    "model.bin": "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da",
    "preprocessor_config.json": "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711",
    "tokenizer.json": "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd",
    "vocabulary.json": "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1"
}
def safe_dir(path):
    if path.is_symlink():
        raise RuntimeError('Refusing linked installation directory')
    path.mkdir(exist_ok=True, parents=True, mode=0o700)
    if path.stat().st_uid != os.getuid():
        raise RuntimeError('Installation directory belongs to another user')


def verify_model(path):
    for name, expected in MODEL.items():
        file = path/name
        if file.is_symlink() or not file.is_file():
            raise RuntimeError('Missing or linked model file '+name)
        with file.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
                raise RuntimeError('Unexpected model hash for '+name)
    print('Turbo files verified')


def deploy(ext, upgrade):
    if sys.version_info[:2] != (3,12) or platform.system() != 'Darwin' or platform.machine() != 'arm64':
        raise SystemExit('Apple Silicon with native Python 3.12 is required.')
    if int(platform.mac_ver()[0].split('.')[0]) < 14 or os.getuid()==0:
        raise SystemExit('Use a regular account on macOS 14 or later.')
    os.umask(0o077)
    root = ext/'OpenAISubs'
    for p in (ext, root):
        safe_dir(p)
    targets = [root/'Studio6', ext/'OpenAI_Subtitles.lua']
    if any(p.is_symlink() for p in targets):
        raise SystemExit('Refusing to replace a symlink.')
    if not upgrade and any(p.exists() for p in targets):
        raise SystemExit('An installation exists. Quit VLC and use --upgrade to back it up first.')
    subprocess.run(['/bin/bash',str(SRC/'build.sh')], check=True)
    # A separate, final location is needed because venv launchers use absolute paths.
    runtime=Path(tempfile.mkdtemp(prefix='runtime060-',dir=root))
    changes=[]
    try:
        subprocess.run([sys.executable,'-I','-m','venv',str(runtime)],check=True)
        python=runtime/'bin/python3'
        pip=[str(python),'-I','-m','pip','--isolated','--disable-pip-version-check','--no-cache-dir']
        subprocess.run(pip+['install','--index-url','https://pypi.org/simple','--only-binary=:all:',
                            '--require-hashes','-r',str(SRC/'requirements.txt')],check=True)
        subprocess.run(pip+['check'],check=True)
        subprocess.run([str(python),'-IB','-c','import av,certifi,keyring,numpy,ctranslate2,faster_whisper'],check=True)
        (runtime/'complete').touch()
        with tempfile.TemporaryDirectory(prefix='.setup-',dir=root) as d:
            stage=Path(d)
            helper=stage/'Studio6'
            helper.mkdir()
            for name in ('engine.py','clock.py','ledger.py'):
                shutil.copyfile(SRC/'Install/Studio5'/name,helper/name)
            shutil.copytree(SRC/'Install/Studio5/Subtitles.app',helper/'Subtitles.app')
            subprocess.run(['/usr/bin/codesign','--verify','--strict',str(helper/'Subtitles.app')],check=True)
            entry=(SRC/'Install/OpenAI_Subtitles.lua').read_text()
            if entry.count('/venv/')!=2:
                raise RuntimeError('Unexpected Lua entry')
            (stage/targets[1].name).write_text(entry.replace('/venv/','/'+runtime.name+'/'))
            backup=Path(tempfile.mkdtemp(prefix='backup-',dir=root)) if any(t.exists() for t in targets) else None
            try:
                for target in targets:
                    prior=None
                    if target.exists():
                        prior=backup/target.name
                        target.rename(prior)
                    changes.append((target,prior))
                    (stage/target.name).rename(target)
            except BaseException:
                for target,prior in reversed(changes):
                    if target.exists():target.rename(stage/target.name)
                    if prior:prior.rename(target)
                raise
    except BaseException:
        shutil.rmtree(runtime,ignore_errors=True)
        raise
    if backup:print('Previous extension kept in',backup)
    print('Installed v0.6.0. Runtime:',runtime)
    print('Reopen VLC and choose OpenAI Subtitles.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upgrade',action='store_true')
    parser.add_argument('--verify-model',action='store_true')
    parser.add_argument('--extensions',type=Path,default=DEFAULT,help='Override the VLC extensions directory for testing')
    args=parser.parse_args()
    if args.verify_model:
        verify_model(args.extensions/'OpenAISubs/TurboV4')
    else:
        deploy(args.extensions.absolute(),args.upgrade)
