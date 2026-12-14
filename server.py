#include <M5Unified.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <vector>

const char* WIFI_SSID  = "ВАШ_WIFI_ИЛИ_ТОЧКА_ДОСТУПА_ТЕЛЕФОНА";
const char* WIFI_PASS  = "ПАРОЛЬ";
const char* SERVER_URL = "https://твой-сервис.up.railway.app/latest";
const uint32_t POLL_MS = 2000;

const int SCREEN_W = 135, SCREEN_H = 240;
const int TEXT_SIZE = 2, LINE_H = 18, MARGIN = 4;
const int MAX_CANVAS_H = 3000;

M5Canvas canvas(&M5.Display);
String currentText = "Жду фото...";
int lastId = -1;
int textHeightPx = SCREEN_H;
float scrollY = 0, scrollTarget = 0;
bool autoScrollDown = false;
uint32_t lastPoll = 0;

void connectWiFi() {
  M5.Display.println("WiFi...");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) {
    delay(200); M5.Display.print(".");
  }
  M5.Display.println(WiFi.status() == WL_CONNECTED ? "\nOK" : "\nНет сети");
  delay(300);
}

void wrapText(const String &text, int colsPerLine, std::vector<String> &out) {
  int start = 0;
  while (start < (int)text.length()) {
    int nl = text.indexOf('\n', start);
    String para = (nl == -1) ? text.substring(start) : text.substring(start, nl);
    String cur = "";
    int i = 0;
    while (i < (int)para.length()) {
      int sp = para.indexOf(' ', i);
      String word = (sp == -1) ? para.substring(i) : para.substring(i, sp);
      if ((int)(cur.length() + word.length() + 1) > colsPerLine) {
        if (cur.length()) out.push_back(cur);
        cur = word;
      } else {
        if (cur.length()) cur += " ";
        cur += word;
      }
      if (sp == -1) break;
      i = sp + 1;
    }
    if (cur.length()) out.push_back(cur);
    if (nl == -1) break;
    start = nl + 1;
  }
  if (out.empty()) out.push_back("");
}

void rebuildCanvas() {
  int charW = 6 * TEXT_SIZE;
  int colsPerLine = (SCREEN_W - 2 * MARGIN) / charW;
  if (colsPerLine < 5) colsPerLine = 5;

  std::vector<String> lines;
  wrapText(currentText, colsPerLine, lines);

  textHeightPx = lines.size() * LINE_H + MARGIN * 2;
  if (textHeightPx < SCREEN_H) textHeightPx = SCREEN_H;
  if (textHeightPx > MAX_CANVAS_H) textHeightPx = MAX_CANVAS_H;

  canvas.deleteSprite();
  canvas.createSprite(SCREEN_W, textHeightPx);
  canvas.fillSprite(BLACK);
  canvas.setTextColor(WHITE, BLACK);
  canvas.setTextSize(TEXT_SIZE);

  int y = MARGIN;
  for (auto &l : lines) {
    if (y > textHeightPx - LINE_H) break;
    canvas.setCursor(MARGIN, y);
    canvas.print(l);
    y += LINE_H;
  }
  scrollY = 0;
  scrollTarget = 0;
}

void pollServer() {
  if (WiFi.status() != WL_CONNECTED) return;
  WiFiClientSecure client;
  client.setInsecure(); // без проверки сертификата, для простоты
  HTTPClient http;
  http.setConnectTimeout(4000);
  http.begin(client, SERVER_URL);
  int code = http.GET();
  if (code == 200) {
    String payload = http.getString();
    StaticJsonDocument<4096> doc;
    if (!deserializeJson(doc, payload)) {
      int id = doc["id"] | -1;
      if (id != lastId) {
        lastId = id;
        currentText = String((const char*)(doc["text"] | ""));
        rebuildCanvas();
      }
    }
  }
  http.end();
}

void renderScreen() {
  int maxY = textHeightPx - SCREEN_H;
  if (maxY < 0) maxY = 0;
  if (scrollY < 0) scrollY = 0;
  if (scrollY > maxY) scrollY = maxY;
  canvas.pushSprite(&M5.Display, 0, -(int)scrollY);
}

void quickShutdown() {
  M5.Display.fillScreen(BLACK);
  M5.Display.setCursor(10, 110);
  M5.Display.print("Выключение...");
  delay(250);
  M5.Power.powerOff();
}

void setup() {
  auto cfg = M5.config();
  M5.begin(cfg);
  M5.Display.setRotation(0);
  M5.Display.setTextSize(2);
  M5.Display.fillScreen(BLACK);
  M5.Display.println("Запуск...");

  connectWiFi();
  rebuildCanvas();
  pollServer();
}

void loop() {
  M5.update();

  if (M5.BtnB.pressedFor(600)) quickShutdown();

  if (M5.BtnA.wasClicked()) scrollTarget += (SCREEN_H - LINE_H);
