# Validation

ค่า Expected มาจาก [hand-calculation.md](hand-calculation.md) ซึ่ง AI เป็นผู้เขียน
คอลัมน์ "AI รัน" คือผลที่ AI รันบนเครื่องนี้เมื่อ 2026-12-14
คอลัมน์ "ฉันรัน" คือผลที่ฉันรันเองใน Terminal เมื่อ 2026-12-14 โดย AI คัดลอกผลมากรอกให้

| Case | Input | Expected | AI รัน | ฉันรัน (Observed) | PASS/FAIL |
|---|---|---|---|---|---|
| J1 | IDSS = 8 mA, VP = −4 V, VGS = 0 V | ID = 8 mA, OK | 8.0000 mA, OK | 8.0000 mA, OK | PASS |
| J2 | ค่าเดิม, VGS = −4 V | ID = 0 mA, CUTOFF | 0.0000 mA, CUTOFF | 0.0000 mA, CUTOFF | PASS |
| J3 | ค่าเดิม, VGS = −2 V | ID = 2 mA, OK | 2.0000 mA, OK | 2.0000 mA, OK | PASS |
| J3 เปลี่ยน IDSS | IDSS = 10 mA, VP = −4 V, VGS = −2 V | ID = 2.5 mA, OK | 2.5000 mA, OK | 2.5000 mA, OK | PASS |
| J4 | VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V | IDQ = 2 mA, VGSQ = −2 V, VDSQ = 9 V, OK | 2.0000 mA, −2.0000 V, 9.0000 V, OK | 2.0000 mA, −2.0000 V, 9.0000 V, OK | PASS |
| J5 | เหมือน J4 แต่ VDD = 6 V | IDQ = 2 mA, VGSQ = −2 V, VDSQ = 0 V, WARNING | 2.0000 mA, −2.0000 V, 0.0000 V, WARNING และบอกให้ใช้ VDD อย่างน้อย 8 V | 2.0000 mA, −2.0000 V, 0.0000 V, WARNING, VDD อย่างน้อย 8 V | PASS |
| J6a | IDSS = 8 mA, VP = +4 V | ERROR ที่ VP | ERROR: VP must be less than 0 V | ERROR: VP must be less than 0 V (got 4) | PASS |
| J6b | IDSS = 8 mA, VP = −4 V, VGS = +1 V | ERROR ที่ VGS | ERROR: VGS must be 0 V or less | ERROR: VGS must be 0 V or less (got 1) | PASS |

### ส่วนเสริม

| Case | Input | Expected | AI รัน | ฉันรัน (Observed) | PASS/FAIL |
|---|---|---|---|---|---|
| A1 | ค่า J4 | gm = 2 mS, Av = −4 และ −1.333 | 2.0000 mS, −4.0000, −1.3333 | 2.0000 mS, −4.0000, −1.3333 | PASS |
| A2 | ค่า J5 | ไม่คำนวณ AC, WARNING | WARNING: gain not calculated | WARNING: gain not calculated, VDD อย่างน้อย 8 V | PASS |
| M1 | VDD = 12 V, R1 = R2 = 1000 kΩ, RD = 2 kΩ, RS = 1 kΩ, K = 0.5 mA/V², VTH = 2 V | IDQ = 2 mA, VGSQ = 4 V, VDSQ = 6 V, OK | 2.0000 mA, 4.0000 V, 6.0000 V, OK | 2.0000 mA, 4.0000 V, 6.0000 V, OK | PASS |
| W1 | เปิด Web UI ด้วยค่า J4 แล้วเปลี่ยน VP เป็น 4 | ผลเหมือน J4 แล้วขึ้น ERROR โดยไม่มีผลคำนวณ | ตรงตาม Expected | หน้า J4 เปิดได้ (HTTP 200) และ VP = 4 ขึ้น ERROR (HTTP 400) | PASS |

### เทียบกับ SPICE

AI รัน [spice/check.cir](../spice/check.cir) ด้วย ngspice 47 เมื่อ 2026-12-14 ฉันยังไม่ได้รันเอง
ngspice แก้วงจรด้วยโค้ดของตัวเอง ไม่ได้ใช้ฟังก์ชันของโปรแกรมนี้

| Case | โปรแกรม | ngspice | ผล |
|---|---|---|---|
| J3 | ID = 2.0000 mA | 2.0000 mA | ตรง |
| J4 | 2.0000 mA, −2.0000 V, 9.0000 V | 2.0000 mA, −2.0000 V, 9.0000 V | ตรง |
| M1 | 2.0000 mA, 4.0000 V, 6.0000 V | 2.0000 mA, 4.0000 V, 6.0000 V | ตรง |
| J5 | 2.0000 mA, −2.0000 V, 0.0000 V, WARNING | 1.6943 mA, −1.6943 V, 0.9172 V | ต่างกันตามที่ WARNING เตือน |

J5 ต่างกันเพราะ VDS = 0.9172 V ต่ำกว่า VGS − VP = 2.3057 V JFET จึงอยู่ใน Ohmic Region
ซึ่ง ngspice ใช้ ID = (IDSS / VP²) × VDS × [2(VGS − VP) − VDS] แทนสมการ Shockley

ตรวจด้วยมือ (AI คำนวณ) โดยแทน VGS = −ID และ VDS = 6 − 3ID

- ID = 0.5 × (6 − 3ID) × [2(4 − ID) − (6 − 3ID)]
- 1.5ID² + ID − 6 = 0
- ID = (−1 + √37) / 3 = 1.6943 mA ตรงกับ ngspice

## คำสั่งที่ใช้

รันจากโฟลเดอร์ `jfet-analyzer`

| Case | คำสั่ง |
|---|---|
| J1 | `python src/main.py transfer --idss 8 --vp -4 --vgs 0` |
| J2 | `python src/main.py transfer --idss 8 --vp -4 --vgs -4` |
| J3 | `python src/main.py transfer --idss 8 --vp -4 --vgs -2` |
| J3 เปลี่ยน IDSS | `python src/main.py transfer --idss 10 --vp -4 --vgs -2` |
| J4 | `python src/main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4` |
| J5 | `python src/main.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4` |
| J6a | `python src/main.py transfer --idss 8 --vp 4` |
| J6b | `python src/main.py transfer --idss 8 --vp -4 --vgs 1` |
| A1 | `python src/main.py ac --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4` |
| A2 | `python src/main.py ac --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4` |
| M1 | `python src/main.py mosfet --vdd 12 --r1 1000 --r2 1000 --rd 2 --rs 1 --k 0.5 --vth 2` |
| W1 | `python src/web.py` แล้วเปิด http://127.0.0.1:5055 |
| เทียบกับ SPICE | `ngspice -b spice/check.cir` |
| ทดสอบอัตโนมัติทั้งหมด | `python -m unittest discover -s src` |

## วิธีทำของฉัน

ใช้ [worked-j3-j4.md](worked-j3-j4.md) ซึ่ง AI เป็นผู้เขียน เป็นแนวทาง

![วิธีทำ J3 และ J4 ที่ฉันเขียน](handwritten-j3-j4.png)

| Case | ผลที่ฉันเขียน | โปรแกรม | ผล |
|---|---|---|---|
| J3 | ID = 2 mA | 2.0000 mA | ตรง |
| J4 | IDQ = 2 mA, VGSQ = −2 V, VDSQ = 9 V | 2.0000 mA, −2.0000 V, 9.0000 V | ตรง |

เลือกคำตอบ ID = 2 mA เพราะ VGS = −2 V อยู่ในช่วง ส่วน ID = 8 mA ให้ VGS = −8 V ซึ่งไม่อยู่ในช่วง
