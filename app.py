from pathlib import Path
import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='따릉이 하루 예측', layout='wide')
st.markdown('''<style>
.block-container {max-width:1120px;padding-top:3rem;padding-bottom:2rem;}
.hero {background:#123e32;color:#fff;padding:32px 36px;border-radius:24px;margin-bottom:28px;}
.hero .eyebrow {color:#bde9bd;font-size:12px;letter-spacing:2px;font-weight:700;}
.hero h1 {word-break:keep-all;color:#fff;font-size:36px;line-height:1.3;padding:12px 0;letter-spacing:-1.2px;}
.hero p {color:#dbebe1;margin:0;line-height:1.7;}
.step {font-size:12px;letter-spacing:1px;font-weight:700;color:#24744c;margin-bottom:4px;}
.result {height:200px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;border-radius:20px;background:#eaf5e8;padding:28px;text-align:center;margin:12px 0;}
.result .label {color:#436350;font-size:14px;}
.result .value {font-size:56px;font-weight:800;color:#19573a;line-height:1.5;}
.result .note {color:#436350;font-size:14px;}
.empty {height:200px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;border:1px dashed #b9cabc;border-radius:20px;padding:35px 20px;text-align:center;color:#536b5d;margin:12px 0;}
.input-guide {background:#edf5e9;border:1px solid #d9e8d4;border-radius:14px;padding:16px 18px;margin-top:8px;color:#365441;}
.input-guide h4 {display:flex;align-items:center;gap:8px;font-size:14px;font-weight:700;margin:0 0 10px;padding:0;color:#245339;}
.input-guide .info-icon {display:inline-flex;align-items:center;justify-content:center;width:17px;height:17px;border:1.5px solid currentColor;border-radius:50%;font-size:12px;font-family:serif;flex-shrink:0;}
.input-guide ul {margin:0;padding-left:18px;font-size:13px;line-height:1.65;word-break:keep-all;}
.input-guide li {margin:5px 0;}
.guide-tip {border-top:1px solid #cddfc8;margin-top:12px;padding-top:12px;font-size:13px;line-height:1.6;word-break:keep-all;} .guide-tip strong {display:block;margin-bottom:4px;color:#245339;}
.st-key-inputs,.st-key-output {background:white;border-radius:20px;}
@media(max-width:640px){.hero{padding:24px}.hero h1{font-size:28px}.block-container{padding-top:2rem}.result .value{font-size:44px}}
</style>''', unsafe_allow_html=True)
st.markdown('''<div class="hero"><div class="eyebrow">seoulbikerentprediction 서울 따릉이 대여 예측</div>
<h1>오늘의 조건으로,<br>대여 수준을 알아보세요.</h1>
<p>요일과 날씨를 넣으면 대여 수준을 예측해요.</p></div>''', unsafe_allow_html=True)
path = ROOT / 'results/model.joblib'
if not path.exists():
    st.error('학습 모델이 없습니다. 먼저 clean.py와 train.py를 실행하세요.')
    st.stop()
# 직접 학습한 모델만 읽는다.
bundle = joblib.load(path)
left, right = st.columns([1.25, 1], gap='large')
with left:
    with st.container(border=True, height=720, key='inputs'):
        st.markdown('<div class="step">01 · INPUT</div>', unsafe_allow_html=True)
        st.subheader('어떤 하루인가요?')
        st.caption('대여소와 날씨 조건을 선택해 주세요.')
        a, b = st.columns(2)
        with a:
            day = st.selectbox('요일', list('월화수목금토일'), key='day')
            racks = st.number_input('거치대 수', value=20, step=1, key='racks')
            rain = st.number_input('강수량 (mm)', value=0.0, step=0.1, key='rain')
        with b:
            kind = st.selectbox('대여소 유형', ['주거지', '역세권', '대학가', '공원'], key='kind')
            temp = st.number_input('기온 (°C)', value=20.0, step=0.5, key='temp')
            wind = st.number_input('풍속 (m/s)', value=2.0, step=0.1, key='wind')
        row = {'요일': day, '대여소유형': kind, '거치대수': racks, '기온': temp, '강수량': rain, '풍속': wind}
        invalid = racks <= 0 or rain < 0 or wind < 0 or not -40 <= temp <= 50
        outside = [f'{c}: {lo:g}~{hi:g}' for c, (lo, hi) in bundle['bounds'].items() if not lo <= row[c] <= hi]
        if invalid:
            st.error('거치대 수는 양수, 강수량·풍속은 0 이상, 기온은 수업용 허용 범위 -40~50°C여야 합니다.')
        if outside:
            st.warning('훈련 범위 밖 입력입니다. 예측 신뢰가 낮습니다. 훈련 범위: ' + ', '.join(outside))
        clicked = st.button('대여 수준 예측', type='primary', disabled=invalid, width='stretch')

        st.markdown('''<aside class="input-guide" aria-label="입력 가이드">
<h4><span class="info-icon" aria-hidden="true">i</span>입력 가이드</h4>
<ul>
<li>거치대 수는 대여소에 설치된 전체 거치대 개수입니다.</li>
<li>비가 오지 않는 조건은 강수량을 <strong>0mm</strong>로 입력하세요.</li>
<li>기온·강수량·풍속은 예측하려는 날의 조건을 입력하세요.</li>
<li>값을 변경했다면 예측 버튼을 다시 눌러 주세요.</li>
</ul><div class="guide-tip"><strong>이렇게 사용해 보세요</strong>요일이나 강수량 중 하나만 바꿔 다시 예측해 보세요.<br>나머지 조건을 같게 두면 결과를 비교하기 쉽습니다.</div></aside>''', unsafe_allow_html=True)
        if clicked:
            prediction = bundle['model'].predict(pd.DataFrame([row], columns=bundle['features']))[0]
            st.session_state['prediction'] = {'row': row.copy(), 'value': str(prediction)}
with right:
    with st.container(border=True, height=720, key='output'):
        st.markdown('<div class="step">02 · RESULT</div>', unsafe_allow_html=True)
        st.subheader('오늘의 예측')
        saved = st.session_state.get('prediction')
        if saved and saved['row'] == row and not invalid:
            # 렌더링하는 라벨은 모델의 두 허용 클래스만 사용한다.
            value = saved['value']
            if value not in ['많음', '적음']:
                st.error('모델이 알 수 없는 분류를 반환했습니다.')
            else:
                st.markdown(f'<div class="result"><div class="label">예측 대여 수준</div><div class="value">{value}</div><div class="note">입력한 하루 조건을 기준으로 한 분류</div></div>', unsafe_allow_html=True)
                st.success(f'예측 완료 · 대여 수준: {value}')
                if outside:
                    st.warning('범위 밖 조건이 포함되어 있습니다. 결과를 신중하게 해석해 주세요.')
        else:
            st.markdown('<div class="empty">조건을 고르고<br>예측 버튼을 눌러 주세요.</div>', unsafe_allow_html=True)
            if saved:
                st.info('입력이 바뀌었습니다. 새 조건으로 다시 예측해 주세요.')
        st.markdown('**선택한 조건**')
        st.write(f'{day}요일 · {kind} · 거치대 {racks}개')
        st.caption(f'기온 {temp:g}°C · 강수량 {rain:g}mm · 풍속 {wind:g}m/s')
        st.divider()
        st.caption('하루 대여 수준을 분류하는 앱입니다. 현재 남아 있는 자전거 수를 나타내지 않습니다.')
st.markdown('')
with st.container(border=True):
    st.markdown('**사용 전 알아두세요 · 이 앱의 한계**')
    st.markdown('- 가상데이터로 학습했으며, 실제 서울시 대여량이나 재고와 다를 수 있습니다.\n- 날짜별 특성, 계절, 대여소별 특성을 모두 반영하지 못하며, 학습 범위 밖 입력은 신뢰하기 어렵습니다.')
st.caption('모델: ' + bundle['name'] + ', 입력값을 외부 서버로 전송하거나 파일에 저장하지 않습니다.')
