from pathlib import Path
import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='따릉이 하루 예측', page_icon='🚲', layout='centered')
st.caption('딥러닝 기초 · CH14 · 23·24학번 B 데이터')
st.title('🚲 오늘, 대여가 많을까요?')
st.write('하루 조건을 입력해 대여 수준을 예측합니다. 수업용 가상 데이터 실험입니다.')
path = ROOT / 'results/model.joblib'
if not path.exists():
    st.error('학습 모델이 없습니다. 먼저 clean.py와 train.py를 실행하세요.')
    st.stop()
# 이 프로젝트에서 직접 만든 모델만 읽는다.
bundle = joblib.load(path)
a, b = st.columns(2)
with a:
    day = st.selectbox('요일', list('월화수목금토일'))
    racks = st.number_input('거치대 수', value=20, step=1)
    rain = st.number_input('강수량 (mm)', value=0.0, step=0.1)
with b:
    kind = st.selectbox('대여소 유형', ['주거지', '역세권', '대학가', '공원'])
    temp = st.number_input('기온 (°C)', value=20.0, step=0.5)
    wind = st.number_input('풍속 (m/s)', value=2.0, step=0.1)
row = {'요일': day, '대여소유형': kind, '거치대수': racks, '기온': temp, '강수량': rain, '풍속': wind}
invalid = racks <= 0 or rain < 0 or wind < 0 or not -40 <= temp <= 50
outside = [f'{c}: {lo:g}~{hi:g}' for c, (lo, hi) in bundle['bounds'].items() if not lo <= row[c] <= hi]
if invalid:
    st.error('거치대 수는 양수, 강수량·풍속은 0 이상, 기온은 수업용 허용 범위 -40~50°C여야 합니다.')
if outside:
    st.warning('훈련 범위 밖 입력입니다. 예측 신뢰가 낮습니다. 훈련 범위: ' + ', '.join(outside))
if st.button('대여 수준 예측', type='primary', disabled=invalid):
    result = bundle['model'].predict(pd.DataFrame([row], columns=bundle['features']))[0]
    st.success(f'예측 대여 수준: {result}')
    st.caption('예측은 하루 대여 수준 분류이며, 현재 남은 자전거 수가 아닙니다.')
st.divider()
st.subheader('이 앱의 한계')
for limit in bundle['limits']:
    st.write('• ' + limit)
st.caption('모델: ' + bundle['name'] + ' · 입력값을 외부 서버로 전송하거나 파일에 저장하는 코드는 없습니다.')
