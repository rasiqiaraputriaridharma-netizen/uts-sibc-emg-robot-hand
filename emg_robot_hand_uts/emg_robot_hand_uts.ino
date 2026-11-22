/*
 * UTS SIBC 2026 — EMG -> tangan robot (Arduino UNO + Olimex SHIELD-EKG-EMG)
 * -------------------------------------------------------------------------
 * - Sampling A0 tetap 500 Hz, kirim "raw,mavFallback\n" ke PC (115200 baud).
 * - Terima "S45" (relax) / "S70" (grip) dari Python. Angka ini PERINTAH LOGIS;
 *   sudut fisik servo diatur di OPEN_DEG / GRIP_DEG di bawah.
 * - Fallback: bila tidak ada perintah dari PC > 1 s, Arduino memutuskan sendiri
 *   memakai MAV dari |x[n] - x[n-10]| + histeresis TH_ON / TH_OFF.
 *   Selisih 10 sampel (= 20 ms = tepat 1 periode 50 Hz di 500 Hz) membuang
 *   dengung listrik 50 Hz beserta harmoniknya dan offset DC.
 *   LED bawaan (pin 13) menyala = mode fallback.
 *
 * Ambang TH_ON / TH_OFF: isi dari keluaran tahap3_learning.py.
 */
#include <Servo.h>

// ---------------- Pengaturan ----------------
#define EMG_PIN        A0
#define SERVO_PIN      9       // jumper shield D4/D9: bila ada gangguan, pindahkan jumper ke D4

// Sudut FISIK servo. Lihat tabel initial degree di modul (servo no. 5 = 155).
// Modul: JANGAN gerakkan lebih dari 20 derajat dari posisi awal -> cek dengan asisten.
#define OPEN_DEG       45      // servo 3: posisi awal = tangan lurus/terbuka
#define GRIP_DEG       70     // coba dulu 15° ke bawah

#define TH_ON          4.4
#define TH_OFF         2.0
#define MIN_HOLD_MS    150     // fallback: tahan keadaan minimal ini (anti-getar)

#define BAUD           115200
#define SAMPLE_US      2000    // 500 Hz
#define PC_TIMEOUT_MS  1000

// Konstanta filter integer (harus sama dengan emg_common.py)
#define COMB_N         10      // selisih 10 sampel -> nol di 0, 50, 100, 150, 200 Hz
#define MAV_SHIFT      5       // MAV EMA, alpha = 1/32 (~64 ms)

Servo servo;

int  hist[COMB_N];            // 10 sampel terakhir
uint8_t histIdx = 0;
bool histFull = false;
long mavAcc  = 0;             // MAV * 16 * 32
bool gripFb  = false;         // keadaan fallback
unsigned long lastFbChange = 0;

bool pcMode = false;
unsigned long lastPcCmd = 0;
unsigned long nextSample = 0;
int  currentDeg = -1;

char cmdBuf[16];
uint8_t cmdLen = 0;

void moveTo(int deg) {
  if (deg != currentDeg) {    // tulis hanya saat berubah
    servo.write(deg);
    currentDeg = deg;
  }
}

void handleCommand(const char *s) {
  if (s[0] == 'S' || s[0] == 's') {
    int a = atoi(s + 1);
    // perintah logis -> sudut fisik; 45 = buka, 70 = genggam
    moveTo(a >= 58 ? GRIP_DEG : OPEN_DEG);
    pcMode = true;
    lastPcCmd = millis();
  }
}

void setup() {
  Serial.begin(BAUD);
  pinMode(LED_BUILTIN, OUTPUT);
  servo.attach(SERVO_PIN);
  moveTo(OPEN_DEG);
  nextSample = micros();
}

void loop() {
  // 1) Perintah dari PC (non-blocking)
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (cmdLen > 0) { cmdBuf[cmdLen] = '\0'; handleCommand(cmdBuf); cmdLen = 0; }
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = c;
    }
  }

  // 2) Sampling 500 Hz
  unsigned long now = micros();
  if ((long)(now - nextSample) < 0) return;
  nextSample += SAMPLE_US;

  int raw = analogRead(EMG_PIN);

  // 3) MAV untuk fallback (selalu dihitung)
  int old = histFull ? hist[histIdx] : raw;
  hist[histIdx] = raw;
  histIdx++;
  if (histIdx >= COMB_N) { histIdx = 0; histFull = true; }
  long dev16 = (long)abs(raw - old) << 4;     // |x[n] - x[n-10]| * 16
  mavAcc += dev16 - (mavAcc >> MAV_SHIFT);
  long mav16 = mavAcc >> MAV_SHIFT;          // MAV * 16

  // 4) Kirim ke PC: raw,MAV
  Serial.print(raw);
  Serial.print(',');
  Serial.println(mav16 >> 4);

  // 5) Fallback bila PC diam
  unsigned long ms = millis();
  if (pcMode && (ms - lastPcCmd > PC_TIMEOUT_MS)) pcMode = false;
  digitalWrite(LED_BUILTIN, pcMode ? LOW : HIGH);
  if (!pcMode) {
    if (ms - lastFbChange >= MIN_HOLD_MS) {
      if (!gripFb && mav16 > (long)(TH_ON * 16))  { gripFb = true;  lastFbChange = ms; }
      if ( gripFb && mav16 < (long)(TH_OFF * 16)) { gripFb = false; lastFbChange = ms; }
    }
    moveTo(gripFb ? GRIP_DEG : OPEN_DEG);
  }
}
