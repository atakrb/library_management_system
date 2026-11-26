"""
Centralized Internationalization (i18n) & Localization Module (English & Turkish).
Provides instant runtime language toggling for both the Rich Terminal CLI
and the CustomTkinter Desktop GUI, persisted across both interfaces via .settings.json.
"""

import json
from typing import Any, Dict

from src.config import BASE_DIR

SETTINGS_PATH = BASE_DIR / ".settings.json"
SUPPORTED_LANGUAGES = ("en", "tr")

_current_lang: str = "en"


def _load_saved_language() -> str:
    """Read persisted language code ('en' or 'tr') from .settings.json if available."""
    global _current_lang
    try:
        if SETTINGS_PATH.exists():
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            lang = str(data.get("language", "en")).lower()
            if lang in SUPPORTED_LANGUAGES:
                _current_lang = lang
    except (OSError, ValueError):
        pass
    return _current_lang


def get_lang() -> str:
    """Return the active language code ('en' or 'tr')."""
    return _load_saved_language()


def set_lang(lang: str) -> str:
    """Set and persist the active language code ('en' or 'tr')."""
    global _current_lang
    cleaned = lang.strip().lower()
    if cleaned not in SUPPORTED_LANGUAGES:
        cleaned = "en"
    _current_lang = cleaned
    try:
        SETTINGS_PATH.write_text(
            json.dumps({"language": _current_lang}, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass
    return _current_lang


def toggle_lang() -> str:
    """Toggle between English ('en') and Turkish ('tr') and persist the choice."""
    current = get_lang()
    new_lang = "tr" if current == "en" else "en"
    return set_lang(new_lang)


# ============================================================================
# DOMAIN VALUE TRANSLATORS (Keep DB values in 3NF English, localize display)
# ============================================================================

VALUE_MAP_TR: Dict[str, str] = {
    "Active": "Aktif",
    "Suspended": "Askıda",
    "Borrowed": "Ödünçte",
    "Overdue": "Gecikmiş",
    "Returned": "İade Edildi",
    "Fulfilled": "Tamamlandı",
    "Cancelled": "İptal Edildi",
    "Expired": "Süresi Doldu",
    "Unpaid": "Ödenmedi",
    "Paid": "Ödendi",
    "Waived": "Affedildi",
    "Student": "Öğrenci",
    "Faculty": "Akademisyen",
    "Researcher": "Araştırmacı",
    "Head Librarian": "Baş Kütüphaneci",
    "Circulation Officer": "Ödünç Bankosu Görevlisi",
    "Cataloging Specialist": "Kataloglama Uzmanı",
    "Archivist": "Arşiv Uzmanı",
}


def tr_val(value: Any) -> str:
    """Translate standard domain status/tier/role values when Turkish is active."""
    if value is None:
        return "-"
    s = str(value)
    if get_lang() == "tr":
        return VALUE_MAP_TR.get(s, s)
    return s


# ============================================================================
# BILINGUAL UI DICTIONARY (EN & TR)
# ============================================================================

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        # App Header & Status
        "app_title": "UNIVERSITY LIBRARY MANAGEMENT SYSTEM",
        "app_subtitle": "COMP337 Database Management Systems — Term Project",
        "window_title": "COMP337 — University Library Management System (Desktop GUI + Shared SQLite Backend)",
        "shared_backend_active": "● Shared Backend: ACTIVE",
        "nav_header": "NAVIGATION",
        "nav_dashboard": "📊   Analytics Dashboard",
        "nav_catalog": "📚   Book Catalog (CRUD)",
        "nav_members": "👥   Members & Staff",
        "nav_circulation": "🔄   Circulation & Fines",
        "btn_sync": "🔄  Sync / Refresh Data",
        "btn_reset_db": "⚡  Reset to Sample Seed Data",
        "btn_lang_toggle": "🌐  Language: EN (Switch to TR)",
        "status_ready": "✔ Ready — Connected to '{db}' (Real-time CLI <-> GUI sync active)",
        "status_live_sync": "🔄 Live Sync: Detected update from Terminal CLI — all tables & language refreshed!",
        "status_manual_sync": "✔ Synchronized all views with SQLite database 'library.db'.",
        "status_lang_changed": "🌐 Interface language switched to English (EN).",

        # Dashboard View
        "dash_header": "📊 Executive Library Analytics & 3NF Schema Overview",
        "btn_quick_loan": "+ Quick Issue Loan",
        "btn_quick_member": "+ Register Member",
        "kpi_inventory_title": "Book Inventory",
        "kpi_inventory_val": "{titles} Titles",
        "kpi_inventory_sub": "{avail} / {total} Copies Available",
        "kpi_members_title": "Registered Members",
        "kpi_members_val": "{total} Members",
        "kpi_members_sub": "{active} Active • {suspended} Suspended",
        "kpi_loans_title": "Active Circulation",
        "kpi_loans_val": "{total} Active",
        "kpi_loans_sub": "{borrowed} Borrowed • {overdue} Overdue",
        "kpi_fines_title": "Unpaid Fines",
        "kpi_fines_sub": "${collected:.2f} Collected Total",
        "dash_top_books": "🏆 Top Most Borrowed Books (GROUP BY & COUNT)",
        "dash_cat_dist": "🗂️ Inventory & Circulation by Category",

        # Catalog View
        "cat_header": "📚 Book Catalog Management (3-Table JOIN & Parameterized Search)",
        "btn_add_book": "+ Add New Book",
        "btn_update_copies": "✏️ Update Total Copies",
        "btn_delete_book": "🗑 Delete Selected Book",
        "lbl_param_search": "🔍 Parameterized Search (LIKE ?):",
        "ph_catalog_search": "Search by Title, Author, ISBN, Category, or Publisher...",
        "btn_search": "Search",
        "btn_show_all": "Show All",

        # Members View
        "mem_header": "👥 Member & Staff Management (Demonstrates FK ON DELETE RESTRICT)",
        "btn_reg_member": "+ Register New Member",
        "btn_toggle_status": "🔄 Toggle Active / Suspended",
        "btn_delete_member": "🗑 Delete Member (FK Check)",
        "lbl_mem_search": "🔍 Search Members:",
        "ph_mem_search": "Filter by Name, Email, Phone, or Tier (Student/Faculty/Researcher)...",

        # Circulation View
        "circ_header": "🔄 Circulation Desk: Active & Historical Loans (4-Table INNER JOIN)",
        "sw_show_returned": "Show Returned History",
        "btn_issue_loan": "📖 Issue New Loan (Borrow)",
        "btn_return_loan": "📥 Return Selected Loan",
        "fines_header": "💳 Member Late Fines ($1.50/day) & Hold Reservations",
        "btn_reserve_book": "📌 Reserve a Book",
        "btn_pay_fine": "💵 Pay Selected Fine",
        "btn_waive_fine": "Waive Selected Fine",

        # Table Column Headers
        "col_id": "ID",
        "col_isbn": "ISBN",
        "col_title": "Title",
        "col_book_title": "Book Title",
        "col_author": "Author",
        "col_category": "Category",
        "col_publisher": "Publisher",
        "col_year": "Year",
        "col_shelf": "Shelf",
        "col_avail_total": "Avail / Total",
        "col_loans": "Loans",
        "col_titles": "Titles",
        "col_avail": "Avail",
        "col_member_name": "Member Name",
        "col_email": "University Email",
        "col_phone": "Phone",
        "col_tier": "Tier",
        "col_joined": "Joined Date",
        "col_status": "Status",
        "col_active_total_loans": "Active / Total Loans",
        "col_unpaid_fines": "Unpaid Fines",
        "col_loan_id": "Loan ID",
        "col_borrower": "Borrower",
        "col_staff": "Processed By",
        "col_loan_date": "Loan Date",
        "col_due_date": "Due Date",
        "col_return_date": "Returned On",
        "col_fine": "Fine",
        "col_fine_id": "Fine ID",
        "col_amount": "Amount",
        "col_issued_date": "Issued Date",
        "col_settled_date": "Settled Date",
        "col_nationality": "Nationality",
        "col_birth_year": "Birth Year",
        "col_catalog_books": "Catalog Books",
        "col_description": "Description",
        "col_total_copies": "Total Copies",
        "col_role": "Role",
        "col_hire_date": "Hire Date",
        "col_loans_processed": "Loans Processed",
        "col_res_id": "Res. ID",
        "col_reserved_on": "Reserved On",
        "col_expires_on": "Expires On",

        # Modal Dialogs
        "dlg_add_book_title": "📚 Add New Book to Catalog",
        "dlg_isbn": "ISBN (UNIQUE):",
        "dlg_book_title": "Book Title:",
        "dlg_author": "Author:",
        "dlg_category": "Category:",
        "dlg_publisher": "Publisher:",
        "dlg_pub_year": "Pub. Year:",
        "dlg_shelf": "Shelf Code:",
        "dlg_total_copies": "Total Copies:",
        "btn_cancel": "Cancel",
        "btn_save_book": "Save Book",
        "dlg_reg_member_title": "👤 Register New Member",
        "dlg_fname": "First Name:",
        "dlg_lname": "Last Name:",
        "dlg_email": "University Email (UNIQUE):",
        "dlg_phone": "Phone Number (Optional):",
        "dlg_tier": "Membership Tier:",
        "btn_save_member": "Register Member",
        "dlg_issue_loan_title": "📖 Issue New Book Loan",
        "dlg_issue_loan_sub": "Select an available book, an active member, and the processing staff member.",
        "dlg_select_book": "Book to Borrow:",
        "dlg_select_member": "Borrowing Member:",
        "dlg_select_staff": "Processed By (Staff):",
        "btn_confirm_checkout": "Confirm Checkout",

        # Terminal CLI Specific
        "cli_main_title": "🏛️  MAIN NAVIGATION MENU",
        "cli_main_sub": "Enter a number (0-8) to navigate",
        "cli_opt_1": "📚 Catalog Management Sub-Menu",
        "cli_opt_1_desc": "Books, Authors, Categories (JOIN, LIKE ?, CRUD)",
        "cli_opt_2": "👥 Member & Staff Sub-Menu",
        "cli_opt_2_desc": "Members, Tiers, Staff, FK RESTRICT Delete Demo",
        "cli_opt_3": "🔄 Circulation Desk Sub-Menu",
        "cli_opt_3_desc": "Issue Loan, Return Book, Reservations & Fines",
        "cli_opt_4": "📊 Analytics & KPI Dashboard",
        "cli_opt_4_desc": "8-Table Aggregations, Top Books, Category Stats",
        "cli_opt_5": "🔍 Quick Book Search (Fast-Track)",
        "cli_opt_5_desc": "Parameterized LIKE ? across Title/Author/ISBN",
        "cli_opt_6": "⚡ Reset Database to Initial Seed Data",
        "cli_opt_6_desc": "Re-executes 01_schema.sql & 02_sample_data.sql",
        "cli_opt_7": "🖥️  Launch Desktop GUI Window (Live Sync)",
        "cli_opt_7_desc": "Opens CustomTkinter Desktop App on shared DB",
        "cli_opt_8": "🌐 Switch Language: EN -> TR (Türkçe)",
        "cli_opt_8_desc": "Toggle interface language between English & Turkish",
        "cli_opt_0": "🚪 Exit Application",
        "cli_opt_0_desc": "Close connection and terminate session",
        "cli_select_prompt": "Select Main Menu Option",
        "cli_goodbye": "Thank you for using the COMP337 Library Management System. Goodbye!",
        "cli_confirm_reset": "Are you sure you want to reset the database to initial sample seed data?",

        # CLI Catalog Sub-Menu
        "cli_cat_title": "📚 1. Catalog Management (Books, Authors, Categories)",
        "cli_cat_1": "List All Books in Catalog",
        "cli_cat_2": "Search Books (Title / Author / ISBN / Category)",
        "cli_cat_3": "Add a New Book to Catalog",
        "cli_cat_4": "Update Book Total Copies (Inventory)",
        "cli_cat_5": "Delete a Book from Catalog",
        "cli_cat_6": "List & Add Authors",
        "cli_cat_7": "List & Add Book Categories",
        "cli_back": "Back to Main Menu",

        # CLI Member Sub-Menu
        "cli_mem_title": "👥 2. Member & Staff Management",
        "cli_mem_1": "List All Registered Members",
        "cli_mem_2": "Search Members by Name / Email / Tier",
        "cli_mem_3": "Register a New Library Member",
        "cli_mem_4": "Change Member Status (Active / Suspended)",
        "cli_mem_5": "Delete a Member (Demonstrates FK RESTRICT)",
        "cli_mem_6": "View Library Staff Directory",

        # CLI Circulation Sub-Menu
        "cli_circ_title": "🔄 3. Circulation Desk (Loans, Returns, Reservations & Fines)",
        "cli_circ_1": "View Active & Overdue Loans",
        "cli_circ_2": "View Complete Loan History (All Statuses)",
        "cli_circ_3": "Issue a New Book Loan (Borrow Book)",
        "cli_circ_4": "Return a Borrowed Book (Auto-Calculates Fine)",
        "cli_circ_5": "View & Place Book Reservations",
        "cli_circ_6": "Cancel an Active Reservation",
        "cli_circ_7": "View & Settle Member Fines (Pay / Waive)",
    },
    "tr": {
        # App Header & Status
        "app_title": "ÜNİVERSİTE KÜTÜPHANE YÖNETİM SİSTEMİ",
        "app_subtitle": "COMP337 Veritabanı Yönetim Sistemleri — Dönem Projesi",
        "window_title": "COMP337 — Üniversite Kütüphane Yönetim Sistemi (Masaüstü GUI + Ortak SQLite Backend)",
        "shared_backend_active": "● Ortak Backend: AKTİF",
        "nav_header": "MENÜ GEZİNTİSİ",
        "nav_dashboard": "📊   Analitik Gösterge Paneli",
        "nav_catalog": "📚   Kitap Kataloğu (CRUD)",
        "nav_members": "👥   Üyeler ve Personel",
        "nav_circulation": "🔄   Ödünç & Ceza İşlemleri",
        "btn_sync": "🔄  Verileri Senkronize Et / Yenile",
        "btn_reset_db": "⚡  Örnek Verilere Sıfırla",
        "btn_lang_toggle": "🌐  Dil: TR (İngilizceye Geç)",
        "status_ready": "✔ Hazır — '{db}' veritabanına bağlandı (Terminal <-> GUI canlı senkronizasyon aktif)",
        "status_live_sync": "🔄 Canlı Senkronizasyon: Terminal üzerinden değişiklik algılandı — tablolar güncellendi!",
        "status_manual_sync": "✔ Tüm tablolar 'library.db' SQLite veritabanı ile senkronize edildi.",
        "status_lang_changed": "🌐 Arayüz dili Türkçe (TR) olarak değiştirildi.",

        # Dashboard View
        "dash_header": "📊 Kütüphane Analitik Özeti ve 3NF Şema İstatistikleri",
        "btn_quick_loan": "+ Hızlı Kitap Ödünç Ver",
        "btn_quick_member": "+ Yeni Üye Kaydet",
        "kpi_inventory_title": "Kitap Envanteri",
        "kpi_inventory_val": "{titles} Eser",
        "kpi_inventory_sub": "{avail} / {total} Kopya Mevcut",
        "kpi_members_title": "Kayıtlı Üyeler",
        "kpi_members_val": "{total} Üye",
        "kpi_members_sub": "{active} Aktif • {suspended} Askıda",
        "kpi_loans_title": "Aktif Ödünç Dolaşımı",
        "kpi_loans_val": "{total} Aktif",
        "kpi_loans_sub": "{borrowed} Ödünçte • {overdue} Gecikmiş",
        "kpi_fines_title": "Ödenmemiş Cezalar",
        "kpi_fines_sub": "${collected:.2f} Tahsil Edilen",
        "dash_top_books": "🏆 En Çok Ödünç Alınan Kitaplar (GROUP BY & COUNT)",
        "dash_cat_dist": "🗂️ Kategorilere Göre Envanter ve Ödünç Dağılımı",

        # Catalog View
        "cat_header": "📚 Kitap Kataloğu Yönetimi (3 Tablolu JOIN & Parametrik Arama)",
        "btn_add_book": "+ Yeni Kitap Ekle",
        "btn_update_copies": "✏️ Stok / Kopya Güncelle",
        "btn_delete_book": "🗑 Seçili Kitabı Sil",
        "lbl_param_search": "🔍 Parametrik Arama (LIKE ?):",
        "ph_catalog_search": "Kitap Adı, Yazar, ISBN, Kategori veya Yayınevine göre ara...",
        "btn_search": "Ara",
        "btn_show_all": "Tümünü Göster",

        # Members View
        "mem_header": "👥 Üye ve Personel Yönetimi (FK ON DELETE RESTRICT Korumalı)",
        "btn_reg_member": "+ Yeni Üye Kaydet",
        "btn_toggle_status": "🔄 Aktif / Askıda Durum Değiştir",
        "btn_delete_member": "🗑 Seçili Üyeyi Sil (FK Kontrolü)",
        "lbl_mem_search": "🔍 Üye Ara:",
        "ph_mem_search": "Ad Soyad, E-posta, Telefon veya Üyelik Tipine göre filtrele...",

        # Circulation View
        "circ_header": "🔄 Ödünç Bankosu: Aktif ve Geçmiş Ödünçler (4 Tablolu INNER JOIN)",
        "sw_show_returned": "İade Geçmişini Göster",
        "btn_issue_loan": "📖 Yeni Ödünç Ver (Borrow)",
        "btn_return_loan": "📥 Seçili Kitabı İade Al",
        "fines_header": "💳 Gecikme Cezaları ($1.50/gün) ve Kitap Rezervasyonları",
        "btn_reserve_book": "📌 Kitap Rezerve Et",
        "btn_pay_fine": "💵 Seçili Cezayı Öde",
        "btn_waive_fine": "Cezayı Affet (Waive)",

        # Table Column Headers
        "col_id": "ID",
        "col_isbn": "ISBN",
        "col_title": "Kitap Adı",
        "col_book_title": "Kitap Adı",
        "col_author": "Yazar",
        "col_category": "Kategori",
        "col_publisher": "Yayınevi",
        "col_year": "Yıl",
        "col_shelf": "Raf",
        "col_avail_total": "Mevcut / Toplam",
        "col_loans": "Ödünç",
        "col_titles": "Eser",
        "col_avail": "Mevcut",
        "col_member_name": "Üye Adı Soyadı",
        "col_email": "Üniversite E-posta",
        "col_phone": "Telefon",
        "col_tier": "Üyelik Tipi",
        "col_joined": "Kayıt Tarihi",
        "col_status": "Durum",
        "col_active_total_loans": "Aktif / Toplam Ödünç",
        "col_unpaid_fines": "Ödenmemiş Ceza",
        "col_loan_id": "Ödünç ID",
        "col_borrower": "Ödünç Alan Üye",
        "col_staff": "İşlemi Yapan Personel",
        "col_loan_date": "Veriliş Tarihi",
        "col_due_date": "Son İade Tarihi",
        "col_return_date": "İade Tarihi",
        "col_fine": "Ceza",
        "col_fine_id": "Ceza ID",
        "col_amount": "Tutar",
        "col_issued_date": "Kesilme Tarihi",
        "col_settled_date": "Ödeme Tarihi",
        "col_nationality": "Uyruk",
        "col_birth_year": "Doğum Yılı",
        "col_catalog_books": "Katalog Kitap Sayısı",
        "col_description": "Açıklama",
        "col_total_copies": "Toplam Kopya",
        "col_role": "Görev / Rol",
        "col_hire_date": "İşe Giriş",
        "col_loans_processed": "İşlenen Ödünç",
        "col_res_id": "Rez. ID",
        "col_reserved_on": "Rezervasyon Tarihi",
        "col_expires_on": "Bitiş Tarihi",

        # Modal Dialogs
        "dlg_add_book_title": "📚 Kataloğa Yeni Kitap Ekle",
        "dlg_isbn": "ISBN Numarası (UNIQUE):",
        "dlg_book_title": "Kitap Başlığı:",
        "dlg_author": "Yazar Seçin:",
        "dlg_category": "Kategori Seçin:",
        "dlg_publisher": "Yayınevi:",
        "dlg_pub_year": "Basım Yılı:",
        "dlg_shelf": "Raf Kodu:",
        "dlg_total_copies": "Toplam Kopya:",
        "btn_cancel": "İptal",
        "btn_save_book": "Kitabı Kaydet",
        "dlg_reg_member_title": "👤 Yeni Kütüphane Üyesi Kaydet",
        "dlg_fname": "Adı:",
        "dlg_lname": "Soyadı:",
        "dlg_email": "Üniversite E-posta Adresi (UNIQUE):",
        "dlg_phone": "Telefon Numarası (Opsiyonel):",
        "dlg_tier": "Üyelik Kategorisi:",
        "btn_save_member": "Üyeyi Kaydet",
        "dlg_issue_loan_title": "📖 Yeni Kitap Ödünç Ver",
        "dlg_issue_loan_sub": "Stokta mevcut bir kitap, aktif bir üye ve işlemi yapan personeli seçin.",
        "dlg_select_book": "Ödünç Verilecek Kitap:",
        "dlg_select_member": "Ödünç Alan Üye:",
        "dlg_select_staff": "İşlemi Yapan Personel:",
        "btn_confirm_checkout": "Ödünç İşlemini Onayla",

        # Terminal CLI Specific
        "cli_main_title": "🏛️  ANA GEZİNTİ MENÜSÜ",
        "cli_main_sub": "İşlem seçmek için 0-8 arasında bir numara girin",
        "cli_opt_1": "📚 Katalog Yönetimi Alt Menüsü",
        "cli_opt_1_desc": "Kitaplar, Yazarlar, Kategoriler (JOIN, LIKE ?, CRUD)",
        "cli_opt_2": "👥 Üye ve Personel Alt Menüsü",
        "cli_opt_2_desc": "Üyeler, Üyelik Tipleri, Personel, FK RESTRICT Silme Demosu",
        "cli_opt_3": "🔄 Ödünç Bankosu Alt Menüsü",
        "cli_opt_3_desc": "Kitap Ödünç Ver, İade Al, Rezervasyon ve Cezalar",
        "cli_opt_4": "📊 Analitik & KPI Gösterge Paneli",
        "cli_opt_4_desc": "8 Tablolu İstatistikler, En Çok Okunanlar, Kategori Özeti",
        "cli_opt_5": "🔍 Hızlı Kitap Arama (Fast-Track)",
        "cli_opt_5_desc": "Başlık / Yazar / ISBN üzerinde Parametrik LIKE ? Araması",
        "cli_opt_6": "⚡ Veritabanını Başlangıç Verilerine Sıfırla",
        "cli_opt_6_desc": "01_schema.sql ve 02_sample_data.sql dosyalarını yeniden çalıştırır",
        "cli_opt_7": "🖥️  Masaüstü GUI Penceresini Aç (Canlı Senkronize)",
        "cli_opt_7_desc": "Ortak veritabanı üzerinde CustomTkinter Masaüstü Arayüzünü açar",
        "cli_opt_8": "🌐 Dil Değiştir: TR -> EN (English)",
        "cli_opt_8_desc": "Uygulama dilini Türkçe ve İngilizce arasında değiştirir",
        "cli_opt_0": "🚪 Uygulamadan Çık",
        "cli_opt_0_desc": "Veritabanı bağlantısını kapat ve oturumu sonlandır",
        "cli_select_prompt": "Ana Menü Seçiminiz",
        "cli_goodbye": "COMP337 Kütüphane Yönetim Sistemini kullandığınız için teşekkürler. Hoşça kalın!",
        "cli_confirm_reset": "Veritabanını başlangıç örnek verilerine sıfırlamak istediğinize emin misiniz?",

        # CLI Catalog Sub-Menu
        "cli_cat_title": "📚 1. Katalog Yönetimi (Kitaplar, Yazarlar, Kategoriler)",
        "cli_cat_1": "Katalogdaki Tüm Kitapları Listele",
        "cli_cat_2": "Kitap Ara (Başlık / Yazar / ISBN / Kategori)",
        "cli_cat_3": "Kataloğa Yeni Kitap Ekle",
        "cli_cat_4": "Kitap Toplam Kopya / Stok Güncelle",
        "cli_cat_5": "Katalogdan Kitap Sil",
        "cli_cat_6": "Yazarları Listele ve Yeni Yazar Ekle",
        "cli_cat_7": "Kategorileri Listele ve Yeni Kategori Ekle",
        "cli_back": "Ana Menüye Dön",

        # CLI Member Sub-Menu
        "cli_mem_title": "👥 2. Üye ve Personel Yönetimi",
        "cli_mem_1": "Tüm Kayıtlı Üyeleri Listele",
        "cli_mem_2": "Ad / E-posta / Üyelik Tipine Göre Üye Ara",
        "cli_mem_3": "Yeni Kütüphane Üyesi Kaydet",
        "cli_mem_4": "Üye Durumu Değiştir (Active / Suspended)",
        "cli_mem_5": "Üye Sil (FK ON DELETE RESTRICT Demosu)",
        "cli_mem_6": "Kütüphane Personel Rehberini Görüntüle",

        # CLI Circulation Sub-Menu
        "cli_circ_title": "🔄 3. Ödünç Bankosu (Ödünç, İade, Rezervasyon ve Cezalar)",
        "cli_circ_1": "Aktif ve Gecikmiş Ödünçleri Görüntüle",
        "cli_circ_2": "Tüm Ödünç Geçmişini Görüntüle",
        "cli_circ_3": "Yeni Kitap Ödünç Ver (Borrow Book)",
        "cli_circ_4": "Ödünç Kitap İade Al (Otomatik Ceza Hesaplar)",
        "cli_circ_5": "Kitap Rezervasyonlarını Görüntüle ve Yeni Ekle",
        "cli_circ_6": "Aktif Rezervasyonu İptal Et",
        "cli_circ_7": "Üye Gecikme Cezalarını Görüntüle ve Tahsil Et (Öde / Affet)",
    },
}


def t(key: str, **kwargs: Any) -> str:
    """
    Translate a UI string key into the currently active language ('en' or 'tr')
    and format optional keyword placeholders.
    """
    lang = get_lang()
    lang_dict = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    template = lang_dict.get(key) or TRANSLATIONS["en"].get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
    return template
