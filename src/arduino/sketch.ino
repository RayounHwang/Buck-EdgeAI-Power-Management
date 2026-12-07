#include <DHT.h>
#define VOLTAGE_PIN A0
#define BTN_ANOMALY 2
#define BTN_OCP 3
#define BTN_OTP 4
#define BTN_RESET 5
#define DHT_PIN 6
#define DHT_TYPE DHT22
#define PWM_PIN 9
#define LATCH_PIN 10
#define DATA_PIN 11
#define CLOCK_PIN 12
DHT dht(DHT_PIN, DHT_TYPE);
const float V_REF = 1.0;
const float V_LOW = 0.90, V_WARN = 1.05, V_OVP = 1.10;
const float T_WARN = 28.0, T_OTP = 32.0;
const int FILTER_COUNT = 5, PWM_DUTY = 21;
const unsigned long SAMPLE_TIME = 100, DHT_TIME = 2000;
float voltage = 0.0, temperature = 0.0, humidity = 0.0;
bool temperatureValid = false;
bool rawAnomaly = false, filteredAnomaly = false;
bool OVP = false, OCP = false, OTP = false;
bool criticalFault = false, protectionLatch = false;
bool pwmEnabled = false, resetAvailable = false;
bool previousReset = false;
int anomalyCount = 0;
unsigned long lastSample = 0, lastDHT = 0;

void updateLEDs() {
  byte ledState = 0;
  bitWrite(ledState, 0, pwmEnabled && !filteredAnomaly && !rawAnomaly);
  bitWrite(ledState, 1, pwmEnabled);
  bitWrite(ledState, 2, resetAvailable);
  bitWrite(ledState, 3, rawAnomaly);
  bitWrite(ledState, 4, filteredAnomaly);
  bitWrite(ledState, 5, temperatureValid && temperature >= T_WARN);
  bitWrite(ledState, 6, criticalFault);
  bitWrite(ledState, 7, protectionLatch);
  digitalWrite(LATCH_PIN, LOW);
  shiftOut(DATA_PIN, CLOCK_PIN, MSBFIRST, ledState);
  digitalWrite(LATCH_PIN, HIGH);
}
void printData() {
  Serial.print("Voltage:"); Serial.print(voltage, 3);
  Serial.print("\tReference:"); Serial.print(V_REF);
  Serial.print("\tOVP_Limit:"); Serial.print(V_OVP);
  Serial.print("\tAnomaly:"); Serial.print(filteredAnomaly);
  Serial.print("\tCritical:"); Serial.print(criticalFault);
  Serial.print("\tLatch:"); Serial.print(protectionLatch);
  Serial.print("\tPWM:"); Serial.print(pwmEnabled);
  Serial.print("\tTemperature:");
  if (temperatureValid) { Serial.print(temperature); }
  else { Serial.print("nan"); }
  Serial.println();
}
void setup() {
  Serial.begin(115200);
  pinMode(BTN_ANOMALY, INPUT_PULLUP);
  pinMode(BTN_OCP, INPUT_PULLUP);
  pinMode(BTN_OTP, INPUT_PULLUP);
  pinMode(BTN_RESET, INPUT_PULLUP);
  pinMode(PWM_PIN, OUTPUT);
  pinMode(LATCH_PIN, OUTPUT);
  pinMode(DATA_PIN, OUTPUT);
  pinMode(CLOCK_PIN, OUTPUT);
  digitalWrite(PWM_PIN, LOW);
  dht.begin();
  updateLEDs();
}
void loop() {
  unsigned long now = millis();
  int adcValue = analogRead(VOLTAGE_PIN);
  voltage = adcValue * 1.5 / 1023.0;
  bool anomalyButton = digitalRead(BTN_ANOMALY) == LOW;
  bool ocpButton = digitalRead(BTN_OCP) == LOW;
  bool otpButton = digitalRead(BTN_OTP) == LOW;
  bool resetButton = digitalRead(BTN_RESET) == LOW;
  bool resetEvent = resetButton && !previousReset;
  previousReset = resetButton;
  rawAnomaly = (voltage < V_LOW) || (voltage > V_WARN) || anomalyButton;
  bool sampleDue = now - lastSample >= SAMPLE_TIME;
  if (sampleDue) {
    lastSample = now;
    if (rawAnomaly) {
      if (anomalyCount < FILTER_COUNT) { anomalyCount++; }
    } else { anomalyCount = 0; }
    filteredAnomaly = anomalyCount >= FILTER_COUNT;
  }
  OVP = voltage >= V_OVP;
  OCP = ocpButton;
  OTP = otpButton || (temperatureValid && temperature >= T_OTP);
  criticalFault = OVP || OCP || OTP;
  if (criticalFault) { protectionLatch = true; }
  else if (resetEvent) { protectionLatch = false; }
  pwmEnabled = !protectionLatch;
  if (pwmEnabled) { analogWrite(PWM_PIN, PWM_DUTY); }
  else { digitalWrite(PWM_PIN, LOW); }
  resetAvailable = protectionLatch && !criticalFault;
  if (now - lastDHT >= DHT_TIME) {
    lastDHT = now;
    float newTemp = dht.readTemperature();
    float newHum = dht.readHumidity();
    temperatureValid = !isnan(newTemp);
    if (temperatureValid) { temperature = newTemp; }
    if (!isnan(newHum)) { humidity = newHum; }
  }
  updateLEDs();
  if (sampleDue) { printData(); }
}
