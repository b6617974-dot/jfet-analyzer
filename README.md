# jfet-analyzer

## Lab 06: FET Bias & Q-Point Analyzer

เว็บสำหรับหาจุดทำงาน DC ของ N-channel JFET, d-MOSFET และ e-MOSFET ครบ 9 วงจร (EE01–EE09)
แสดง Q-point, แรงดันที่ G/S/D, Transfer curve กับเส้นไบอัส, DC drain load line, ที่มาของสมการ และเทียบผลก่อนกับหลังเปลี่ยนค่า

| FET | Fixed Bias | Self-Bias | Voltage Divider | Drain Feedback |
|---|---|---|---|---|
| JFET | EE01 | EE02 | EE03 | – |
| d-MOSFET | EE04 | EE05 | EE06 | – |
| e-MOSFET | EE07 | – | EE08 | EE09 |

เปิดออนไลน์: https://fet-analyzer-lab06.vercel.app

วิธีเปิดในเครื่อง ใช้ branch `lab06` และรันจากโฟลเดอร์ `jfet-analyzer`

```
python -m pip install matplotlib flask
python src/web.py
```

แล้วเปิด http://127.0.0.1:5055 เลือกวงจรจากตาราง แก้ค่า แล้วกด "คำนวณ" กด Ctrl+C ใน Terminal เพื่อปิด

ค่าอ้างอิง หลักฐานการตรวจ และคำตอบท้ายใบงานอยู่ใน [docs/lab06.md](docs/lab06.md)

![EE02](docs/lab06/EE02.png)

## Lab 05

โปรแกรมสำหรับ N-channel JFET มีทั้ง CLI และ Web UI ใช้วาดกราฟ ID–VGS หาจุดทำงาน Self-Bias
และตรวจคำตอบที่คำนวณเอง พร้อมเตือนเมื่อใส่ค่าผิดหรือสมการใช้ไม่ได้
มีส่วนเสริม AC analysis และ MOSFET Voltage-Divider Bias

งาน Lab 05 วิชา ENG29 2121

## ติดตั้ง

ใช้ Python 3 และ matplotlib ส่วน Flask ใช้เฉพาะ Web UI
(ทดสอบด้วย Python 3.12.10, matplotlib 3.11.0 และ Flask 3.1.3)

```
python -m pip install matplotlib flask
```

## วิธีใช้

รันจากโฟลเดอร์ `jfet-analyzer` ใช้หน่วย mA, kΩ และ V

### กราฟ Transfer

```
python src/main.py transfer --idss 8 --vp -4 --vgs -2
```

`--vgs` ใส่หรือไม่ใส่ก็ได้ ผลที่ได้:

```
VGS (V)    ID (mA)
 -4.000     0.0000
 -3.000     0.5000
 -2.000     2.0000
 -1.000     4.5000
  0.000     8.0000

At VGS = -2 V: ID = 2.0000 mA  [OK]
```

![Transfer curve](outputs/transfer_curve.png)

### จุดทำงาน Self-Bias

```
python src/main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

```
Status: OK
IDQ  = 2.0000 mA
VGSQ = -2.0000 V
VDSQ = 9.0000 V

Rejected root: ID = 8.0000 mA gives VGS = -8.0000 V, below VP = -4 V (cutoff).
```

![Self-bias](outputs/self_bias.png)

### ตรวจคำตอบที่คำนวณเอง

เพิ่ม `--my-id`, `--my-vgs` หรือ `--my-vds` ต่อท้ายคำสั่ง `bias`

```
python src/main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4 --my-id 2 --my-vds 9
```

โปรแกรมตอบ `MATCH` เมื่อต่างไม่เกิน 1%

### Web UI

```
python src/web.py
```

แล้วเปิด http://127.0.0.1:5055/jfet หรือ http://127.0.0.1:5055/mosfet กด Ctrl+C เพื่อปิด หน้านี้เปิดได้เฉพาะในเครื่องตัวเอง

### AC analysis

```
python src/main.py ac --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

```
DC status: OK
gm = 2.0000 mS
Av with CS    = -4.0000
Av without CS = -1.3333
```

### MOSFET

```
python src/main.py mosfet --vdd 12 --r1 1000 --r2 1000 --rd 2 --rs 1 --k 0.5 --vth 2
```

```
Status: OK
VG   = 6.0000 V
IDQ  = 2.0000 mA
VGSQ = 4.0000 V
VDSQ = 6.0000 V
```

![MOSFET bias](outputs/mosfet_bias.png)

## ความหมายของ Status

| Status | ความหมาย |
|---|---|
| OK | สมการใช้ได้ |
| CUTOFF | VGS ≤ VP (JFET) หรือ VG ≤ VTH (MOSFET) กระแสเป็นศูนย์ |
| WARNING | VDS ต่ำเกินไป แสดงตัวเลขให้ดู แต่ห้ามใช้เป็นจุดทำงาน |
| ERROR | ใส่ค่าผิด โปรแกรมหยุดและบอกช่องที่ผิด |

## ทดสอบ

```
python -m unittest discover -s src
```

ถ้าไม่มี Flask การทดสอบ Web UI จะถูกข้าม ส่วนอื่นยังทดสอบได้

### เทียบกับ SPICE (ไม่บังคับ)

ต้องมี [ngspice](https://ngspice.sourceforge.io/) ในเครื่อง ไฟล์นี้ใช้ค่าคงที่ของ J3, J4, J5 และ M1

```
ngspice -b spice/check.cir
```

ผลเทียบอยู่ใน [docs/validation.md](docs/validation.md)

## ข้อจำกัด

- ใช้ได้กับ N-channel JFET, d-MOSFET และ e-MOSFET ในบริเวณ Saturation เท่านั้น
- AC analysis ไม่คิด ro โหลดภายนอก และผลของความถี่
- ใช้แบบจำลองแบบอุดมคติ ไม่คิดอุณหภูมิและความแตกต่างของอุปกรณ์จริง
- กราฟใน `outputs/` ถูกเขียนทับทุกครั้งที่รัน

## เอกสาร

- [docs/lab06.md](docs/lab06.md): Lab 06 ค่าอ้างอิงและผลตรวจ EE01–EE09
- [docs/ideas.md](docs/ideas.md): ไอเดียและ AI Review
- [docs/design.md](docs/design.md): Requirements, หน่วย และ Data Flow
- [docs/validation.md](docs/validation.md): ผลตรวจ J1–J6 และส่วนเสริม
- [docs/hand-calculation.md](docs/hand-calculation.md): ค่าอ้างอิง
- [docs/worked-j3-j4.md](docs/worked-j3-j4.md): วิธีทำ J3 และ J4

## การใช้ AI

ใช้  Claude Code ช่วยรีวิวไอเดีย ร่างเอกสารออกแบบ เขียนโค้ด ค่าอ้างอิง และ README นี้
เจ้าของงานเป็นผู้เลือกขอบเขต อนุมัติแบบ และรันตรวจผล J1–J6
