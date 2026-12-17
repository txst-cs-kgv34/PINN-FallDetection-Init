import argparse
import zipfile
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--include-checkpoints',action='store_true');a=p.parse_args()
    root=Path(__file__).resolve().parent;target=root/(root.name+'_Results.zip')
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if not f.is_file() or 'data' in f.relative_to(root).parts or '__pycache__' in f.parts or f.suffix in ('.zip','.tmp','.pyc'):continue
            if f.suffix=='.pt' and not a.include_checkpoints:continue
            z.write(f,f.relative_to(root.parent))
    print(target)
if __name__=='__main__':main()
