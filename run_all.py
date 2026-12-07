from pathlib import Path
import subprocess
import sys
import shutil

ROOT = Path(__file__).resolve().parent

def main():
    logfile = ROOT / 'results/run.log'
    logfile.parent.mkdir(exist_ok=True)
    if logfile.exists():
        shutil.copy2(logfile, ROOT / 'results/run.previous.log')
    with logfile.open('w', encoding='utf-8') as log:
        for args in [['clean.py'], ['train.py'], ['check.py', 'check_final.txt']]:
            command = [sys.executable, '-X', 'utf8', *args]
            log.write('COMMAND: ' + ' '.join(command) + '\n')
            log.flush()
            done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
            output = done.stdout + done.stderr
            log.write(output + f'\nexit_code={done.returncode}\n')
            log.flush()
            print(output, end='')
            if done.returncode:
                return done.returncode
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
