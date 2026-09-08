from RPLCD.i2c import CharLCD
import time

lcd = CharLCD(
    i2c_expander='PCF8574',
    address=0x27,
    port=1,
    cols=16,
    rows=2
)

lcd.clear()

lcd.write_string("Hola mundo")
lcd.cursor_pos = (1,0)
lcd.write_string("LCD funcionando")

time.sleep(10)

lcd.clear()
lcd.close()