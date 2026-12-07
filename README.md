# Buck + Edge AI · 전원 열화 진단과 우선 보호

**Chonnam National University · Microprocessor Research · 2026**

AI 가속기 전원에서 부하 변화로 생긴 전압 편차를 줄이고, 부품 열화 경고와 긴급 차단을 분리하는 설계를 평가했다. 12 V 입력과 1 V, 20 A 출력을 기준으로 삼았다.

This project evaluates PI regulation and separates condition monitoring from emergency shutdown. The switching model reduced peak deviation by 42.6%. On measured capacitor records, linear regression outperformed the CNN. Electrical operation and NPU deployment remain unverified.

[국문 논문](docs/ko.pdf) · [English paper](docs/en.pdf) · [발표자료](docs/slides.pdf) · [A3](docs/catalog.pdf) · [15초](media/JNU_15s.mp4) · [90초](media/JNU_90s.mp4)

![Output voltage vs time](results/transient.svg)

회청색은 고정 듀티, 청록색은 PI 제어다. 가로축은 시간(µs), 세로축은 출력 전압(V)이다. 100 µs에서 부하가 10 A에서 18 A로 증가한다.

## 시스템 구성

~~~mermaid
flowchart TD
 A[12 V] --> B[Buck + PI] --> C[1 V / 20 A]
 B --> D[전압 · 전류 · 온도]
 D --> E[1D CNN] --> F[열화 경고]
 D --> G[비교기] --> H[SET 우선 래치]
 H --> I[PWM 차단]
~~~

AI는 경고와 기록을 담당한다. 과전류·과전압·과열은 리셋보다 우선하도록 설계했다. NPU 후보는 i.MX RT700의 eIQ Neutron이다. INT8 추론, 실물 전력단과 비교기 차단 시간은 후속 검증 대상이다.

## 결과와 한계

|시험|결과|해석|
|---|---|---|
|20 ns 스위칭 모델|225.319 → 129.224 mV|최대 절대 편차 42.6486% 감소|
|합성 이진 분류|357/400 · 89.25%|미탐 38건, 오탐 5건|
|합성 4분류|286/400 · 71.50%|잡음 증가 시 70.00%, 목표 95% 미달|
|NASA 실측 자료 예측|OLS 0.620, CNN 0.742, 직전 값 2.421%p|48개 예측의 MAE, 선형회귀 우위|
|보호 로직|Python 64조합, C++ 10건 통과|별도 C++ 예제는 래치 미구현|

4분류 모델은 리플, 부하, 인덕터 전류 변화량, 온도 추정값과 주변 온도를 입력으로 사용한다. 두 합성곱 층과 평균 풀링으로 네 상태를 구분한다. 학습·검증·시험 표본은 각각 1200·400·400건이다. 합성 시험과 NASA의 연속값 예측은 서로 다른 과제다.

![Confusion matrices](results/z20.png)

Arduino와 Wokwi는 상태 표시용 교육 모형이다. 실제 조립 사진과 비교기 개념도는 [웹페이지](index.html)에 있다. 소프트웨어 시험은 전기적 동작이나 보호 속도를 입증하지 않는다.

## 직접 확인하기

압축을 풀고 index.html을 열거나 루트에서 python -m http.server 8000 --bind 127.0.0.1 을 실행한다. 검증은 Python과 NumPy 설치 후 python reproduction/check.py 로 시작한다.

[재현 안내](reproduction/README.md) · [참고문헌](references/README.md) · [파형 CSV](results/transient.csv) · [NASA 집계값](results/nasa-metrics.csv)

docs는 공개 검토용 PDF, src는 실행 코드, data는 자체 생성 합성 표본, results는 평가값과 그래프, media는 공개 검토용 재편집본이다. 원시 실측 자료와 학습 가중치는 포함하지 않는다.

[GitHub repository](https://github.com/RayounHwang/Buck-EdgeAI-Power-Management) · 비공개 저장소로 열람 권한이 필요하다.

[GitHub repository](https://github.com/RayounHwang/Buck-EdgeAI-Power-Management) · 비공개 저장소로 열람 권한이 필요하다.
