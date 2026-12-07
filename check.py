"""읽기 전용 검사. 선택한 출력 파일에만 점검 결과를 기록한다."""
import ast
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIP = {'raw', '.git', '.venv', 'venv', '__pycache__'}

def text(path):
    return path.read_text(encoding='utf-8-sig')

def filled(s):
    return bool(s.strip()) and not re.search(r'TODO|TBD|작성하세요|여기에 입력|\[입력\]|\[출력\]|_{3,}', s, re.I)

def main():
    files = [p for p in ROOT.rglob('*') if p.is_file() and not SKIP.intersection(p.relative_to(ROOT).parts)]
    results = []
    def run(name, fn):
        try:
            ok = bool(fn())
            results.append((name, ok))
        except Exception:
            results.append((name, False))
    def data():
        with (ROOT/'data/clean.csv').open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    def syntax():
        for p in files:
            if p.suffix == '.py':
                ast.parse(text(p), filename=str(p))
        return True
    def evidence():
        log = ROOT/'results/train_log.txt'
        sources = ['train.py','clean.py','data/clean.csv']
        hashes = json.loads(text(ROOT/'results/source_hashes.json'))
        return log.stat().st_size > 0 and all(log.stat().st_mtime_ns > (ROOT/p).stat().st_mtime_ns and hashlib.sha256((ROOT/p).read_bytes()).hexdigest() == hashes[p] for p in sources)
    def secrets():
        pattern = re.compile(r'''(?i)(?:api[_-]?key|secret[_-]?key|access[_-]?token)\s*[:=]\s*["'][^"'\r\n]+["']''')
        return not any(pattern.search(text(p)) for p in files if p.suffix.lower() in {'.py','.md','.txt','.toml','.yaml','.yml','.json','.env'})
    def privacy():
        rows = data()
        if not rows or any(any(s in c for s in ['이름','학번','연락처','주소']) for c in rows[0]):
            return False
        pattern = re.compile(r'01[016789][- .]?\d{3,4}[- .]?\d{4}|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
        return not any(pattern.search(str(v)) for row in rows for v in row.values())
    run('1 README', lambda: '넣으면' in text(ROOT/'README.md') and filled(text(ROOT/'README.md')))
    run('2 데이터 100행 이상', lambda: len(data()) >= 100)
    run('3 코드 문법', syntax)
    run('4 실행 증거·소스 해시', evidence)
    run('5 틀린 사례', lambda: (ROOT/'results/wrong_examples.csv').is_file())
    run('6 비밀키', secrets)
    run('7 개인정보', privacy)
    run('8 AI 기록', lambda: filled(text(ROOT/'AI_LOG.md')))
    report = '\n'.join(('PASS ' if ok else 'FAIL ') + name for name, ok in results)
    failed = sum(not ok for _, ok in results)
    report += f'\nFAIL {failed}개\n'
    print(report, end='')
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
        protected = {p.resolve() for p in files if p.suffix in {'.py','.csv','.md','.joblib','.json'}}
        if target in protected:
            raise ValueError('과제 파일을 점검 출력으로 덮어쓸 수 없습니다.')
        target.write_text(report, encoding='utf-8')
    return int(failed > 0)

if __name__ == '__main__':
    raise SystemExit(main())
