from pathlib import Path
import contextlib
import hashlib
import json
import sys
import platform
import joblib
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from clean import ROOT, NUM, CAT, FEATURES, LIMITS

SEED = 42

class Tee:
    def __init__(self, *streams):
        self.streams = streams
    def write(self, text):
        for s in self.streams:
            s.write(text)
            s.flush()
    def flush(self):
        for s in self.streams:
            s.flush()

def main():
    d = pd.read_csv(ROOT / 'data/clean.csv')
    xtrain, xtest, ytrain, ytest = train_test_split(d[FEATURES], d['대여수준'], test_size=0.25, stratify=d['대여수준'], random_state=SEED)
    print('가상 데이터 B; seed=', SEED, '; Python=', platform.python_version(), '; sklearn=', sklearn.__version__)
    print('훈련:', len(xtrain), '테스트:', len(xtest))
    print('결측 대체·표준화·인코딩은 각 훈련 fold에만 fit합니다.')
    estimators = {'기준선': DummyClassifier(strategy='most_frequent'), '로지스틱 회귀': LogisticRegression(max_iter=1000, random_state=SEED), '은닉층 MLP': MLPClassifier(hidden_layer_sizes=(16,), max_iter=1500, solver='lbfgs', alpha=1.0, random_state=SEED)}
    fitted, scores = {}, []
    for name, estimator in estimators.items():
        prep = ColumnTransformer([('numeric', make_pipeline(SimpleImputer(strategy='median'), StandardScaler()), NUM), ('category', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)])
        model = make_pipeline(prep, estimator)
        cv = cross_val_score(model, xtrain, ytrain, cv=StratifiedKFold(5, shuffle=True, random_state=SEED), scoring='accuracy')
        model.fit(xtrain, ytrain)
        fitted[name] = model
        scores.append({'모델': name, '훈련 정확도': accuracy_score(ytrain, model.predict(xtrain)), '교차검증 정확도': float(cv.mean()), '테스트 정확도': accuracy_score(ytest, model.predict(xtest))})
    # 테스트 점수를 선택에 사용하지 않는다.
    chosen = max(scores[1:], key=lambda r: r['교차검증 정확도'])['모델']
    model = fitted[chosen]
    table = pd.DataFrame(scores)
    print(table.to_string(index=False, float_format=lambda n: f'{n:.6f}'))
    pred = model.predict(xtest)
    labels = ['적음', '많음']
    cm = confusion_matrix(ytest, pred, labels=labels)
    print('선택:', chosen, '(훈련 내부 5-fold 교차검증 기준)')
    print('혼동행렬: 행=실제, 열=예측; 순서=', labels)
    print(cm)
    wrong = xtest.copy()
    wrong['실제'] = ytest
    wrong['예측'] = pred
    wrong = wrong[wrong['실제'] != wrong['예측']]
    wrong.to_csv(ROOT / 'results/wrong_examples.csv', index=False, encoding='utf-8-sig')
    print('오분류 수:', len(wrong))
    print(wrong.head(3).to_string(index=False))
    bounds = {c: [float(xtrain[c].min()), float(xtrain[c].max())] for c in NUM}
    joblib.dump({'model': model, 'bounds': bounds, 'features': FEATURES, 'name': chosen, 'limits': LIMITS}, ROOT / 'results/model.joblib')
    metrics = {'scores': scores, 'chosen': chosen, 'confusion_matrix': cm.tolist(), 'labels': labels, 'train_rows': len(xtrain), 'test_rows': len(xtest), 'bounds': bounds, 'seed': SEED}
    (ROOT / 'results/metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    hashes = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in ['clean.py', 'train.py', 'data/clean.csv']}
    (ROOT / 'results/source_hashes.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')

if __name__ == '__main__':
    (ROOT / 'results').mkdir(exist_ok=True)
    with (ROOT / 'results/train_log.txt').open('w', encoding='utf-8') as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)), contextlib.redirect_stderr(Tee(sys.stderr, log)):
            try:
                main()
            except Exception:
                import traceback
                traceback.print_exc()
                raise
