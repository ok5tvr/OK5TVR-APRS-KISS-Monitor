#!/usr/bin/env python3
"""Actual KISS C demodulator: short AX.25 U/S frames must reach the USB host."""
from pathlib import Path
import sys
helper=Path(__file__).with_name('test_tnc.py')
exec(compile(helper.read_text().split('ok = True')[0],str(helper),'exec'))
from ax25 import addr,crc16

def frame(control):
    raw=addr('OK5TVR-8')+addr('OK1ABC-7',last=True)+bytes([control])
    return raw+crc16(raw).to_bytes(2,'little')

failed=0
for mode in ('std','raw'):
    for name,control in [('SABM',0x3f),('UA',0x73),('RR',0x31),('RNR',0x35),('REJ',0x39),('DISC',0x53),('DM',0x1f)]:
        raw=frame(control)
        assert len(raw)==17
        got,_,_=run_tnc(channel(sine_wave(raw),mode,0,0,0,42))
        good=got==[raw[:-2]]
        print(('PASS' if good else 'FAIL'),mode,name,'17-byte RF frame ->',len(got),'USB frames')
        failed+=not good
    bad=bytearray(frame(0x3f));bad[-1]^=1
    got,_,_=run_tnc(channel(sine_wave(bytes(bad)),mode,0,0,0,42))
    assert not got,'Bad FCS must still be rejected'
    too_short=frame(0x3f)[:14];too_short+=crc16(too_short).to_bytes(2,'little')
    got,_,_=run_tnc(channel(sine_wave(too_short),mode,0,0,0,42))
    assert not got,'16-byte RF frame must still be rejected'
print('Short AX.25 failures:',failed)
sys.exit(1 if failed else 0)
