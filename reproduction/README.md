# Reproduction / 재현 절차

저장소 루트에서 실행한다. Python 3.11 이상과 C++17 컴파일러를 권장한다. 전체 학습 환경의 원래 버전은 기록되지 않아 동일 결과를 보장하지 않는다.

~~~sh
python -m venv .venv
. .venv/bin/activate
pip install numpy
python reproduction/check.py
g++ -std=c++17 src/arduino/protection_logic_test.cpp -o /tmp/buck-test
/tmp/buck-test
~~~

check.py는 제출 코드의 스위칭 모델을 40, 20, 10 ns 간격으로 각각 실행하고 원래 JSON의 6개 편차와 대조한다. 20 ns 계산의 로그 간격은 0.2 µs이다. 100 µs 이상 200 µs 미만의 로그에서 최대 편차를 구한다. 보호 논리와 보관된 혼동행렬도 확인한다. 재학습 절차는 아래와 같다.

~~~sh
pip install -r reproduction/requirements.txt
python src/simulation/extended_validation.py
python src/binary/run.py
python src/cnn/run.py
~~~

각 스크립트는 자신의 폴더에 결과를 쓴다. results의 보관값과 별도로 비교한다. extended_validation의 초기 합성 과제와 이후 이진·4분류를 혼합하지 않는다. data의 두 CSV는 원래 실행에서 생성된 표본이다. 실행할 때 입력 신호를 다시 생성한다.

NASA Electrical Stress-2의 EOS_DataSet.mat는 사용 조건을 확인하고 별도로 준비한다. ESR, C, aging_time 변수가 필요하다. src/nasa에 배치 후 그 폴더에서 python train.py를 실행한다. 6개 기록을 하나씩 제외하고 3시점으로 다음 값을 예측한다. pred.csv에서 절대오차 평균과 제곱평균제곱근을 계산한다. results/nasa-metrics.csv의 첫 행은 MAE, 다음 행은 RMSE다.

Wokwi Arduino Uno 프로젝트에서 src/arduino/sketch.ino와 diagram.json을 사용한다. DHT sensor library 및 Adafruit Unified Sensor를 추가한다. C++ 시험은 별도 단순 모형이므로 현재 스케치 검증으로 해석하지 않는다.
