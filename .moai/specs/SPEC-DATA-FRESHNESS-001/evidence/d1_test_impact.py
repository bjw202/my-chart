# plan-audit D-9: D1=A/B 가 종목 단위 1W 값(stock_meta.chg_1w·stage chg_1w·트리맵/버블/지수 1W)의 출처를 바꿀 때
# 기존 테스트 중 "값을 단언"하는 것을 센다. 읽기 전용. 실행: python -I <이 파일> (저장소 루트에서)
import ast, re, pathlib, sys
ROOT = pathlib.Path('.')
KEY = re.compile(r"chg_1w|CHG_1W|Chg1w|price_change")
files_py = sorted(set(p for d in ('tests', 'backend/tests') for p in ROOT.joinpath(d).rglob('test_*.py')))
ref_py, hits_py = [], []
for p in files_py:
    src = p.read_text(encoding='utf-8')
    if not KEY.search(src):
        continue
    ref_py.append(str(p))
    try:
        tree = ast.parse(src)
    except SyntaxError:
        continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            seg = ast.get_source_segment(src, node) or ''
            if KEY.search(seg):
                hits_py.append((str(p), node.lineno, ' '.join(seg.split())[:140]))
files_ts = sorted(p for p in ROOT.joinpath('frontend/src').rglob('*.test.ts*'))
ref_ts, hits_ts = [], []
for p in files_ts:
    src = p.read_text(encoding='utf-8')
    if not KEY.search(src):
        continue
    ref_ts.append(str(p))
    for m in re.finditer(r"expect\((?:[^;]|\n)*?\)\s*\.\s*(?:not\.)?\w+\((?:[^;]|\n)*?\)", src):
        seg = m.group(0)
        if KEY.search(seg):
            hits_ts.append((str(p), src[:m.start()].count('\n') + 1, ' '.join(seg.split())[:140]))
print('python test files referencing stock-level 1W keys:', len(ref_py))
print('python assert statements mentioning them:', len(hits_py))
for h in hits_py: print('  PY', *h)
print('ts test files referencing:', len(ref_ts))
print('ts expect(...) statements mentioning them:', len(hits_ts))
for h in hits_ts: print('  TS', *h)
