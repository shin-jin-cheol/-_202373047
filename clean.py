from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent
NUM = ['거치대수', '기온', '강수량', '풍속']
CAT = ['요일', '대여소유형']
FEATURES = CAT + NUM
LIMITS = ['수업용 가상 데이터로 학습했으므로 실제 서울시 대여량이나 재고를 보장하지 않습니다.', '날짜별 행사·계절·대여소별 특성을 모두 반영하지 못하며, 학습 범위 밖 입력은 신뢰하기 어렵습니다.']

def main():
    d = pd.read_csv(ROOT / 'raw' / '따릉이_B.csv')
    audit = []
    def record(col, count, action, reason):
        audit.append(dict(column=col, rows=int(count), action=action, reason=reason))
    record('전체', d.duplicated().sum(), '완전히 같은 행 제거', '같은 관측이 훈련과 테스트에 중복 배치되는 것을 방지')
    d = d.drop_duplicates().copy()
    days = dict(zip(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], list('월화수목금토일')))
    days.update({x+'요일':x for x in '월화수목금토일'})
    s = d['요일'].astype(str).str.strip().replace(days)
    record('요일', (s != d['요일']).sum(), '한 글자 한국어 요일로 통일', '같은 요일을 다른 범주로 학습하지 않기 위해')
    d['요일'] = s
    if not s.isin(list('월화수목금토일')).all():
        raise ValueError('알 수 없는 요일이 있습니다.')
    s = d['기온'].astype(str)
    record('기온', s.str.contains('도', regex=False).sum(), '도 단위 문자 제거 후 숫자로 변환', '문자와 숫자의 혼용 해소')
    d['기온'] = pd.to_numeric(s.str.replace('도', '', regex=False), errors='raise')
    bad = ~d['기온'].between(-40, 50)
    record('기온', bad.sum(), '수업용 허용 범위 -40~50 밖 값을 결측으로 전환', '잘못된 값을 정상 기온으로 학습하지 않음')
    d.loc[bad, '기온'] = float('nan')
    bad = d['거치대수'] <= 0
    record('거치대수', bad.sum(), '0 이하 값을 결측으로 전환', '실제 수를 추측해서 절댓값으로 고치지 않음')
    d.loc[bad, '거치대수'] = float('nan')
    record('강수량', d['강수량'].isna().sum(), '결측 유지, train.py에서 훈련 중앙값으로 대체', '누락을 비가 안 온 날로 단정하지 않음')
    for col in ['강수량', '풍속']:
        if (d[col].dropna() < 0).any():
            raise ValueError(f'{col} 음수를 확인하세요.')
    record('담당자연락처', d['담당자연락처'].notna().sum(), '열 제거', '예측에 불필요한 연락처 형식 정보 제외')
    record('대여건수', d['대여건수'].notna().sum(), '열 제거', '예측 시 알 수 없는 정답 유출 변수 제외')
    record('날짜·대여소번호', len(d), '입력 명세에 없는 두 열 제외', '날짜와 식별자에 대한 단순 암기 방지')
    if not d['대여수준'].isin(['많음', '적음']).all():
        raise ValueError('잘못된 정답 라벨')
    d = d[FEATURES + ['대여수준']]
    (ROOT / 'data').mkdir(exist_ok=True)
    (ROOT / 'results').mkdir(exist_ok=True)
    d.to_csv(ROOT / 'data/clean.csv', index=False, encoding='utf-8-sig')
    (ROOT / 'results/clean_audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    print('가상 데이터 B; 정제 후 행 수:', len(d))
    for a in audit:
        print(a)
    print('결측값 통계 학습은 아직 수행하지 않았습니다.')

if __name__ == '__main__':
    main()
