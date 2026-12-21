# Lab 06: FET Bias & Q-Point Analyzer

AI (Claude Code) เขียนโค้ด การคำนวณ และร่างเอกสารนี้ เจ้าของงานเลือก Web UI แบบฟอร์มกดคำนวณ
ผลในหน้านี้ AI รันเมื่อ 2026-12-22 เจ้าของงานยังไม่ได้รันตรวจเอง

หน่วยที่ใช้: V, kΩ, mA และ K เป็น mA/V²

## แบบจำลอง

| ชนิด | สมการ | เงื่อนไข Saturation |
|---|---|---|
| JFET, d-MOSFET | ID = IDSS(1 − VGS/VP)² | VDS ≥ VGS − VP |
| e-MOSFET | ID = K(VGS − VT)² | VDS ≥ VGS − VT |

| ไบอัส | เส้นไบอัส |
|---|---|
| Fixed | VGS = VGG (Source ต่อกราวด์) |
| Self | VGS = −ID × RS |
| Voltage Divider | VGS = VG − ID × RS, VG = VDD × R2/(R1 + R2) |
| Drain Feedback | VGS = VD = VDD − ID × RD (Source ต่อกราวด์) |

Drain load line: VDS = VDD − ID(RD + RS)

ไม่มีช่อง RG เพราะ IG ≈ 0 จึงไม่มีแรงดันตกคร่อม RG และไม่เปลี่ยนจุด Q ใน DC

### Status

| Status | ความหมาย |
|---|---|
| OK | อยู่ใน Saturation และสมการใช้ได้ |
| CUTOFF | VGS ไม่เกิน VP หรือ VT จึง ID = 0 |
| WARNING | ไม่อยู่ใน Saturation หรือ Gate ของ JFET เป็น Forward bias ห้ามใช้เลขเป็นจุดทำงาน |
| ERROR | Input ผิด ไม่แสดงผลคำนวณ |

## 1. Coverage

ทุกกรณีได้ Status OK กดชื่อเพื่อดูภาพหน้าเว็บ

| Case | วงจร | Input | ID (mA) | VGS (V) | VDS (V) | VG / VS / VD (V) |
|---|---|---|---|---|---|---|
| [EE01](lab06/EE01.png) | JFET Fixed | VDD=15, VGG=−2, RD=2, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 11.0000 | −2 / 0 / 11 |
| [EE02](lab06/EE02.png) | JFET Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 9.0000 | 0 / 2 / 11 |
| [EE03](lab06/EE03.png) | JFET Divider | VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100 | 4.1270 | −1.1270 | 6.7460 | 3 / 4.127 / 10.873 |
| [EE04](lab06/EE04.png) | d-MOSFET Fixed | VDD=15, VGG=+1, RD=0.5, IDSS=8, VP=−4 | 12.5000 | 1.0000 | 8.7500 | 1 / 0 / 8.75 |
| [EE05](lab06/EE05.png) | d-MOSFET Self | VDD=15, RD=0.5, RS=1, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 12.0000 | 0 / 2 / 14 |
| [EE06](lab06/EE06.png) | d-MOSFET Divider | VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=−4, R1=400, R2=100 | 11.2660 | 0.7468 | 7.1138 | 3 / 2.253 / 9.367 |
| [EE07](lab06/EE07.png) | e-MOSFET Fixed | VDD=15, VGG=+4, RD=2, K=1, VT=2 | 4.0000 | 4.0000 | 7.0000 | 4 / 0 / 7 |
| [EE08](lab06/EE08.png) | e-MOSFET Divider | VDD=15, RD=2, RS=0.5, K=0.5, VT=2, R1=200, R2=100 | 2.0000 | 4.0000 | 10.0000 | 5 / 1 / 11 |
| [EE09](lab06/EE09.png) | e-MOSFET Feedback | VDD=12, RD=2, K=1, VT=2 | 4.0000 | 4.0000 | 4.0000 | 4 / 0 / 4 |

เหตุผลที่เลือกค่าเอง

- EE01 ใช้ JFET, VDD และ RD ของ EE02 และตั้ง VGG = −2 V ให้เท่ากับ VGSQ ของ EE02 จึงได้ ID เท่ากันและเทียบสองวงจรได้ VDS ต่างกันเพราะ EE01 ไม่มี RS
- EE05 ใช้ d-MOSFET, VDD และ RD ของ EE04 และใช้ RS = 1 kΩ ของ EE02 จึงเห็นอุปกรณ์เดิมย้ายจาก VGS บวกไปเป็นลบ

## 2. Equation Consistency

### JFET: EE03

- VG = 15 × 100/500 = 3 V และ VGS = 3 − ID
- ID = 8(1 + (3 − ID)/4)² = 0.5(7 − ID)²
- ID² − 16ID + 49 = 0 ได้ ID = 8 ± √15 = 4.127 หรือ 11.873 mA
- ID = 11.873 ให้ VGS = −8.873 V ต่ำกว่า VP จึงตัดทิ้ง
- ID = 4.127 mA, VGS = −1.127 V, VDS = 15 − 2 × 4.127 = 6.746 V
- 6.746 ≥ −1.127 + 4 = 2.873 ผ่าน

### d-MOSFET: EE04

- VGS = +1 V
- ID = 8(1 + 1/4)² = 12.5 mA
- VDS = 15 − 12.5 × 0.5 = 8.75 V
- 8.75 ≥ 1 + 4 = 5 ผ่าน

### e-MOSFET: EE09

- VGS = VDS = 12 − 2ID และให้ x = VGS − 2 จึงได้ ID = x²
- 2x² + x − 10 = 0 ได้ x = 2 หรือ −2.5
- x = −2.5 ให้ VGS = −0.5 V ต่ำกว่า VT จึงตัดทิ้ง
- ID = 4 mA, VGS = VDS = 4 V
- 4 ≥ 4 − 2 = 2 ผ่าน

ทั้งสามตัวอย่างตรงกับตารางข้างบน

## 3. Graphical Q-point

ทุกภาพมีกราฟสองรูป กราฟแรกคือ Transfer curve ตัดเส้นไบอัสที่ (VGSQ, IDQ)
กราฟที่สองคือ Drain load line ที่มี (VDSQ, IDQ) อยู่บนเส้น

![EE09](lab06/EE09.png)

## 4. Sensitivity

| กรณี | เปลี่ยน | ID (mA) | VGS (V) | VDS (V) | เหตุผล |
|---|---|---|---|---|---|
| EE02 | RS 1 → 2 kΩ | 2 → 1.2192 | −2 → −2.4384 | 9 → 10.1231 | เส้นไบอัสชันน้อยลง จึงตัด Transfer curve ที่กระแสต่ำกว่า |
| EE07 | VGG 4 → 3 V | 4 → 1 | 4 → 3 | 7 → 13 | VGS − VT ลดจาก 2 เป็น 1 V กระแสจึงเหลือ 1/4 |
| EE09 | VT 2 → 3 V | 4 → 3.5570 | 4 → 4.8860 | 4 → 4.8860 | กระแสลด ทำให้ VD สูงขึ้นและดัน VGS ขึ้นชดเชยบางส่วน |

![RS 1 เป็น 2 kΩ](lab06/sensitivity-rs.png)

## 5. Model Limits

| กรณี | Input | ผล | เหตุผล |
|---|---|---|---|
| [Cutoff](lab06/cutoff.png) | EE07, VGG = 1.5 V | ID = 0, VDS = 15 V, CUTOFF | VGS ต่ำกว่า VT = 2 V |
| [ไม่อยู่ใน Saturation](lab06/warning.png) | EE02, VDD = 6 V | คำนวณได้ VDS = 0 V, WARNING | 0 < VGS − VP = 2 V ต้องใช้ VDD อย่างน้อย 8 V |
| Gate Forward bias | EE01, VGG = 0.5 V, RD = 0.5 kΩ | WARNING | VGS บวกทำให้ IG ≈ 0 ใช้กับ JFET ไม่ได้ |
| [Input ผิด](lab06/error.png) | EE02, VP = +4 V | ERROR ไม่แสดงผล | N-channel JFET ต้องมี VP ติดลบ |

![WARNING](lab06/warning.png)

## คำถามสรุปการเรียนรู้

> ร่างโดย AI เจ้าของงานต้องตรวจและปรับเป็นคำของตัวเองก่อนส่ง

1. **จุดตัด Transfer กับ Bias Line ให้อะไร?** ให้ VGSQ และ IDQ ซึ่งเป็นค่าเดียวที่ทำให้สมการอุปกรณ์และสมการวงจรเป็นจริงพร้อมกัน จากนั้นนำ IDQ ไปหา VDSQ บน Drain load line
2. **ทำไม e-MOSFET ต้องพิจารณา VT และไบอัสต่างจาก JFET?** e-MOSFET ไม่มีช่องนำกระแสที่ VGS = 0 ต้องให้ VGS เกิน VT ก่อน ส่วน JFET นำกระแสที่ VGS = 0 และใช้ VGS ลบเพื่อลดกระแส ดังนั้น Self-Bias ที่ให้ VGS ≤ 0 จึงเปิด e-MOSFET ไม่ได้
3. **RS ส่งผลอย่างไร?** ความชันของเส้นไบอัสคือ −1/RS เมื่อ RS เพิ่ม เส้นราบลง จุด Q เลื่อนไปที่ ID ต่ำลงและ VGS ลดลง ใน EE02 RS จาก 1 เป็น 2 kΩ ทำให้ ID ลดจาก 2 เป็น 1.219 mA
4. **Feedback Bias ต่างจาก Self-Bias อย่างไร?** Self-Bias ใช้แรงดันคร่อม RS ทำให้ VGS = −ID × RS จึงไม่เป็นบวก Feedback Bias ดึงแรงดันจาก Drain ทำให้ VGS = VDD − ID × RD จึงเป็นบวกและเปิด e-MOSFET ได้ ทั้งสองแบบลด VGS เมื่อ ID เพิ่ม
5. **ทำไมค่า Q จากสมการอาจใช้ไม่ได้จริง?** สมการนี้ใช้ได้เฉพาะ Saturation และอาจให้รากที่อุปกรณ์ไม่นำกระแส จึงต้องตรวจรากและ VDS ด้วย ตัวอย่างคือ EE02 ที่ VDD = 6 V ได้ ID = 2 mA แต่ VDS = 0 V จึงใช้ไม่ได้

## ตรวจซ้ำ

```
python -m unittest discover -s src
```

เทสต์เทียบทั้ง 9 กรณีกับค่าคิดมือ แทนผลกลับในสมการทุกข้อ และเทียบ EE02 กับ EE08 กับตัวแก้สมการของ Lab 05 ซึ่งเป็นโค้ดคนละชุด

## ข้อจำกัด

- ไม่คำนวณกระแสใน Ohmic/Triode region โปรแกรมเตือนแทน
- ไม่คิด channel-length modulation, อุณหภูมิ และกระแส Gate
- Fixed Bias และ Drain Feedback ในโปรแกรมนี้ต่อ Source ลงกราวด์ จึงไม่มี RS
