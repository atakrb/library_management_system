# Veritabanı kısıtları, parametreli UTF-8 SQL ve QTest tabanlı masaüstü arayüz test paketi

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractItemView, QApplication, QLineEdit

from src import database, queries
from src.database import DatabaseError, get_cursor, initialize_database
from src.gui.books_tab import AuthorDialog, BookFormDialog, CategoryDialog
from src.gui.i18n import get_lang, set_lang
from src.gui.icons import load_bundled_fonts, sans_font
from src.gui.loans_tab import CheckoutDialog
from src.gui.login_dialog import LoginDialog
from src.gui.main_window import MainWindow
from src.gui.manager_window import ManagerWindow
from src.gui.members_tab import MemberFormDialog
from src.gui.res_fines_tab import AddReservationDialog, EditFineDialog, EditReservationDialog
from src.gui.staff_tab import StaffFormDialog
from src.gui.theme import APP_STYLESHEET


class LibraryPart2TestSuite(unittest.TestCase):
    # SQL bütünlüğü, işlem atomikliği ve QTest fare/klavye etkileşimlerini geçici DB üzerinde doğrula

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

    def test_01_seed_integrity_foreign_keys_and_sql_check_constraints(self) -> None:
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

        # Doğrudan SQLite CHECK kısıtlarının ve atomik rollback mekanizmasının doğrulanması
        with self.assertRaises(DatabaseError):
            with get_cursor(commit=True) as cursor:
                cursor.execute(
                    "UPDATE books SET available_copies = total_copies + 1 WHERE book_id = 1;"
                )
        with self.assertRaises(DatabaseError):
            with get_cursor(commit=True) as cursor:
                cursor.execute("UPDATE fines SET amount = -5.0 WHERE fine_id = 1;")
        with self.assertRaises(DatabaseError):
            with get_cursor(commit=True) as cursor:
                cursor.execute(
                    "INSERT INTO authors (first_name, last_name) VALUES ('Rollback', 'Probe');"
                )
                # İkinci ifade CHECK kısıtını ihlal ettiğinde ilk INSERT de geri alınmalı
                cursor.execute("UPDATE members SET status = 'InvalidState' WHERE member_id = 241001;")

        authors_after = [a for a in queries.list_authors() if a["first_name"] == "Rollback"]
        self.assertEqual(len(authors_after), 0)

    def test_02_books_authors_categories_crud_and_stock_guards(self) -> None:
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

    def test_03_members_and_staff_coded_ids_and_cascade_propagation(self) -> None:
        new_mid = queries.add_member("Selin", "Yurt", "selin.yurt@university.edu", "+90-532-000", "Student")
        self.assertEqual(len(str(new_mid)), 6)

        # Bağlı ödünçleri olan üyenin (#251001) üyelik türünü değiştir -> ON UPDATE CASCADE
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

    def test_04_atomic_circulation_reservations_autosync_and_fines(self) -> None:
        res = queries.add_reservation(book_id=9, member_id=261001)
        self.assertEqual(res["status"], "Active")

        # Aynı kitap için aynı üyeye ikinci aktif rezervasyon engellenmeli
        with self.assertRaises(ValueError):
            queries.add_reservation(book_id=9, member_id=261001)

        before_b = queries.get_book_by_id(9)
        loan = queries.borrow_book(book_id=9, member_id=261001, staff_id=205001)
        after_b = queries.get_book_by_id(9)
        self.assertEqual(after_b["available_copies"], before_b["available_copies"] - 1)

        # Aktif rezervasyon aynı işlem içinde otomatik Fulfilled olmalı
        matched_res = [r for r in queries.list_reservations() if r["reservation_id"] == res["reservation_id"]][0]
        self.assertEqual(matched_res["status"], "Fulfilled")

        # Zamanında iade: ceza $0.00 ve stok +1
        ontime_ret = queries.return_book(loan["loan_id"])
        self.assertEqual(ontime_ret["overdue_days"], 0)
        self.assertEqual(ontime_ret["fine_amount"], 0.0)
        self.assertEqual(queries.get_book_by_id(9)["available_copies"], before_b["available_copies"])

        # Gecikmiş ödünç (#2) iadesinde $1.50/gün ceza hesaplanmalı
        overdue_ret = queries.return_book(2)
        self.assertGreater(overdue_ret["overdue_days"], 0)
        self.assertEqual(overdue_ret["fine_amount"], round(overdue_ret["overdue_days"] * 1.50, 2))

        sync_res = queries.auto_sync_reservations_and_fines()
        self.assertIn("fines_synced", sync_res)

        paid = queries.update_fine_manual(1, new_status="Paid")
        self.assertEqual(paid["status"], "Paid")
        self.assertNotEqual(paid["paid_date"], "-")

    def test_05_parameterized_utf8_like_wildcards_escape_and_sql_injection(self) -> None:
        # Türkçe (İ/ı/ş/ğ/ü/ö/ç) ve Almanca (ß/ä/ü) büyük-küçük harf duyarsız arama
        self.assertEqual(len(queries.filter_books(keyword="KÜRK MANTOLU")), 1)
        self.assertEqual(len(queries.filter_books(keyword="faust")), 1)
        self.assertEqual(len(queries.search_members(keyword="İREM")), 1)
        self.assertEqual(len(queries.search_members(keyword="şahin")), 1)
        self.assertEqual(len(queries.search_members(keyword="WEISS")), 1)
        self.assertEqual(len(queries.search_members(keyword="weiß")), 1)

        # Birleşik kategori + stok filtresi
        out_books = queries.filter_books(availability="Out of Stock")
        self.assertTrue(all(int(b["available_copies"]) == 0 for b in out_books))

        # SQL Injection denemesi tüm arama fonksiyonlarında zararsız olmalı
        payload = "' OR '1'='1'; DROP TABLE books; --"
        self.assertEqual(len(queries.filter_books(keyword=payload)), 0)
        self.assertEqual(len(queries.search_members(keyword=payload)), 0)
        self.assertEqual(len(queries.search_loans(keyword=payload)), 0)
        self.assertEqual(len(queries.search_staff(keyword=payload)), 0)
        self.assertEqual(len(queries.search_reservations(keyword=payload)), 0)
        self.assertEqual(len(queries.search_fines(keyword=payload)), 0)
        self.assertEqual(len(queries.list_books()), 45)

    def test_06_multi_table_join_and_group_by_aggregate_reports(self) -> None:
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
        self.assertEqual(sum(int(r["loans_processed"]) for r in staff_rep), 40)
        self.assertEqual(len(top_rep), 8)

    def test_07_validation_and_integrity_constraint_violations(self) -> None:
        with self.assertRaises(DatabaseError):
            queries.add_book("978-0078022159", "Duplicate ISBN", 1, 1)
        with self.assertRaises(DatabaseError):
            queries.add_member("Dup", "Email", "alice.johnson@university.edu")

        with self.assertRaises(DatabaseError):
            queries.delete_book(1)
        with self.assertRaises(DatabaseError):
            queries.delete_member(251001)
        with self.assertRaises(DatabaseError):
            queries.delete_staff(205001)

        with self.assertRaises(ValueError):
            queries.add_book("978-1111111119", "Invalid Year", 1, 1, publication_year=1100)
        with self.assertRaises(ValueError):
            queries.update_book(3, total_copies=1)
        with self.assertRaises(ValueError):
            queries.borrow_book(3, 261001, 205001)
        with self.assertRaises(ValueError):
            queries.borrow_book(1, 251002, 205001)
        with self.assertRaises(ValueError):
            queries.add_reservation(1, 251002)
        with self.assertRaises(ValueError):
            queries.borrow_book(1, 261001, 205001, custom_due_date="2020-01-01")
        with self.assertRaises(ValueError):
            queries.update_fine_manual(1, new_amount="-10")
        returned_lid = next(l["loan_id"] for l in queries.list_loans() if l["status"] == "Returned")
        with self.assertRaises(ValueError):
            queries.return_book(returned_lid)

    def test_08_login_dialog_keyboard_flow_and_attempt_lockout(self) -> None:
        login = LoginDialog(self.db_info)
        login.show()
        self.app.processEvents()

        # Kullanıcı adında Enter tuşu dili değiştirmemeli, odağı şifre alanına taşımalı
        self.assertEqual(get_lang(), "en")
        login.user_input.setFocus()
        login.user_input.setText("admin")
        QTest.keyClick(login.user_input, Qt.Key.Key_Return)
        self.app.processEvents()
        self.assertEqual(get_lang(), "en")
        self.assertTrue(login.pass_input.hasFocus())

        # Şifreyi göster ModernCheckBox kontrolü
        QTest.mouseClick(login.show_pw_chk, Qt.MouseButton.LeftButton)
        self.assertEqual(login.pass_input.echoMode(), QLineEdit.EchoMode.Normal)
        QTest.mouseClick(login.show_pw_chk, Qt.MouseButton.LeftButton)
        self.assertEqual(login.pass_input.echoMode(), QLineEdit.EchoMode.Password)

        # Şifre alanında Enter ile giriş onayı
        login.pass_input.setText("admin")
        QTest.keyClick(login.pass_input, Qt.Key.Key_Return)
        self.app.processEvents()
        self.assertEqual(login.authenticated_role, "admin")
        login.close()

        # 3 hatalı giriş denemesinde kilitleme kontrolü
        bad_login = LoginDialog(self.db_info)
        with patch("src.gui.login_dialog.show_error") as mock_err:
            for attempt in range(1, 4):
                bad_login.user_input.setText("manager")
                bad_login.pass_input.setText("wrong-pw")
                bad_login._on_submit()
                self.assertEqual(bad_login.attempts_used, attempt)
            self.assertIsNone(bad_login.authenticated_role)
            mock_err.assert_called_once()
        bad_login.close()

    def test_09_unified_checkbox_selection_sorting_and_no_ghost_widgets(self) -> None:
        win = MainWindow(role="admin", db_info=self.db_info)
        win.show()
        win.navigate_to("books", animate=False)
        self.app.processEvents()

        bt = win._pages["books"]
        table = bt.table
        sel_bar = bt.sel_bar

        # Yerleşik QTableWidget seçimi kapalı olmalı ve hiçbir hücrede QWidget olmamalı
        self.assertEqual(table.selectionMode(), QAbstractItemView.SelectionMode.NoSelection)
        bt.refresh_data()
        bt.refresh_data()
        for r in range(table.rowCount()):
            self.assertIsNone(table.cellWidget(r, 0))

        # Başlangıçta 0 seçili ama 'Select All' görünür olmalı
        self.assertEqual(sel_bar.selected_ids(), [])
        self.assertTrue(sel_bar.btn_select_all.isVisible())
        self.assertFalse(sel_bar.btn_clear_sel.isVisible())
        self.assertEqual(sel_bar.master_chk.checkState(), Qt.CheckState.Unchecked)

        # 0. sütun (checkbox) ve 3. sütun (satır metni) üzerine gerçek fare tıklamasıyla çoklu seçim
        id_row0 = sel_bar.row_record_id(0)
        id_row3 = sel_bar.row_record_id(3)
        rect0 = table.visualItemRect(table.item(0, 0))
        rect3 = table.visualItemRect(table.item(3, 3))
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect0.center())
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect3.center())
        self.app.processEvents()

        self.assertEqual(sel_bar.selected_ids(), [id_row0, id_row3])
        self.assertEqual(sel_bar.active_id(), id_row3)
        self.assertEqual(sel_bar.master_chk.checkState(), Qt.CheckState.PartiallyChecked)
        self.assertTrue(sel_bar.btn_clear_sel.isVisible())

        # Farklı sütunlara göre artan/azalan sıralama yapıldığında seçili ID'ler bozulmamalı
        table.sortByColumn(3, Qt.SortOrder.DescendingOrder)
        self.assertEqual(set(sel_bar.selected_ids()), {id_row0, id_row3})
        table.sortByColumn(7, Qt.SortOrder.AscendingOrder)
        self.assertEqual(set(sel_bar.selected_ids()), {id_row0, id_row3})

        # 2 kayıt seçiliyken tek-kayıt düzenleme uyarısı vermeli
        with patch("src.gui.theme.show_warning") as mock_warn:
            self.assertIsNone(bt._selected_single_book())
            mock_warn.assert_called_once()

        # Master checkbox ile Tümünü Seç -> Tekrar tıkla Seçimleri İptal Et
        QTest.mouseClick(sel_bar.master_chk, Qt.MouseButton.LeftButton)
        self.assertEqual(len(sel_bar.selected_ids()), 45)
        self.assertEqual(sel_bar.master_chk.checkState(), Qt.CheckState.Checked)

        QTest.mouseClick(sel_bar.master_chk, Qt.MouseButton.LeftButton)
        self.assertEqual(len(sel_bar.selected_ids()), 0)
        self.assertEqual(sel_bar.master_chk.checkState(), Qt.CheckState.Unchecked)

        # Sağ tık (ensure_context_row) ve çift tık (select_only_row) davranışları
        sel_bar.ensure_context_row(2)
        self.assertEqual(sel_bar.selected_ids(), [sel_bar.row_record_id(2)])
        win.close()

    def test_10_member_and_staff_profile_cards_driven_by_checkboxes(self) -> None:
        admin_win = MainWindow(role="admin", db_info=self.db_info)
        admin_win.show()
        admin_win.navigate_to("members", animate=False)
        self.app.processEvents()

        mt = admin_win._pages["members"]
        self.assertEqual(mt.p_id_badge.text(), "—")

        # 1. ve 3. satırı checkbox ile işaretle -> Sicil kartı en son işaretleneni göstermeli
        m_id_1 = mt.sel_bar.row_record_id(1)
        m_id_3 = mt.sel_bar.row_record_id(3)
        QTest.mouseClick(
            mt.table.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            mt.table.visualItemRect(mt.table.item(1, 0)).center(),
        )
        self.assertEqual(mt.p_id_badge.text(), f"#{m_id_1}")

        QTest.mouseClick(
            mt.table.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            mt.table.visualItemRect(mt.table.item(3, 2)).center(),
        )
        self.assertEqual(mt.p_id_badge.text(), f"#{m_id_3}")

        # 3. satırın işaretini kaldırınca kart 1. satıra dönmeli
        QTest.mouseClick(
            mt.table.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            mt.table.visualItemRect(mt.table.item(3, 0)).center(),
        )
        self.assertEqual(mt.p_id_badge.text(), f"#{m_id_1}")

        # Checkbox seçimi üzerinden üye durumunu Askıya Al / Aktifleştir
        before_status = queries.get_member_by_id(m_id_1)["status"]
        mt._on_toggle_status()
        after_status = queries.get_member_by_id(m_id_1)["status"]
        self.assertNotEqual(before_status, after_status)
        admin_win.close()

        # Yönetici Portalı Personel Rehberi kimlik kartı da tamamen checkbox ile çalışmalı
        mgr_win = ManagerWindow(db_info=self.db_info)
        mgr_win.show()
        mgr_win.navigate_to("staff", animate=False)
        self.app.processEvents()
        st = mgr_win._pages["staff"]
        self.assertEqual(st.p_id_badge.text(), "—")
        s_id_0 = st.sel_bar.row_record_id(0)
        QTest.mouseClick(
            st.table.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            st.table.visualItemRect(st.table.item(0, 0)).center(),
        )
        self.assertEqual(st.p_id_badge.text(), f"#{s_id_0}")
        st.sel_bar.clear_selection()
        self.assertEqual(st.p_id_badge.text(), "—")
        mgr_win.close()

    def test_11_gui_crud_dialogs_and_bulk_checkbox_actions(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        with (
            patch.object(QMessageBox, "information", return_value=QMessageBox.StandardButton.Ok),
            patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.Ok),
            patch.object(QMessageBox, "critical", return_value=QMessageBox.StandardButton.Ok),
            patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes),
        ):
            # 1. Yazar, Kategori ve Kitap Ekleme / Düzenleme Diyalogları
            a_dlg = AuthorDialog()
            a_dlg.fname_in.setText("Oğuz")
            a_dlg.lname_in.setText("Atay")
            a_dlg.nat_in.setText("Turkish")
            a_dlg.birth_in.setText("1934")
            a_dlg._on_save()
            self.assertIsNotNone(a_dlg.created_author_id)

            c_dlg = CategoryDialog()
            c_dlg.name_in.setText("Modern Classics")
            c_dlg.desc_in.setText("20th century novels")
            c_dlg._on_save()
            self.assertIsNotNone(c_dlg.created_category_id)

            b_dlg = BookFormDialog()
            b_dlg.isbn_in.setText("978-9754706994")
            b_dlg.title_in.setText("Oyunlarla Yaşayanlar")
            b_dlg.copies_spin.setValue(4)
            b_dlg._on_save()
            self.assertTrue(b_dlg.saved)

            new_book = queries.filter_books(keyword="Oyunlarla Yaşayanlar")[0]
            edit_b_dlg = BookFormDialog(book=new_book)
            edit_b_dlg.shelf_in.setText("TR-OA-09")
            edit_b_dlg._on_save()
            self.assertEqual(queries.get_book_by_id(new_book["book_id"])["shelf_location"], "TR-OA-09")

            # 2. Üye ve Personel Diyalogları
            m_dlg = MemberFormDialog()
            m_dlg.fname_in.setText("Deniz")
            m_dlg.lname_in.setText("Korkmaz")
            m_dlg.email_in.setText("deniz.korkmaz@university.edu")
            m_dlg._on_save()
            self.assertTrue(m_dlg.saved)

            s_dlg = StaffFormDialog()
            s_dlg.fname_in.setText("Ebru")
            s_dlg.lname_in.setText("Aydın")
            s_dlg.email_in.setText("ebru.aydin@library.edu")
            s_dlg._on_save()
            self.assertTrue(s_dlg.saved)

            # 3. Ödünç Verme Diyaloğu: Aranabilir QComboBox imleci 0. pozisyonda başlamalı
            co_dlg = CheckoutDialog()
            self.assertEqual(co_dlg.book_cb.lineEdit().cursorPosition(), 0)
            co_dlg._apply_due_preset(15)
            self.assertTrue(co_dlg.custom_due_chk.isChecked())
            co_dlg._on_submit()
            self.assertTrue(co_dlg.saved)

            # 4. Rezervasyon ve Ceza Düzenleme Diyalogları
            r_dlg = AddReservationDialog()
            r_dlg.book_cb.setCurrentIndex(r_dlg.book_cb.findData(new_book["book_id"]))
            r_dlg._on_save()
            self.assertTrue(r_dlg.saved)

            created_res = queries.search_reservations(keyword="Oyunlarla Yaşayanlar")[0]
            er_dlg = EditReservationDialog(created_res)
            er_dlg._on_save()
            self.assertTrue(er_dlg.saved)

            fine_row = queries.search_fines()[0]
            ef_dlg = EditFineDialog(fine_row)
            ef_dlg.amount_in.setText("18.00")
            ef_dlg._on_save()
            self.assertTrue(ef_dlg.saved)

            # 5. Checkbox üzerinden toplu kitap silme (yeni eklenen ödünçsüz kitap silinir, ödünçlü #1 korunur)
            admin_win = MainWindow(role="admin", db_info=self.db_info)
            bt = admin_win._pages["books"]
            bt.sel_bar.set_id_checked(1, True)
            bt.sel_bar.set_id_checked(new_book["book_id"], True)
            bt._on_delete_book()
            self.assertIsNotNone(queries.get_book_by_id(1))
            self.assertIsNone(queries.get_book_by_id(new_book["book_id"]))
            admin_win.close()

    def test_12_distinct_admin_and_manager_portals_sidebar_and_exports(self) -> None:
        # 1. Circulation Desk (admin) 5 sekmeli operasyon penceresi
        admin_win = MainWindow(role="admin", db_info=self.db_info)
        self.assertEqual(set(admin_win._pages.keys()), {"dashboard", "books", "members", "loans", "res_fines"})
        self.assertFalse(admin_win._pages["res_fines"].is_manager)
        self.assertFalse(admin_win.sidebar.labels_visible)
        self.assertFalse(admin_win.brand_title_lbl.isVisible())
        admin_win.toggle_sidebar(animate=False)
        self.assertTrue(admin_win.sidebar.labels_visible)
        admin_win.toggle_sidebar(animate=False)
        self.assertFalse(admin_win.sidebar.labels_visible)
        admin_win._on_toggle_lang()
        admin_win._on_toggle_lang()
        admin_win.close()

        # 2. Manager Portal (manager) 4 sekmeli yönetim penceresi + 4 GROUP BY raporu + PDF dışa aktarma
        mgr_win = ManagerWindow(db_info=self.db_info)
        self.assertEqual(set(mgr_win._pages.keys()), {"mgr_overview", "staff", "reports", "oversight"})
        self.assertTrue(mgr_win._pages["oversight"].is_manager)

        for tab_key in ("mgr_overview", "staff", "reports", "oversight"):
            mgr_win.navigate_to(tab_key, animate=False)
            self.assertEqual(mgr_win._current_key, tab_key)

        rep_tab = mgr_win._pages["reports"]
        rep_tab._animate_charts = False
        for mode in (0, 1, 2, 3):
            rep_tab._switch_mode(mode)
            self.assertGreater(rep_tab.table.rowCount(), 0)
        rep_tab.btn_sql.setChecked(True)
        self.assertIn("GROUP BY", rep_tab.sql_box.toPlainText())

        pdf_out = Path(self._tmp_dir.name) / "exported_report.pdf"
        rep_tab.export_pdf_to_path(pdf_out)
        self.assertTrue(pdf_out.exists())
        self.assertTrue(pdf_out.read_bytes().startswith(b"%PDF-"))

        mgr_win._on_toggle_lang()
        mgr_win._on_toggle_lang()
        mgr_win.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
