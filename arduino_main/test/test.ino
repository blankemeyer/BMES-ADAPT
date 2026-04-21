#define COMMAND_BUF_LEN 128

void setup()
{
  Serial.begin(9600);
  delay(3000);
  Serial.println("a");
}

void loop()
{
  static char CmdBuf[COMMAND_BUF_LEN];

  if (Serial.available() > 0)
    {
      size_t BytesRead = Serial.readBytesUntil('\n', CmdBuf, COMMAND_BUF_LEN - 1);
      CmdBuf[BytesRead] = 0;

      if (CmdBuf[0] == 'g')
        Serial.println("0,0");
    }
}
