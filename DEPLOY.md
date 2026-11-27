# ขึ้นเว็บออนไลน์ฟรี (Streamlit Community Cloud)

1. สร้าง repository ใน GitHub แล้วอัปโหลด **ทั้งโฟลเดอร์ `dashboard`** (มีไฟล์ข้อมูล ~16 MB ไม่เกินขีดจำกัด 100 MB ต่อไฟล์ของ GitHub)
2. เข้า https://share.streamlit.io > New app > เลือก repo
3. Main file path: `app.py` (ถ้าอัปโหลดทั้ง zip ให้ใส่ `dashboard/app.py`)
4. Python version: 3.11 หรือ 3.12 (Advanced settings)
5. กด Deploy รอ 2-5 นาที

## ถ้ามีปัญหา
| อาการ | แก้ |
|---|---|
| `ModuleNotFoundError` | ตรวจว่า `requirements.txt` อยู่ในโฟลเดอร์เดียวกับ `app.py` |
| `ไม่พบไฟล์ข้อมูล ...` | ตรวจว่าอัปโหลดโฟลเดอร์ `data/` ครบ 20 ไฟล์ (ไฟล์ .csv.gz ต้องไม่ถูกแตก) |
| ภาษาไทยในกราฟ PDF เป็นกล่อง | ต้องมีโฟลเดอร์ `fonts/` (Loma) อยู่ข้าง `app.py` |
| หน้าโหลดช้าครั้งแรก | ปกติ (โหลดข้อมูล 3-8 วินาที) ครั้งต่อไปเร็วเพราะเก็บแคช |
| เว็บหลับ (Zzz) | Community Cloud หลับเมื่อไม่มีคนใช้ กด "Yes, get this app back up" รอ 1 นาที ควรเปิดทิ้งไว้ก่อนนำเสนอ 5 นาที |

## รันในเครื่อง (ไม่ต้องมีอินเทอร์เน็ตหลังติดตั้งไลบรารีแล้ว ยกเว้นแผนที่และฟอนต์ Google)
```
python -m pip install -r requirements.txt
python tools/preflight.py
python -m streamlit run app.py
```
