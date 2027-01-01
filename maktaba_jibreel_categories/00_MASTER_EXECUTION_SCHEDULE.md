# Maktaba Jibreel Full-Library Expansion — Master Execution Schedule

- **Generated:** 2026-12-30 10:46 UTC
- **Source (read-only):** `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info`
- **External PDF Archive (Primary Direct PDFs):** https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh (fallback parent archive: https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR)
- **Skipped (`0Khutbat` overlap):** **751** books
- **Track 1 — Local Full Unicode:** **2,164** books (**921,242** pages, zero Gemini OCR)
- **Track 3 — Gemini Vision OCR:** **2,266** books (**794,823** pages, **119** ready-to-paste v2.1 prompt `.txt` files)

| Priority | Category Folder | Urdu/Arabic Title | Total | Track 1 Local Unicode | Track 3 Gemini OCR | OCR Pages | Prompt Files |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| P3 | `01_dars_nizami` | درس نظامی | 1,075 | 156 (143 PDF) | 919 (919 PDF) | 361,737 | 49 |
| P1 | `02_quran_tafsir` | قرآن کریم | 208 | 81 (38 PDF) | 127 (127 PDF) | 67,577 | 9 |
| P1 | `03_fiqh_usul` | فقہ اور اصول فقہ | 404 | 189 (158 PDF) | 215 (215 PDF) | 76,417 | 11 |
| P1 | `04_fatawa` | فتاوی | 409 | 283 (121 PDF) | 126 (126 PDF) | 70,783 | 10 |
| P1 | `05_seerah` | سیرت | 231 | 129 (115 PDF) | 102 (102 PDF) | 49,844 | 7 |
| P3 | `06_periodicals` | رسائل جرائد مجلات اخبارات | 1,234 | 758 (293 PDF) | 476 (475 PDF) | 32,880 | 10 |
| P1 | `07_hadith` | حدیث شریف | 96 | 28 (26 PDF) | 68 (68 PDF) | 29,028 | 4 |
| P2 | `08_adab_language` | زبان و ادب | 53 | 20 (15 PDF) | 33 (33 PDF) | 24,271 | 4 |
| P2 | `09_khatm_nubuwwat` | ختم نبوت | 134 | 90 (58 PDF) | 44 (44 PDF) | 22,659 | 3 |
| P2 | `10_arabic_books` | الكتب العربية | 329 | 311 (216 PDF) | 18 (18 PDF) | 10,202 | 2 |
| P2 | `11_history_travel` | تاریخ جغرافیہ و ممالک | 57 | 22 (19 PDF) | 35 (35 PDF) | 20,310 | 3 |
| P2 | `12_islahi_remaining` | اصلاحی کتب | 127 | 50 (50 PDF) | 77 (77 PDF) | 15,748 | 3 |
| P2 | `13_duas_wazaif` | دعائیں وظائف و عملیات | 21 | 13 (9 PDF) | 8 (8 PDF) | 4,139 | 1 |
| P2 | `14_contemporary` | فنون عصریہ | 11 | 4 (3 PDF) | 7 (7 PDF) | 3,485 | 1 |
| P2 | `15_aqeedah_kalam` | عقائد و علم الکلام | 34 | 25 (23 PDF) | 9 (9 PDF) | 3,102 | 1 |
| P2 | `16_lughat_dictionaries` | لغات | 7 | 5 (5 PDF) | 2 (2 PDF) | 2,641 | 1 |
| **ALL** | **16 categories** | **Total Non-Khutbat** | **4,430** | **2,164** | **2,266** | **794,823** | **119** |

## Quick Commands
```powershell
python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\extract_local_unicode.py --category 15_aqeedah_kalam
python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\extract_local_unicode.py --all
python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\download_and_render_webps.py --category 15_aqeedah_kalam --pdf-dir D:\path\to\gdrive_pdfs
python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\extract_and_organize_cat.py --category 02_quran_tafsir
python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\audit_category.py --category 02_quran_tafsir
```
