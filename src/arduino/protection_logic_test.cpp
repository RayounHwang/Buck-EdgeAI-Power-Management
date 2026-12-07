#include <iostream>
#include <array>
#include <cassert>
using namespace std;
constexpr int LOW=0,HIGH=1,INPUT_PULLUP=2,OUTPUT=3;
array<int,14> pins{}; int baud=0;
void pinMode(int,int){}
int digitalRead(int p){return pins[p];}
void digitalWrite(int p,int v){pins[p]=v;}
void delay(int){}
struct SerialT {void begin(int b){baud=b;} void println(const char*){}} Serial;
// Original Arduino sketch logic, preserving its input and output semantics.
const int PIN_AI_ANOMALY=7, PIN_HW_CRITICAL=8;
const int LED_CONVERTER_OK=2,LED_AI_WARNING=3,LED_HW_PROTECT=4,LED_PWM_ACTIVE=5;
void setup(){pinMode(7,INPUT_PULLUP);pinMode(8,INPUT_PULLUP);for(int p=2;p<=5;p++)pinMode(p,OUTPUT);Serial.begin(115200);}
void loop(){bool aiAnomaly=(digitalRead(7)==LOW);bool hwCritical=(digitalRead(8)==LOW);
 if(hwCritical){digitalWrite(4,HIGH);digitalWrite(3,LOW);digitalWrite(2,LOW);digitalWrite(5,LOW);Serial.println("HW CRITICAL -> Immediate Protection (AI bypassed)");}
 else if(aiAnomaly){digitalWrite(4,LOW);digitalWrite(3,HIGH);digitalWrite(2,LOW);digitalWrite(5,HIGH);Serial.println("AI Anomaly -> Warning (Converter still active)");}
 else{digitalWrite(4,LOW);digitalWrite(3,LOW);digitalWrite(2,HIGH);digitalWrite(5,HIGH);Serial.println("Normal Buck Operation");}delay(100);}
array<int,4> get(){return {pins[2],pins[3],pins[4],pins[5]};}
void step(int ai,int hw){pins[7]=ai?LOW:HIGH;pins[8]=hw?LOW:HIGH;loop();}
int main(){setup();assert(baud==115200);
 const array<array<int,4>,4> expected={{{1,0,0,1},{0,1,0,1},{0,0,1,0},{0,0,1,0}}};
 int tests=0;for(int ai=0;ai<=1;ai++)for(int hw=0;hw<=1;hw++){
 step(ai,hw);auto o=get();int ix=hw?2+(ai?1:0):ai;
 assert(o==expected[ix]);cout<<"TRUTH ai="<<ai<<" hw="<<hw<<" -> GYRB="<<o[0]<<o[1]<<o[2]<<o[3]<<" PASS\n";tests++;}
 const array<array<int,2>,6> seq={{{0,0},{1,0},{1,1},{1,0},{0,0},{0,1}}};
 const array<array<int,4>,6> seqExp={{{1,0,0,1},{0,1,0,1},{0,0,1,0},{0,1,0,1},{1,0,0,1},{0,0,1,0}}};
 for(size_t i=0;i<seq.size();i++){step(seq[i][0],seq[i][1]);assert(get()==seqExp[i]);cout<<"SEQ "<<i+1<<" ai="<<seq[i][0]<<" hw="<<seq[i][1]<<" PASS\n";tests++;}
 // State-history invariance: no latch is present in the submitted sketch.
 step(0,1);step(0,0);assert(get()==expected[0]);cout<<"LATCH TEST: NOT IMPLEMENTED (release returns to normal)\n";
 cout<<"TOTAL PASS="<<tests<<" FAIL=0\n";
}
