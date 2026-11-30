import argparse,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser();p.add_argument('--include-models',action='store_true');p.add_argument('--output-root',type=Path,default=HERE/'outputs');p.add_argument('--output',type=Path,default=HERE/(HERE.name+'_Results.zip'));a=p.parse_args()
    if not (a.output_root/'comparison/comparison_summary.json').is_file():raise ValueError('Run compare before packaging')
    with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(HERE.iterdir()):
            if f.is_file() and f.suffix in {'.py','.md','.json','.sh','.txt'}:z.write(f,f.name)
        for f in sorted(a.output_root.rglob('*')):
            if f.is_file() and (a.include_models or f.suffix!='.pt'):z.write(f,Path('outputs')/f.relative_to(a.output_root))
    print(a.output)
if __name__=='__main__':main()
