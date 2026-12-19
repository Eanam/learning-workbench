#!/usr/bin/env python3
"""Create a portable plugin ZIP with plugin.json at the archive root."""
import argparse,hashlib,json,zipfile
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();out=a.output.resolve()
 if out.is_relative_to(P):ap.error('Write release archives outside the plugin source')
 out.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for path in sorted(P.rglob('*')):
   if not path.is_file() or path.is_symlink() or any(s in {'.git','__pycache__','.venv','dist','.learning'} for s in path.relative_to(P).parts) or path.suffix=='.pyc':continue
   z.write(path,path.relative_to(P).as_posix())
 with zipfile.ZipFile(out) as z:
  assert 'plugin.json' in z.namelist();assert len([n for n in z.namelist() if n.endswith('/SKILL.md')])==len(list((P/'skills').glob('*/SKILL.md')))
  assert json.loads(z.read('plugin.json'))['name']=='learning-workbench'
 checksum=hashlib.sha256(out.read_bytes()).hexdigest();out.with_suffix(out.suffix+'.sha256').write_text(checksum+'  '+out.name+'\n')
 print(out);print('SHA-256:',checksum)
if __name__=='__main__':main()
