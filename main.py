import customtkinter as ctk
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
from datetime import datetime
import threading
import os
import time

class DataExtractorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Cấu hình cửa sổ chính
        self.title("Hieu's Data Pro - Privacy Tool")
        self.geometry("500x400")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Giao diện người dùng
        self.label_title = ctk.CTkLabel(self, text="CÔNG CỤ TRÍCH XUẤT ĐƠN HÀNG", font=("Arial", 20, "bold"))
        self.label_title.pack(pady=(20, 10))

        self.status_box = ctk.CTkTextbox(self, width=400, height=150)
        self.status_box.pack(pady=10)
        self.log("Sẵn sàng. Hãy mở Chrome (port 9222) và vào đúng trang đơn hàng.")

        self.btn_extract = ctk.CTkButton(self, text="BẮT ĐẦU QUÉT DỮ LIỆU", 
                                         command=self.start_extraction_thread,
                                         fg_color="#2ecc71", hover_color="#27ae60",
                                         font=("Arial", 14, "bold"))
        self.btn_extract.pack(pady=20)

        self.footer = ctk.CTkLabel(self, text="Dữ liệu xử lý cục bộ - An toàn 100%", font=("Arial", 10), text_color="gray")
        self.footer.pack(side="bottom", pady=10)

    def log(self, message):
        """Hàm ghi log vào textbox giao diện"""
        self.status_box.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {message}\n")
        self.status_box.see("end")

    def start_extraction_thread(self):
        """Chạy logic quét dữ liệu trong một thread riêng để không treo giao diện"""
        thread = threading.Thread(target=self.run_logic)
        thread.daemon = True
        thread.start()

    def run_logic(self):
        driver = None
        try:
            self.btn_extract.configure(state="disabled")
            self.log("Đang kết nối tới Chrome...")

            # Kết nối tới trình duyệt đang mở
            chrome_options = Options()
            chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
            driver = webdriver.Chrome(options=chrome_options)

            # 1. Lấy thông tin Header (Thông tin chung của đơn hàng)
            self.log("Đang lấy thông tin khách hàng...")
            
            # Hàm phụ để tìm text an toàn
            def get_val(xpath):
                try: return driver.find_element(By.XPATH, xpath).text.strip()
                except: return ""

            header_info = {
                "MaKhach": get_val("//*[contains(text(), 'Mã khách')]/following::div[1]"),
                "SoDonHang": get_val("//*[contains(text(), 'Số đơn hàng')]/following::div[1]"),
                "NgayLap": get_val("//*[contains(text(), 'Ngày lập')]/following::div[1]"),
                "DienGiai": get_val("//*[contains(text(), 'Diễn giải')]/following::div[1]")
            }

            # 2. Lấy thông tin chi tiết mặt hàng (Grid bên dưới)
            self.log("Đang quét bảng hàng hóa...")
            
            # Đợi bảng hiển thị (Chờ tối đa 5s cho an toàn)
            time.sleep(2) 
            
            rows_data = []
            # Tìm tất cả các dòng dữ liệu (tr hoặc div đóng vai trò row)
            # XPath này quét các dòng chứa dữ liệu hàng hóa
            rows = driver.find_elements(By.XPATH, "//tr[contains(@class, 'row')] | //div[@role='row']")

            for row in rows:
                cells = row.find_elements(By.XPATH, ".//td | .//div[@role='gridcell']")
                if len(cells) >= 5: # Chỉ lấy dòng nào có đủ cột
                    item = {
                        "Số đơn hàng": header_info["SoDonHang"],
                        "Ngày lập": header_info["NgayLap"],
                        "Mã khách": header_info["MaKhach"],
                        "Mã hàng": cells[1].text,
                        "Tên mặt hàng": cells[2].text,
                        "Đvt": cells[3].text,
                        "Mã nguồn": cells[4].text,
                        "Tên nguồn": cells[5].text if len(cells) > 5 else "",
                        "Diễn giải": header_info["DienGiai"]
                    }
                    rows_data.append(item)

            if rows_data:
                # 3. Xuất Excel bằng Pandas
                df = pd.DataFrame(rows_data)
                filename = f"DonHang_{header_info['SoDonHang']}_{datetime.now().strftime('%H%M%S')}.xlsx"
                # Làm sạch tên file nếu số đơn hàng có ký tự đặc biệt
                filename = "".join([c for c in filename if c.isalnum() or c in (' ', '.', '_', '-')]).strip()
                
                df.to_excel(filename, index=False)
                self.log(f"THÀNH CÔNG! Đã xuất {len(rows_data)} dòng.")
                self.log(f"File: {filename}")
                os.startfile(os.getcwd()) # Mở thư mục chứa file
            else:
                self.log("CẢNH BÁO: Không tìm thấy dòng dữ liệu nào trong bảng!")

        except Exception as e:
            self.log(f"LỖI: {str(e)}")
        finally:
            self.btn_extract.configure(state="normal")

if __name__ == "__main__":
    app = DataExtractorApp()
    app.mainloop()