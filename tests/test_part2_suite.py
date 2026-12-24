# Birim, kısıt doğrulama ve masaüstü arayüz bütünleşme testleri

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtWidgets import QApplication

from src import database, queries
from src.database import DatabaseError, get_cursor, initialize_database
from src.gui.i18n import set_lang
from src.gui.icons import load_bundled_fonts, sans_font
from src.gui.login_dialog import LoginDialog
from src.gui.main_window import MainWindow
from src.gui.theme import APP_STYLESHEET


class LibraryPart2TestSuite(unittest.TestCase):
    # Başarılı CRUD, parametreli arama, JOIN, GROUP BY ve kısıt/hata senaryolarını geçici DB üzerinde doğrula

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp_dir = tempfile.TemporaryDirectory(prefix="lms_test_")
        cls._orig_db_path = database.DB_PATH
        database.DB_PATH = Path(cls._tmp_dir.name) / "test_library.db"

        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.app.setStyle("Fusion")
        load_bundled_fonts()
        cls.app.setFont(sans_font(13))
        cls.app.setStyleSheet(APP_STYLESHEET)

    def setUp(self) -> None:
        set_lang("en")
        self.db_info = initialize_database(force_reset=True)

    @classmethod
    def tearDownClass(cls) -> None:
        database.DB_PATH = cls._orig_db_path
        cls._tmp_dir.cleanup()

    def test_01_seed_integrity_and_foreign_keys(self) -> None:
        self.assertEqual(self.db_info["db_name"], "test_library.db")
        self.assertTrue(self.db_info["foreign_keys"])
        self.assertEqual(self.db_info["table_count"], 8)
        with get_cursor() as cursor:
            counts = {
                tbl: cursor.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]
                for tbl in (
                    "authors",
                    "categories",
                    "books",
                    "members",
                    "staff",
                    "loans",
                    "reservations",
                    "fines",
                )
            }
        self.assertEqual(sum(counts.values()), 204)

    def test_02_books_authors_categories_crud(self) -> None:
        aid = queries.add_author("Cahit", "Arf", "Turkish", 1910)
        cid = queries.add_category("Mathematics", "Algebra and number theory")
        bid = queries.add_book(
            isbn="978-9754031234",
            title="Matematik Üzerine",
            author_id=aid,
            category_id=cid,
            publisher="TÜBİTAK",
            publication_year=1998,
            shelf_location="MTH-01",
            total_copies=3,
        )
        created = queries.get_book_by_id(bid)
        self.assertIsNotNone(created)
        self.assertEqual(created["available_copies"], 3)

        updated = queries.update_book(bid, total_copies=6, shelf_location="MTH-02")
        self.assertEqual(updated["available_copies"], 6)
        self.assertEqual(updated["shelf_location"], "MTH-02")

        self.assertTrue(queries.delete_book(bid))
        self.assertIsNone(queries.get_book_by_id(bid))

    def test_03_members_and_staff_cascade_updates_and_deletes(self) -> None:
        # Yeni üye YYTNNN üretimi ve üyelik değişiminde ON UPDATE CASCADE
        new_mid = queries.add_member("Selin", "Yurt", "selin.yurt@university.edu", "+90-532-000", "Student")
        self.assertTrue(str(new_mid).endswith("009") or len(str(new_mid)) == 6)

        # Bağlı ödüncü olan üyenin (#251001) üyelik türünü değiştir -> CASCADE ile loans taşınmalı
        before_loans = [l for l in queries.list_loans() if l["member_id"] == 251001]
        self.assertGreater(len(before_loans), 0)
        upd_m = queries.update_member(251001, membership_tier="Researcher")
        self.assertTrue(upd_m["id_changed"])
        cascaded_loans = [l for l in queries.list_loans() if l["member_id"] == upd_m["member_id"]]
        self.assertEqual(len(before_loans), len(cascaded_loans))

        # Bağlı kaydı olmayan üye (#261003) ve personel (#198001) silinebilmeli
        self.assertTrue(queries.delete_member(261003))
        self.assertTrue(queries.delete_staff(198001))

        # Personel rol değişiminde YYRNNN üretimi ve loans.staff_id CASCADE
        upd_s = queries.update_staff(226001, role="Head Librarian")
        self.assertTrue(upd_s["id_changed"])
        self.assertGreater(
            len([l for l in queries.list_loans() if l["staff_id"] == upd_s["staff_id"]]),
            0,
        )

    def test_04_atomic_circulation_reservations_and_fines(self) -> None:
        res = queries.add_reservation(book_id=9, member_id=261001)
        self.assertEqual(res["status"], "Active")

        before_b = queries.get_book_by_id(9)
        loan = queries.borrow_book(book_id=9, member_id=261001, staff_id=205001)
        after_b = queries.get_book_by_id(9)
        self.assertEqual(after_b["available_copies"], before_b["available_copies"] - 1)

        # Aktif rezervasyon otomatik Fulfilled olmalı
        matched_res = [r for r in queries.list_reservations() if r["reservation_id"] == res["reservation_id"]][0]
        self.assertEqual(matched_res["status"], "Fulfilled")

        # Gecikmiş ödünç (#2) iade edildiğinde ceza hesaplanmalı
        overdue_ret = queries.return_book(2)
        self.assertGreater(overdue_ret["overdue_days"], 0)
        self.assertGreater(overdue_ret["fine_amount"], 0.0)

        # Ceza tahsilatı (Paid)
        paid = queries.update_fine_manual(1, new_status="Paid")
        self.assertEqual(paid["status"], "Paid")
        self.assertNotEqual(paid["paid_date"], "-")

    def test_05_parameterized_utf8_search_and_sql_injection_safety(self) -> None:
        # Türkçe ve Almanca UTF-8 arama
        self.assertEqual(len(queries.filter_books(keyword="kürk")), 1)
        self.assertEqual(len(queries.filter_books(keyword="FAUST")), 1)
        self.assertEqual(len(queries.search_members(keyword="şahin")), 1)
        self.assertEqual(len(queries.search_members(keyword="weiß")), 1)

        # SQL Injection denemesi tabloya zarar vermemeli ve 0 kayıt döndürmeli
        payload = "' OR '1'='1'; DROP TABLE books; --"
        injected_res = queries.filter_books(keyword=payload)
        self.assertEqual(len(injected_res), 0)
        self.assertEqual(len(queries.list_books()), 45)

    def test_06_join_and_group_by_aggregate_reports(self) -> None:
        cat_rep = queries.get_category_summary_report()
        tier_rep = queries.get_membership_tier_report()
        staff_rep = queries.get_staff_workload_report()
        top_rep = queries.get_top_borrowed_books_report(limit=8)

        self.assertEqual(len(cat_rep), 10)
        self.assertEqual(sum(int(r["title_count"]) for r in cat_rep), 45)
        self.assertEqual(sum(int(r["total_loans"]) for r in cat_rep), 40)

        self.assertEqual(len(tier_rep), 4)
        self.assertEqual(sum(int(r["member_count"]) for r in tier_rep), 40)
        self.assertEqual(len(staff_rep), 12)
        self.assertEqual(len(top_rep), 8)

    def test_07_validation_and_integrity_constraint_violations(self) -> None:
        # 1. UNIQUE ihlalleri (Duplicate ISBN & Duplicate Email)
        with self.assertRaises(DatabaseError):
            queries.add_book("978-0078022159", "Duplicate ISBN", 1, 1)
        with self.assertRaises(DatabaseError):
            queries.add_member("Dup", "Email", "alice.johnson@university.edu")

        # 2. FOREIGN KEY ON DELETE RESTRICT ihlalleri
        with self.assertRaises(DatabaseError):
            queries.delete_book(1)  # Ödünç kaydı olan kitap
        with self.assertRaises(DatabaseError):
            queries.delete_member(251001)  # Ödünç kaydı olan üye
        with self.assertRaises(DatabaseError):
            queries.delete_staff(205001)  # İşlem kaydı olan personel

        # 3. Girdi doğrulama ve iş kuralı engelleri (ValueError)
        with self.assertRaises(ValueError):
            queries.add_book("978-1111111119", "Invalid Year", 1, 1, publication_year=1100)
        with self.assertRaises(ValueError):
            queries.update_book(3, total_copies=1)  # Kitap #3'ün 2 kopyası da ödünçte (0/2)
        with self.assertRaises(ValueError):
            queries.borrow_book(3, 261001, 205001)  # Stok 0/2 -> ödünç verilemez
        with self.assertRaises(ValueError):
            queries.borrow_book(1, 251002, 205001)  # Askıdaki üye (#251002 Suspended)
        with self.assertRaises(ValueError):
            queries.borrow_book(1, 261001, 205001, custom_due_date="2020-01-01")  # Geçmiş tarih
        with self.assertRaises(ValueError):
            queries.update_fine_manual(1, new_amount="-10")  # Negatif ceza tutarı

    def test_08_gui_end_to_end_navigation_and_dialogs(self) -> None:
        login = LoginDialog(self.db_info)
        login.user_input.setText("manager")
        login.pass_input.setText("manager")
        login._on_submit()
        self.assertEqual(login.authenticated_role, "manager")

        win = MainWindow(role="manager", db_info=self.db_info)
        for tab_key in ("dashboard", "books", "members", "loans", "res_fines", "reports", "staff"):
            win.navigate_to(tab_key, animate=False)
            self.assertEqual(win._current_key, tab_key)
        self.assertEqual(win.sidebar.width(), MainWindow.SIDEBAR_EXPANDED_W)
        win.toggle_sidebar(animate=False)
        self.assertTrue(win.sidebar_collapsed)
        self.assertEqual(win.sidebar.width(), MainWindow.SIDEBAR_COLLAPSED_W)
        win.toggle_sidebar(animate=False)
        self.assertFalse(win.sidebar_collapsed)
        self.assertEqual(win.sidebar.width(), MainWindow.SIDEBAR_EXPANDED_W)
        win._on_toggle_lang()
        win._on_toggle_lang()
        win.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
