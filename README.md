# jfet-analyzer

โปรแกรม CLI สำหรับ N-channel JFET ใช้วาดกราฟ ID–VGS หาจุดทำงาน Self-Bias
และตรวจคำตอบที่คำนวณเอง พร้อมเตือนเมื่อใส่ค่าผิดหรือสมการใช้ไม่ได้

งาน Lab 05 วิชา ENG29 2121

## ติดตั้ง

ใช้ Python 3 และ matplotlib (ทดสอบด้วย Python 3.12.10 และ matplotlib 3.11.0)

```
python -m pip install matplotlib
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

## ความหมายของ Status

| Status | ความหมาย |
|---|---|
| OK | สมการใช้ได้ |
| CUTOFF | VGS ≤ VP กระแสเป็นศูนย์ |
| WARNING | VDS ต่ำเกินไป แสดงตัวเลขให้ดู แต่ห้ามใช้เป็นจุดทำงาน |
| ERROR | ใส่ค่าผิด โปรแกรมหยุดและบอกช่องที่ผิด |

## ทดสอบ

```
python src/test_acceptance.py
```

## ข้อจำกัด

- ใช้ได้กับ N-channel JFET แบบ DC ในบริเวณ Saturation เท่านั้น
- ใช้แบบจำลอง Shockley แบบอุดมคติ ไม่คิดอุณหภูมิและความแตกต่างของอุปกรณ์จริง
- กราฟใน `outputs/` ถูกเขียนทับทุกครั้งที่รัน

## เอกสาร

- [docs/ideas.md](docs/ideas.md): ไอเดียและ AI Review
- [docs/design.md](docs/design.md): Requirements, หน่วย และ Data Flow
- [docs/validation.md](docs/validation.md): ผลตรวจ J1–J6
- [docs/hand-calculation.md](docs/hand-calculation.md): ค่าอ้างอิง
- [docs/worked-j3-j4.md](docs/worked-j3-j4.md): วิธีทำ J3 และ J4

## การใช้ AI

ใช้ Claude Code ช่วยรีวิวไอเดีย ร่างเอกสารออกแบบ เขียนโค้ด ค่าอ้างอิง และ README นี้
เจ้าของงานเป็นผู้เลือกขอบเขต อนุมัติแบบ และรันตรวจผล J1–J6
