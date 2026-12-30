# คู่มือใช้งาน `quest` แบบสั้น (Step-by-Step)

> 🇬🇧 [Read English Version](./USAGE.md)

## 1. ติดตั้ง Plugin และ Dependency

```bash
# Google Antigravity (Global)
./install.sh

# Google Antigravity (เฉพาะโปรเจกต์)
./install.sh --workspace

# Claude Code (Global skills)
./install.sh --claude

# ติดตั้ง PyYAML สำหรับตัวตรวจสอบ (verify_quest.py)
python3 -m pip install -r requirements.txt
```

> อย่าลืมเพิ่ม `.quest/` ลงใน `.gitignore` ของโปรเจกต์เป้าหมาย (หรือใส่ `.quest/runs/` หากต้องการ commit `.quest/*.yaml`)

## 2. สร้าง Workflow Template (`/quest-new`)

AI จะช่วยถาม-ตอบสั้น ๆ (พร้อมค่าแนะนำให้เลือก/ปรับได้เร็ว) เพื่อออกแบบ flow ตั้งแต่ขั้นตอนหลัก, จุดรอคนอนุมัติ (`HOLD`), ระดับความเข้มข้น (`lv1`–`lv3`), และลูปย้อนกลับ (`back:`) ก่อนสร้าง `.quest/<name>.yaml` พร้อม validate และวาด Mermaid flowchart ให้ดูอัตโนมัติ:

```text
/quest-new feature-delivery
```

*(ถ้าพิมพ์รายละเอียดมาครบแล้ว หรือบอกให้ร่างเลย AI จะข้ามช่วงถาม-ตอบและสร้างไฟล์ให้ทันที หรือคัดลอกไฟล์เริ่มต้นจาก `templates/feature-delivery.yaml` / `templates/bugfix.yaml` มาวางใน `.quest/` ก็ได้)*

## 3. ตรวจสอบ Template (`/quest-verify`) *(ใช้เมื่อแก้ไฟล์ YAML เอง)*

เช็กโครงสร้าง flow และวาด Mermaid diagram โดยไม่แก้ไขไฟล์:

```text
/quest-verify
/quest-verify feature-delivery
```

## 4. เริ่มรันงาน (`/quest-run`)

ระบบจะสร้างรหัสงานเรียงลำดับ (`Q001`, `Q002`, ...) และเก็บ state/log ไว้ใน `.quest/runs/YYYY-MM-DD_Q###_<slug>/`:

- **แบบไม่ต้องพิมพ์อะไรเลย (Interactive Picker):** กดเรียก `/quest-run` เปล่า ๆ ระบบจะสแกนงานที่ค้าง (`hold`/`running`) และไฟล์ `.quest/*.yaml` แล้วเด้งหน้าต่างตัวเลือกขึ้นมาให้กดเลือกได้เลย (ไม่ต้องพิมพ์ชื่อ slug หรือ level เอง):
  ```text
  /quest-run
  ```
- **เริ่มงานใหม่ (ระบุตรง ๆ):**
  ```text
  /quest-run start feature-delivery lv2 user-auth
  ```
- **ทำต่อหลังติด `HOLD` หรือค้างกลางทาง** (ระบบจะไล่จาก step 1 และข้าม step ที่ผ่านแล้วให้อัตโนมัติ):
  ```text
  /quest-run resume Q001 อนุมัติแผนแล้ว ลุยต่อได้เลย
  ```
- **รันทีละ 1 ขั้นตอนแล้วหยุด:**
  ```text
  /quest-run next Q001
  ```

> หากติดเงื่อนไข ต้องการการตัดสินใจ หรือเกินจำนวนรอบ (`max_visits`) ระบบจะหยุดที่ **`HOLD`** พร้อมสรุป **Decision Card** ให้คุณเลือกแนวทางต่อ

## 5. ดูสถานะและประวัติการทำงาน (`/quest-log`)

- **ดูรายการงานทั้งหมด** (จัดกลุ่ม `hold` → `running` → `done`):
  ```text
  /quest-log
  ```
- **เจาะดูรายละเอียดงาน** (Run Path, สิ่งที่ลองแล้วและพัง `TRIED`, ไอเดียที่พักไว้ `Parked`, และ `evidence/`):
  ```text
  /quest-log Q001
  ```

## 6. ถอดบทเรียนและปรับปรุง Flow (`/quest-retro`)

เมื่อจบงาน (หรือทำไปหลายรอบ) ให้ AI วิเคราะห์ `trace.md` แล้วเสนอแก้ `.quest/*.yaml`, `AGENTS.md`, หรือ skills (ระบบจะรอให้คุณอนุมัติก่อนแก้ไขเสมอ):

```text
/quest-retro Q001
```
