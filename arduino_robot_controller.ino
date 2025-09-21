// --- Motor Driver Pins ---
int in1 = 5, in2 = 6, enA = 9;   // Left motor
int in3 = 7, in4 = 8, enB = 10;  // Right motor

int baseSpeed = 200;        // max speed (0–255)
float speedFactor = 0.5;    // 50% of base speed
int currentSpeed;           // calculated speed

char cmd = 'S';             // Default state = Stopped

void setup() {
  pinMode(in1, OUTPUT); pinMode(in2, OUTPUT);
  pinMode(in3, OUTPUT); pinMode(in4, OUTPUT);
  pinMode(enA, OUTPUT); pinMode(enB, OUTPUT);

  currentSpeed = baseSpeed * speedFactor;

  Serial1.begin(9600);  // HC-05 on Serial1 (Mega)
  Serial.begin(9600);   // Debug via USB
  Serial.println("Waiting for Bluetooth commands (F, B, L, R)...");
}

void loop() {
  // Read new command from Bluetooth if available
  if (Serial1.available()) {
    cmd = Serial1.read();
    Serial.print("Received: ");
    Serial.println(cmd);
  }

  // Execute the last valid command continuously
  handleCommand(cmd);
}

void handleCommand(char c) {
  switch (c) {
    case 'F': forward(); break;
    case 'B': backward(); break;
    case 'L': rotateLeft(); break;
    case 'R': rotateRight(); break;
    default: stopMotors(); break; // invalid command = stop
  }
}

// --- Motor Functions ---
void forward() {
  digitalWrite(in1, HIGH); digitalWrite(in2, LOW);
  digitalWrite(in3, HIGH); digitalWrite(in4, LOW);
  analogWrite(enA, currentSpeed); analogWrite(enB, currentSpeed);
}
void backward() {
  digitalWrite(in1, LOW); digitalWrite(in2, HIGH);
  digitalWrite(in3, LOW); digitalWrite(in4, HIGH);
  analogWrite(enA, currentSpeed); analogWrite(enB, currentSpeed);
}
void rotateLeft() {
  digitalWrite(in1, LOW); digitalWrite(in2, HIGH);
  digitalWrite(in3, HIGH); digitalWrite(in4, LOW);
  analogWrite(enA, currentSpeed); analogWrite(enB, currentSpeed);
}
void rotateRight() {
  digitalWrite(in1, HIGH); digitalWrite(in2, LOW);
  digitalWrite(in3, LOW); digitalWrite(in4, HIGH);
  analogWrite(enA, currentSpeed); analogWrite(enB, currentSpeed);
}
void stopMotors() {
  digitalWrite(in1, LOW); digitalWrite(in2, LOW);
  digitalWrite(in3, LOW); digitalWrite(in4, LOW);
  analogWrite(enA, 0); analogWrite(enB, 0);
}