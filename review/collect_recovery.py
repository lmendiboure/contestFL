"""Bundle only measurement files from one campaign, including partial runs."""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

def collect(root, name):
    if not re.fullmatch(r'recovery_(run|smoke)_\d{8}T\d{6}Z_\d+',name):
        raise ValueError('Pass an exact campaign ID from review_outputs')
    out = root/'review_outputs'
    main = out/name
    if not (main/'status.txt').is_file():
        raise FileNotFoundError(main/'status.txt')
    mode = name.split('_')[1]
    folders = [main,out/f'{name}_flower_multiround_{mode}',out/f'{name}_final_assurance_{mode}',
               *(root/'results'/'runs'/f'{name}_{part}' for part in ('wan','stress','scale'))]
    dest=out/(name+'_results.zip')
    records={}
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for directory in folders:
            for path in sorted(directory.rglob('*')):
                rel=path.relative_to(root)
                if any(x in rel.parts for x in ('logs','secrets','network','.env')): continue
                if path.resolve()!=root.resolve()/rel or not path.is_file(): continue
                if path.suffix not in {'.csv','.tsv','.md','.json','.sol'} and path.name!='status.txt' and not path.name.endswith('.qdisc.txt'): continue
                data=path.read_bytes()
                records[str(rel)]=hashlib.sha256(data).hexdigest()
                z.writestr(str(rel),data)
        z.writestr('CONTENTS.json',json.dumps({'campaign':name,'sha256':records},indent=2))
    print('Results:',dest)
    return dest

if __name__=='__main__':
    collect(Path(__file__).resolve().parents[1],sys.argv[1])
