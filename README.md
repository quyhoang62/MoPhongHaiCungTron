# Mô phỏng đỗ xe bằng hai cung tròn

Chương trình Python minh họa quỹ đạo tâm xe gồm ba đoạn liên tiếp: cung tròn E rẽ phải, cung tròn F rẽ trái và đoạn thẳng Pd. Matplotlib hiển thị xe, hướng xe, quỹ đạo đã đi và thông số theo từng khung hình; có thể xuất ảnh PNG hoặc hoạt ảnh GIF.

## Xem trước

Ảnh giao diện khi xe đã lùi hoàn tất vào ô đỗ, xuất trực tiếp từ mô phỏng:

![Giao diện mô phỏng khi xe đã lùi vào ô đỗ](assets/lui_xe_vao_o_do.png)

GIF minh họa toàn bộ quá trình lùi xe: đánh lái trái, đánh lái phải, rồi lùi thẳng vào ô. Hoạt ảnh lặp lại và giữ hình cuối khoảng một giây để quan sát kết quả.

![Hoạt ảnh xe lùi vào ô đỗ qua hai cung tròn](assets/mo_phong_lui_xe.gif)

Nếu trình xem Markdown không tự chạy GIF, [mở GIF trực tiếp](assets/mo_phong_lui_xe.gif).

## Cài đặt

Cần Python 3.10 trở lên cùng NumPy, Matplotlib và Pillow. Chạy lệnh từ thư mục dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy matplotlib pillow
```

Các ví dụ bên dưới dùng `python`; hãy kích hoạt môi trường ảo hoặc thay bằng đường dẫn Python trong môi trường đó. Python chuẩn trên Windows tạo thư mục `Scripts`; một số bản phân phối dùng `bin`. Trên Linux/macOS, dùng `.venv/bin/python`.

## Chạy mô phỏng

Để xem chậm và rõ quá trình lùi xe, chạy bằng Python trong môi trường ảo:

```powershell
.\.venv\Scripts\python.exe mo_phong_do_xe_hai_cung_tron.py --speed 5
```

Xe hiển thị đầu, đuôi, bốn bánh, hướng lùi màu đỏ và ô đỗ màu xanh. Ba giai đoạn là lùi đánh lái trái, lùi đánh lái phải và lùi thẳng vào ô. Xe tự dừng ở đích. Nhấn **Space** hoặc nút **Tạm dừng / Tiếp** để dừng/tiếp tục; kéo thanh **Từng bước** để xem một thời điểm (sẽ tạm dừng), nhấn **← / →** để xem từng khung hình, **Home** hoặc **Chạy lại** để bắt đầu lại. Nhãn trong cửa sổ dùng tiếng Việt không dấu.

```powershell
python mo_phong_do_xe_hai_cung_tron.py
python mo_phong_do_xe_hai_cung_tron.py --speed 14 --fps 30
python mo_phong_do_xe_hai_cung_tron.py --save-png output/quy_dao.png --no-show
python mo_phong_do_xe_hai_cung_tron.py --save-gif output/mo_phong.gif --no-show
python mo_phong_do_xe_hai_cung_tron.py --help
```

| Tùy chọn | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `--speed` | `12` | Tốc độ theo đơn vị chiều dài/giây, phải lớn hơn 0 |
| `--fps` | `30` | Số khung hình/giây, là số nguyên lớn hơn 0 |
| `--save-png` | Không lưu | Đường dẫn ảnh tĩnh, hiển thị xe ở đích |
| `--save-gif` | Không lưu | Đường dẫn GIF của toàn bộ chuyển động |
| `--no-show` | Tắt | Không mở cửa sổ đồ họa |

Có thể xuất PNG và GIF trong cùng một lệnh. Chương trình tự tạo thư mục cha cho file đầu ra. Khi chạy trên máy không có giao diện đồ họa, đặt biến môi trường `MPLBACKEND=Agg` (PowerShell: `$env:MPLBACKEND = 'Agg'`).

## Tham số và công thức

Các kích thước dùng chung một đơn vị, ví dụ cm. Muốn thay đổi hình học, sửa giá trị mặc định trong `Parameters`, hoặc truyền tham số khi gọi từ Python; CLI chỉ hỗ trợ thay đổi tốc độ và FPS.

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `Wc` | `9` | Chiều rộng xe |
| `Lc` | `20` | Chiều dài xe |
| `R` | `48` | Bán kính quỹ đạo tâm xe |
| `Ds` | `9` | Khoảng cách đầu vào theo tài liệu |
| `Pd` | `2` | Độ dài đoạn thẳng cuối |
| `speed` | `12` | Tốc độ di chuyển |
| `fps` | `30` | Số khung hình/giây |

`Wc`, `Lc`, `R`, `speed` phải dương; `Ds`, `Pd` không âm. Công thức góc cũng phải có đối số arcsin trong khoảng [-1, 1].

```text
D = Ds + Wc / 2
alpha = asin((2R - Wc/2 - D) / (2R))
beta = pi/2 - alpha
Pf_min = (R + 2Wc/3) * cos(asin((R - 2Wc/3) / (R + 2Wc/3)))
N = 2R * cos(alpha)
M = N + Pd
E = F = R * beta
H = 2R * (1 - cos(beta))
total = E + F + Pd
Ds1_min = Ds + Wc
```

Tâm xe bắt đầu tại `(0, H)` và kết thúc tại `(M, 0)`. Hàm quỹ đạo trả về góc tiếp tuyến; hàm `reverse_pose_at_distance` cộng thêm pi để đầu xe hướng ngược chiều chuyển động khi lùi. Góc dùng radian trong hàm tính toán và đổi sang độ khi hiển thị. Tốc độ và FPS chỉ ảnh hưởng thời gian, số khung hình.

Các hàm chính:

- `calculate_geometry(p)`: tính các đại lượng hình học; báo `ValueError` với kích thước hoặc góc không hợp lệ.
- `pose_at_distance(s, p, g)`: trả về `(x, y, theta)` của tâm xe, giới hạn quãng đường vào `[0, total]`.
- `car_corners(x, y, theta, p)`: trả về bốn góc thân xe sau phép quay và tịnh tiến.
- `setup_plot(p, g)`: tạo biểu đồ và các đối tượng dùng để cập nhật hoạt ảnh.

## Kiểm thử

Bộ test dùng `unittest` có sẵn trong Python và các thư viện chạy mô phỏng ở trên. Không cần cài pytest.

```powershell
python -m unittest discover -s tests -v
```

Test chạy bằng backend `Agg`, không mở cửa sổ. Nội dung kiểm tra gồm giá trị hình học mặc định, các quan hệ hình học với bộ tham số khác, đầu vào không hợp lệ, các mốc và tính liên tục của quỹ đạo, trường hợp `Pd=0`, giới hạn quãng đường, kích thước/thứ tự góc xe, tạo biểu đồ và giao diện dòng lệnh. Test tích hợp xuất rồi đọc lại PNG/GIF trong thư mục tạm tự dọn dẹp; GIF dùng tốc độ cao để giảm thời gian chạy.

## Phạm vi mô phỏng

Mã nguồn có tham chiếu `So lieu test.pdf`, nhưng tài liệu này chưa có trong thư mục dự án. Công thức trên được ghi theo mã nguồn; test xác nhận hành vi và các quan hệ hình học, chưa đối chiếu với PDF. Giá trị `Pd=2` được chú thích là suy ra từ `M-N`.

Xe được thể hiện chạy lùi theo quỹ đạo tâm có sẵn. Góc bánh trước minh họa theo mô hình xe đạp với chiều dài cơ sở giả định bằng `0.6*Lc`; chưa mô phỏng độ lệch quỹ đạo giữa tâm thân xe và trục sau. Vùng đích là hình minh họa; chương trình chưa kiểm tra va chạm, vật cản hay tính khả thi của thao tác đỗ xe thực tế.
"# MoPhongHaiCungTron" 
