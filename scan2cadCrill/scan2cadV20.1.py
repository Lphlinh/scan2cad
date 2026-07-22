"""
======================================================================
PHẦN MỀM SCAN TO CAD - PHIÊN BẢN V20.1
- Tự động nhận diện file config (VD: configV20_KhachA.json).
- Đọc MACHINE_TOKEN trực tiếp từ JSON, bỏ hẳn file license.key.
- DXF layers lấy từ template.dxf (nếu có), fallback hardcode.
- Hỗ trợ giải mã nhận diện nhiều ổ cứng cùng lúc trên 1 dòng.
- Bắn ảnh lên VPS để xử lý AI, bảo mật API Key tuyệt đối.
======================================================================
"""

import cv2
import numpy as np
import os
import sys
import subprocess
import ctypes
import io
import json
import traceback
import time
import math
import requests
import glob
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import ezdxf
from ezdxf.addons import Importer
from cryptography.fernet import Fernet
from PIL import Image

# ==========================================
# --- 0. CIRCLE FITTING (inline) ---
# ==========================================

def _fit_circle_algebraic(points):
    """Kasa method – least-squares algebraic circle fit.
    points: Nx2 numpy array.
    Returns (cx, cy, radius).  Raises ValueError if degenerate."""
    x = points[:, 0]
    y = points[:, 1]
    A = np.column_stack([2 * x, 2 * y, np.ones(len(x))])
    b = x ** 2 + y ** 2
    result, residuals, rank, sv = np.linalg.lstsq(A, b, rcond=None)
    cx, cy, c = result
    radius = math.sqrt(c + cx ** 2 + cy ** 2) if (c + cx ** 2 + cy ** 2) > 0 else 0
    if radius <= 0:
        raise ValueError("Degenerate circle fit")
    return cx, cy, radius


def fit_circle_ransac(points, max_iterations=300, tolerance=2.0):
    """RANSAC circle fit.
    Returns (cx, cy, radius, residual, inlier_ratio).
    Raises ValueError if fewer than 3 points."""
    pts = np.asarray(points, dtype=float)
    n = len(pts)
    if n < 3:
        raise ValueError("Need >= 3 points for circle fit")

    best_cx, best_cy, best_r = 0.0, 0.0, 0.0
    best_inlier_count = 0
    best_residual = float('inf')
    best_inlier_ratio = 0.0

    rng = np.random.RandomState(42)

    for _ in range(max_iterations):
        idx = rng.choice(n, 3, replace=False)
        sample = pts[idx]

        # Check collinearity
        v1 = sample[1] - sample[0]
        v2 = sample[2] - sample[0]
        cross = abs(v1[0] * v2[1] - v1[1] * v2[0])
        if cross < 1e-6:
            continue

        try:
            cx, cy, r = _fit_circle_algebraic(sample)
        except (ValueError, np.linalg.LinAlgError):
            continue

        dists = np.sqrt((pts[:, 0] - cx) ** 2 + (pts[:, 1] - cy) ** 2)
        errors = np.abs(dists - r)
        inlier_mask = errors < tolerance
        inlier_count = int(np.sum(inlier_mask))

        if inlier_count > best_inlier_count:
            # Refit on all inliers
            inlier_pts = pts[inlier_mask]
            if len(inlier_pts) >= 3:
                try:
                    cx2, cy2, r2 = _fit_circle_algebraic(inlier_pts)
                    dists2 = np.sqrt((pts[:, 0] - cx2) ** 2 + (pts[:, 1] - cy2) ** 2)
                    errors2 = np.abs(dists2 - r2)
                    residual = float(np.mean(errors2[errors2 < tolerance])) if np.any(errors2 < tolerance) else float(np.mean(errors2))
                    best_cx, best_cy, best_r = cx2, cy2, r2
                    best_inlier_count = inlier_count
                    best_residual = residual
                    best_inlier_ratio = inlier_count / n
                except (ValueError, np.linalg.LinAlgError):
                    pass

    if best_inlier_count < 3:
        # Fallback: simple fit on all points
        best_cx, best_cy, best_r = _fit_circle_algebraic(pts)
        dists = np.sqrt((pts[:, 0] - best_cx) ** 2 + (pts[:, 1] - best_cy) ** 2)
        best_residual = float(np.mean(np.abs(dists - best_r)))
        best_inlier_ratio = 1.0

    return best_cx, best_cy, best_r, best_residual, best_inlier_ratio


def fit_circle_best_arc(points, num_slices=8):
    """Try fitting a circle on the best contiguous arc segment.
    Returns (cx, cy, radius, residual, inlier_ratio, point_count).
    Raises ValueError if fewer than 3 points."""
    pts = np.asarray(points, dtype=float)
    n = len(pts)
    if n < 3:
        raise ValueError("Need >= 3 points for arc fit")

    # Compute centroid for angle sorting
    mx, my = pts[:, 0].mean(), pts[:, 1].mean()
    angles = np.arctan2(pts[:, 1] - my, pts[:, 0] - mx)
    order = np.argsort(angles)
    sorted_pts = pts[order]

    best_result = None
    best_residual = float('inf')
    slice_size = max(n // num_slices, 3)

    for start in range(0, n, max(slice_size // 2, 1)):
        end = min(start + slice_size, n)
        arc_pts = sorted_pts[start:end]
        if len(arc_pts) < 3:
            continue
        try:
            cx, cy, r = _fit_circle_algebraic(arc_pts)
        except (ValueError, np.linalg.LinAlgError):
            continue

        dists = np.sqrt((pts[:, 0] - cx) ** 2 + (pts[:, 1] - cy) ** 2)
        errors = np.abs(dists - r)
        inlier_mask = errors < 2.0
        inlier_count = int(np.sum(inlier_mask))
        if inlier_count < 3:
            continue
        residual = float(np.mean(errors[inlier_mask]))
        inlier_ratio = inlier_count / n
        if residual < best_residual:
            best_residual = residual
            best_result = (cx, cy, r, residual, inlier_ratio, len(arc_pts))

    if best_result is None:
        # Fallback: fit on all
        cx, cy, r = _fit_circle_algebraic(pts)
        dists = np.sqrt((pts[:, 0] - cx) ** 2 + (pts[:, 1] - cy) ** 2)
        residual = float(np.mean(np.abs(dists - r)))
        best_result = (cx, cy, r, residual, 1.0, n)

    return best_result


# ==========================================
# --- 1. CODE KHÓA MÁY ---
# ==========================================
SECRET_KEY = b'8xR_t3Z5aV9qP1mN4cB7vX0zL2kM6hJ9oG4fD3sA7wE='

if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

def get_hardware_serial():
    """Lấy danh sách mã máy (Mainboard + HDD)"""
    try:
        creation_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        cmd_main = 'powershell -command "(Get-CimInstance Win32_BaseBoard).SerialNumber"'
        main_sn = subprocess.check_output(cmd_main, shell=True, creationflags=creation_flags).decode().strip()
        cmd_disk = 'powershell -command "(Get-CimInstance Win32_DiskDrive).SerialNumber"'
        disk_output = subprocess.check_output(cmd_disk, shell=True, creationflags=creation_flags).decode().strip()
        disk_sns = [s.strip() for s in disk_output.split('\n') if s.strip()]
        return [f"{main_sn}_{disk}" for disk in disk_sns]
    except Exception:
        return []

def check_license(current_serials, machine_token_str):
    """Kiểm tra bản quyền từ MACHINE_TOKEN nằm trong file JSON"""
    MASTER_IDS = [
        '/6KY7VY1/CN129633BC0070/_5VEKJPNH',
        '/6KY7VY1/CN129633BC0070/_50026B7782A8CB76',
        '161291554910292_LCF307J002838',
        '161291554910292_Z3T9Z6B8'
    ]
    for serial in current_serials:
        if serial in MASTER_IDS: return

    if not machine_token_str:
        messagebox.showerror("LỖI BẢN QUYỀN", f"File cấu hình thiếu MACHINE_TOKEN (Khóa máy)!\n\nMã máy của bạn:\n{current_serials[0] if current_serials else 'Không rõ'}")
        sys.exit()

    try:
        cipher = Fernet(SECRET_KEY)
        decrypted_id_string = cipher.decrypt(machine_token_str.encode('utf-8')).decode('utf-8')

        is_valid = False
        for serial in current_serials:
            if serial in decrypted_id_string:
                is_valid = True
                break

        if not is_valid:
            messagebox.showerror("CẢNH BÁO", f"Phần mềm đang chạy sai máy!\n(License Key không khớp với phần cứng)\n\nMã máy thực tế:\n{current_serials}")
            sys.exit()

    except Exception:
        messagebox.showerror("CẢNH BÁO", "MACHINE_TOKEN đã bị hỏng hoặc có người cố tình chỉnh sửa file config!")
        sys.exit()


# ==========================================
# --- 2. HÀM TIỆN ÍCH & GUI ---
# ==========================================
class ProgressWindow:
    def __init__(self, master, title="Hệ thống đang xử lý"):
        self.top = tk.Toplevel(master)
        self.top.title(title)
        self.top.geometry("1000x250")
        self.top.attributes('-topmost', True)
        self.top.protocol("WM_DELETE_WINDOW", self.disable_event)
        self.top.update_idletasks()
        x = (self.top.winfo_screenwidth() - self.top.winfo_reqwidth()) / 2
        y = (self.top.winfo_screenheight() - self.top.winfo_reqheight()) / 2
        self.top.geometry("+%d+%d" % (x, y))
        self.label = tk.Label(self.top, text="Đang khởi tạo...", font=("Arial", 11), pady=20)
        self.label.pack()
        self.top.update()

    def update_text(self, text):
        self.label.config(text=text)
        self.top.update()

    def close(self):
        self.top.destroy()

    def disable_event(self): pass

def check_vietnamese_path(path_str):
    import re
    vn_chars = re.compile(r'[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]', re.IGNORECASE)
    return bool(vn_chars.search(path_str))

def normalize_to_pil(img_obj) -> Image.Image:
    if isinstance(img_obj, Image.Image): pil_img = img_obj
    elif hasattr(img_obj, "_pil_image") and isinstance(img_obj._pil_image, Image.Image): pil_img = img_obj._pil_image
    elif hasattr(img_obj, "image") and isinstance(img_obj.image, Image.Image): pil_img = img_obj.image
    elif isinstance(img_obj, (bytes, bytearray)): pil_img = Image.open(io.BytesIO(img_obj))
    else: raise RuntimeError("Kiểu dữ liệu ảnh không hỗ trợ.")
    pil_img.load()
    return pil_img

def save_pil_image(img_obj, out_path: Path):
    pil_img = normalize_to_pil(img_obj)
    ext = out_path.suffix.lower()
    if ext in {".jpg", ".jpeg"}:
        pil_img = pil_img.convert("RGB")
        pil_img.save(out_path, quality=95)
    else: pil_img.save(out_path)


# ==========================================
# --- 2b. TEMPLATE DXF & LAYER MAPPING ---
# ==========================================
_LAYER_KEYWORDS = {
    'cut':     ["DUONG_CAT", "DUONGCAT", "CUT_LINE"],
    'center':  ["TAM_PHOI", "TAMPHOI", "TAM_LO", "CENTER"],
    'scribed': ["SCRIBED", "KHAC", "THAM_CHIEU", "COMPA", "REFERENCE"],
}

def _find_layer_by_role(layer_names, role):
    """Tìm layer name phù hợp với role ('cut'/'center'/'scribed')."""
    keywords = _LAYER_KEYWORDS.get(role, [])
    for kw in keywords:
        for lname in layer_names:
            if kw == lname.upper():
                return lname
        for lname in layer_names:
            if kw in lname.upper():
                return lname
    return None

def load_template_layers():
    """Đọc template.dxf, trả về (template_doc, layer_map).
    Nếu không tìm thấy -> trả về (None, default_map)."""
    template_path = os.path.join(application_path, "template.dxf")

    default_map = {
        'cut':     "01_DUONG_CAT",
        'center':  "03_TAM_PHOI",
        'scribed': "05_DUONG_KHAC",
    }

    if not os.path.exists(template_path):
        return None, default_map

    try:
        template_doc = ezdxf.readfile(template_path)
        layer_names = [l.dxf.name for l in template_doc.layers if l.dxf.name != "0"]

        layer_map = {}
        for role in ['cut', 'center', 'scribed']:
            found = _find_layer_by_role(layer_names, role)
            layer_map[role] = found if found else default_map[role]

        return template_doc, layer_map
    except Exception:
        return None, default_map

def create_dxf_from_template():
    """Tạo DXF document: dùng template nếu có, ngược lại tạo mới + hardcode layers."""
    template_doc, layer_map = load_template_layers()

    if template_doc is not None:
        doc = template_doc
        msp = doc.modelspace()
        for entity in list(msp):
            msp.delete_entity(entity)
    else:
        doc = ezdxf.new("R2010")
        doc.layers.new(layer_map['cut'],     dxfattribs={'color': 4})
        doc.layers.new(layer_map['center'],  dxfattribs={'color': 1})
        doc.layers.new(layer_map['scribed'], dxfattribs={'color': 3})

    return doc, layer_map


# ==========================================
# --- 3. AUTO SNAP TÂM VÒNG TRÒN ---
# ==========================================
def detect_circles_for_ui(img_bgr):
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    corners = [gray[0,0], gray[0,-1], gray[-1,0], gray[-1,-1]]
    if sum(corners) > 255 * 2:
        gray = cv2.bitwise_not(gray)

    _, th = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
    contours, hierarchy = cv2.findContours(th, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)

    circles = []
    if hierarchy is not None:
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if 30 < area < 1000000:
                peri = cv2.arcLength(cnt, True)
                if peri > 0:
                    circ = 4 * np.pi * (area / (peri * peri))
                    if circ > 0.65:
                        (cx, cy), r = cv2.minEnclosingCircle(cnt)
                        circles.append((cx, cy, r))
    return circles

def get_scale_from_circles(cv2_img, detected_circles):
    selected_points = []
    display_img = cv2_img.copy()

    for cx, cy, r in detected_circles:
        cv2.circle(display_img, (int(cx), int(cy)), int(r), (255, 150, 0), 2)
        cv2.drawMarker(display_img, (int(cx), int(cy)), (255, 150, 0), cv2.MARKER_CROSS, 10, 1)

    win_name = "CHON 2 VONG TRON MOC (Click gan tam de bat dinh) - Nhan ESC de huy"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)

    def mouse_click(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            if len(selected_points) < 2:
                closest_circle = None
                min_dist = float('inf')
                for cx, cy, r in detected_circles:
                    if any(p[0] == cx and p[1] == cy for p in selected_points):
                        continue

                    dist = math.hypot(cx - x, cy - y)
                    if dist < min_dist and dist < max(r * 2.0, 60):
                        min_dist = dist
                        closest_circle = (cx, cy, r)

                if closest_circle:
                    selected_points.append(closest_circle)

    cv2.setMouseCallback(win_name, mouse_click)

    while len(selected_points) < 2:
        temp_view = display_img.copy()
        msg = f"Da chon {len(selected_points)}/2 vong tron."
        cv2.putText(temp_view, msg, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)

        for cx, cy, r in selected_points:
            cv2.circle(temp_view, (int(cx), int(cy)), int(r), (0, 0, 255), 3)
            cv2.drawMarker(temp_view, (int(cx), int(cy)), (0, 0, 255), cv2.MARKER_CROSS, 20, 2)

        cv2.imshow(win_name, temp_view)
        k = cv2.waitKey(20) & 0xFF
        if k == 27:
            break

    cv2.destroyWindow(win_name)

    scale_factor = 1.0
    if len(selected_points) == 2:
        px_dist = math.hypot(selected_points[0][0] - selected_points[1][0], selected_points[0][1] - selected_points[1][1])
        real_mm = simpledialog.askfloat("NHẬP KÍCH THƯỚC", "Nhập khoảng cách thực tế giữa 2 TÂM (mm):", minvalue=0.1)
        if real_mm and px_dist > 0:
            scale_factor = real_mm / px_dist

    return scale_factor, selected_points

# ==========================================
# --- 4. LUỒNG XỬ LÝ CHÍNH ---
# ==========================================
def process_single_image(root, license_key, prompt_text):
    file_path = filedialog.askopenfilename(title="CHỌN ẢNH PHÔI", filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp *.bmp")])
    if not file_path: return False

    if check_vietnamese_path(file_path):
        messagebox.showerror("CẢNH BÁO", "Tên file/thư mục có Tiếng Việt có dấu! Vui lòng sửa lại.")
        return True

    image_path = Path(file_path)
    prog_win = ProgressWindow(root, title="Scan to CAD (V20.1)")

    try:
        cloud_run_base_url = "https://scan2cad-api-524769715062.asia-southeast1.run.app"
        url_update_license = f"{cloud_run_base_url}/cap-nhat-danh-sach-mat-khau-123456"
        url_vps = f"{cloud_run_base_url}/scan/"

        prog_win.update_text("Bước 1/2: Đang nạp license từ Cloud Run...")
        license_response = requests.get(url_update_license, timeout=30)
        if license_response.status_code != 200:
            raise Exception(f"Không cập nhật được license từ Cloud Run: {license_response.text}")

        prog_win.update_text("Bước 1/2: Đang tải ảnh lên Cloud Run xử lý...")
        with open(image_path, "rb") as f:
            files = {"file": (image_path.name, f, "image/jpeg")}
            data = {"license_key": license_key, "prompt_text": prompt_text}
            response = requests.post(url_vps, files=files, data=data, timeout=300)

        if response.status_code != 200:
            try: error_msg = response.json().get("loi", response.text)
            except: error_msg = response.text
            raise Exception(f"Lỗi từ máy chủ: {error_msg}")

        prog_win.update_text("Đang nhận bản vẽ sạch từ hệ thống...")
        out_img = response.content

        stamp = datetime.now().strftime("%d%m_%H%M%S")
        cleaned_img_path = image_path.with_name(f"{image_path.stem}_{stamp}.png")
        save_pil_image(out_img, cleaned_img_path)

        pil_img = normalize_to_pil(out_img)
        img_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        prog_win.close()

        detected_circles = detect_circles_for_ui(img_bgr)
        scale_val = 1.0

        if detected_circles and len(detected_circles) >= 2:
            ans = messagebox.askyesno("SCALE TỰ ĐỘNG", f"Phần mềm nhận diện được {len(detected_circles)} vòng tròn trên phôi.\n\nBạn có muốn dùng 2 tâm làm mốc Scale không?")
            if ans:
                scale_val, _ = get_scale_from_circles(img_bgr, detected_circles)

        prog_win = ProgressWindow(root, title="Bước 2/2: Đang xuất CAD...")

        img_for_cad = img_bgr.copy()
        gray = cv2.cvtColor(img_for_cad, cv2.COLOR_BGR2GRAY)
        corners = [gray[0,0], gray[0,-1], gray[-1,0], gray[-1,-1]]
        if sum(corners) > 255 * 2:
            gray = cv2.bitwise_not(gray)

        _, th = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
        offset = 50
        th_padded = cv2.copyMakeBorder(th, offset, offset, offset, offset, cv2.BORDER_CONSTANT, value=0)

        contours, hierarchy = cv2.findContours(th_padded, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        outer_mask = np.zeros_like(th_padded)
        inner_mask = np.zeros_like(th_padded)
        found_circles = []

        if hierarchy is not None:
            for i, cnt in enumerate(contours):
                parent_idx = hierarchy[0][i][3]
                if parent_idx == -1:
                    cv2.drawContours(outer_mask, [cnt], -1, 255, cv2.FILLED)
                else:
                    cv2.drawContours(inner_mask, [cnt], -1, 255, cv2.FILLED)
                    area = cv2.contourArea(cnt)
                    if 100 < area < 5000000:
                        perimeter = cv2.arcLength(cnt, True)
                        if perimeter > 0:
                            circularity = 4 * np.pi * (area / (perimeter * perimeter))
                            if circularity > 0.6:
                                points = cnt.reshape(-1, 2).astype(float)
                                try:
                                    ccx, ccy, c_radius, residual, inlier_ratio = fit_circle_ransac(
                                        points,
                                        max_iterations=300,
                                        tolerance=2.0,
                                    )
                                except ValueError:
                                    continue
                                if residual <= 1.0:
                                    found_circles.append((ccx, ccy, c_radius, residual, inlier_ratio))
                                else:
                                    try:
                                        (
                                            arc_cx,
                                            arc_cy,
                                            arc_radius,
                                            arc_residual,
                                            arc_inlier_ratio,
                                            _arc_point_count,
                                        ) = fit_circle_best_arc(points)
                                    except ValueError:
                                        continue

                                    center_delta = math.hypot(ccx - arc_cx, ccy - arc_cy)
                                    if arc_residual <= 1.0 and center_delta <= 5.0:
                                        found_circles.append(
                                            (
                                                arc_cx,
                                                arc_cy,
                                                arc_radius,
                                                arc_residual,
                                                arc_inlier_ratio,
                                            )
                                        )

        folder = cleaned_img_path.parent
        base_name = cleaned_img_path.stem
        temp_out_bmp = os.path.join(folder, "t_out.bmp")
        temp_in_bmp = os.path.join(folder, "t_in.bmp")
        temp_out_dxf = os.path.join(folder, "t_out.dxf")
        temp_in_dxf = os.path.join(folder, "t_in.dxf")
        out_dxf_file = os.path.join(folder, f"{base_name}.dxf")

        potrace_exe = os.path.join(application_path, "potrace.exe")
        creation_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

        cv2.imwrite(temp_out_bmp, cv2.bitwise_not(outer_mask))
        subprocess.run([potrace_exe, temp_out_bmp, "-b", "dxf", "-o", temp_out_dxf, "-a", "1", "-O", "0.2"], check=True, creationflags=creation_flags)

        if np.any(inner_mask):
            cv2.imwrite(temp_in_bmp, cv2.bitwise_not(inner_mask))
            subprocess.run([potrace_exe, temp_in_bmp, "-b", "dxf", "-o", temp_in_dxf, "-a", "1", "-O", "0.2"], check=True, creationflags=creation_flags)

        # === TẠO DXF: dùng template nếu có, fallback hardcode ===
        prog_win.update_text("Đang tạo file DXF...")
        doc, layer_map = create_dxf_from_template()
        layer_cut    = layer_map['cut']
        layer_center = layer_map['center']

        # Import potrace output vào doc
        for t_dxf in [temp_out_dxf, temp_in_dxf]:
            if os.path.exists(t_dxf):
                s_doc = ezdxf.readfile(t_dxf)
                Importer(s_doc, doc).import_modelspace()

        msp = doc.modelspace()

        # Gán layer và scale
        for entity in msp:
            entity.dxf.layer = layer_cut
            if scale_val != 1.0:
                entity.scale(scale_val, scale_val, 1.0)

        # Chèn tâm vòng tròn
        img_height_padded = th_padded.shape[0]
        for (cx, cy, r, residual, inlier_ratio) in found_circles:
            cad_x = cx * scale_val
            cad_y = (img_height_padded - cy) * scale_val
            msp.add_point((cad_x, cad_y), dxfattribs={'layer': layer_center})
            msp.add_circle((cad_x, cad_y), radius=r * scale_val, dxfattribs={'layer': layer_center})

        doc.saveas(out_dxf_file)

        prog_win.update_text("Đang dọn dẹp hệ thống...")
        for f in [temp_out_bmp, temp_in_bmp, temp_out_dxf, temp_in_dxf]:
            if os.path.exists(f):
                try: os.remove(f)
                except: pass

        prog_win.close()

        msg = f"Đã xuất file CAD thành công:\n[{os.path.basename(out_dxf_file)}]"
        if scale_val != 1.0:
            msg += f"\n\nHệ số Scale áp dụng: {scale_val:.5f}"
        if found_circles:
            msg += f"\nĐã chèn {len(found_circles)} tâm vào Layer [{layer_center}]."
        msg += f"\n\nLayer đường cắt: {layer_cut}"
        msg += f"\nLayer tâm phôi: {layer_center}"
        messagebox.showinfo("KẾT QUẢ", msg)
        return True

    except Exception as e:
        if 'prog_win' in locals() and prog_win: prog_win.close()
        messagebox.showerror("LỖI XUẤT CAD", f"Có lỗi khi chuyển đổi vector:\n{str(e)}\n\n{traceback.format_exc()}")
        return False

def main():
    try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception: ctypes.windll.user32.SetProcessDPIAware()

    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)

    # 1. Tìm TẤT CẢ các file có tên bắt đầu bằng "config" và đuôi ".json"
    search_pattern = os.path.join(application_path, "config*.json")
    danh_sach_config = glob.glob(search_pattern)

    if not danh_sach_config:
        messagebox.showerror("LỖI CẤU HÌNH", "Không tìm thấy file cấu hình nào!\n(Vui lòng copy file configV20_...json vào cùng thư mục)")
        sys.exit()

    config_path = danh_sach_config[0]

    # 2. Đọc file config để lấy MACHINE_TOKEN và LICENSE_KEY
    try:
        with open(config_path, 'r', encoding='utf-8') as f: config_vars = json.load(f)
        license_key = config_vars.get("LICENSE_KEY", "").strip()
        prompt_text = config_vars.get("PROMPT", "").strip()
        machine_token = config_vars.get("MACHINE_TOKEN", "").strip()
    except Exception as e:
        messagebox.showerror("LỖI ĐỊNH DẠNG", f"Lỗi đọc file {os.path.basename(config_path)}:\n{str(e)}")
        sys.exit()

    # 3. Lấy mã máy thực tế và đối chiếu với ổ khóa trong config
    current_serials = get_hardware_serial()
    check_license(current_serials, machine_token)

    # 4. Vào vòng lặp xử lý ảnh
    while True:
        success = process_single_image(root, license_key, prompt_text)
        if success:
            ans = messagebox.askyesno("TIẾP TỤC?", "Bạn có muốn xử lý tiếp phôi khác không?")
            if ans:
                countdown_win = ProgressWindow(root, title="Chờ an toàn API")
                for i in range(15, 0, -1):
                    countdown_win.update_text(f"Đang chờ hồi API...\n\nVui lòng đợi {i} giây.")
                    time.sleep(1)
                countdown_win.close()
            else: break
        else: break

    root.destroy()

if __name__ == "__main__":
    main()
