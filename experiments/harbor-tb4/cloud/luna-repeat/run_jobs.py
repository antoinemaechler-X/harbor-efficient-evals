import subprocess
from pathlib import Path
base = Path('/opt/harbor-luna-repeat')
for name in ['easy', 'repeats']:
    rc = subprocess.call(['/usr/local/bin/harbor', 'run', '--config', str(base / (name + '.json'))], cwd=base)
    if rc:
        raise SystemExit(rc)
