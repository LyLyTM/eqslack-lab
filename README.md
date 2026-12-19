# eqslack-lab

Mô phỏng đồ chơi của **online throughput scheduling với slack bằng nhau**
— một máy, mọi job cùng slack `H`, job phát hành tại `r` được bắt đầu
(hoặc bắt đầu lại từ đầu sau khi bị ngắt) tại bất kỳ thời điểm nào trong
`[r, r+H]`, tối đa tổng trọng số job hoàn thành — từ bài báo *Online
Throughput with Equal Slack: Processing Times and Weights*
(arXiv:2612.23689, nộp 15/12/2026).

> **English summary.** A pure-Python toy simulation of deterministic
> online throughput scheduling with equal slack `H` (arXiv:2612.23689):
> a job released at `r` may start, or restart from scratch after an
> interruption, at any time in `[r, r+H]`. The offline optimum is exact
> (subset DP over completion orders, rational arithmetic), online
> policies are event-driven (FIFO, SPT, LPT, EDF, SRPT as defined in the
> paper, preemptive and deliberate-waiting variants), and worst-case
> ratios are computed exactly over enumerated input classes. Findings:
> SRPT never drops below its 1/2 guarantee on any enumerated class and
> is the only simple policy that survives the long-job trap — every
> nonpreemptive policy collapses to 1/4 on the paper's `{8,12,39}` menu
> (both H=20 and H=25) because starting the only visible long job lets
> four short jobs expire, while SRPT keeps 2/3 at H=20 and 1/2 at H=25.
> Two-length menus expose the gap to the paper's optimal 2/3: SPT/SRPT
> attain 2/3 on `{4,9}`, `{6,9}`, `{7,9}` (H=10) but SRPT falls to 3/5
> on `{3,6}` and 1/2 on `{2,15}`/`{9,14}`, so the 2/3 needs the paper's
> TwoLength grouping, not a priority rule; naive preemptive SPT is far
> worse (1/3) because restarts erase progress. Deliberate waiting always
> hurts (SPT 2/3 → 1/3). With D-benevolent weights, nonpreemptive
> weight/density rules collapse to 1/50–1/6 while length-only SRPT keeps
> 0.71–0.77 — benevolence aligns value with shortness, so ignoring the
> weights beats obeying them without preemption. Equal lengths with
> arbitrary weights: heaviest-first keeps 8/11 on random inputs, above
> the paper's 1/2 existence mark, while FIFO/SRPT fall to 4/19.

## Bài báo nói gì

Mỗi job tiết lộ độ dài (và trọng số) khi phát hành; cửa sổ bắt đầu
`[r, r+H]` với `H` cố định, biết trước. Ngắt quãng xóa sạch tiến độ,
nhưng job được bắt đầu lại từ đầu chừng nào cửa sổ còn mở. Tỉ số cạnh
tranh strict là infimum của thưởng online / tối ưu offline trên mọi
input không rỗng. Kết quả chính (số tác giả công bố):

- Trọng số đơn vị, tối đa hai độ dài (học khi job đến): tỉ số tối ưu
  đúng **2/3** (TwoLength). Cùng bảo đảm 2/3 khi mọi cặp độ dài khác
  nhau cộng lại ≥ `H` (RaceReserve), và cho menu công bố `{x,y,L}` với
  `x+y ≥ H`.
- Ba độ dài: một cây đối kháng tối đa sáu job mỗi lá chặn mọi thuật
  toán xác định ở **3/5**; menu `{8,12,39}` có giá trị 2/3 tại `H=20`
  nhưng 3/5 tại `H=25`. SRPT bảo đảm **1/2**, nên tối ưu không hạn chế
  nằm trong `[1/2, 3/5]`.
- Trọng số **D-benevolent** (một hàm không tăng theo độ dài cho mỗi
  input): tối ưu đúng **1/4** khi độ dài không hạn chế; chặn độ dài
  `κH` thì bảo đảm vượt 1/4, tại `κ=2` là **3/10**.
- Độ dài bằng nhau ≤ `H`, trọng số tùy ý: thuật toán nonpreemptive bảo
  đảm **1/2**. Một độ dài duy nhất: FIFO tối ưu, tỉ số 1.

## Mô phỏng này làm gì

- **Oracle chính xác**: DP trên tập con — `dp[mask]` là thời điểm kết
  thúc sớm nhất của lịch khả thi hoàn thành đúng các job trong `mask`
  (lịch tối ưu không cần restart); đáp án là trọng số lớn nhất trên các
  mask khả thi. Số học hữu tỉ chính xác, đối chiếu brute-force hoán vị
  trong test.
- **Chính sách online** mô phỏng theo sự kiện đúng thứ tự của bài báo
  (hoàn thành → phát hành batch → quyết định): FIFO, SPT, LPT, EDF,
  weight, density, các bản preemptive, SRPT đúng định nghĩa bài báo
  (chuyển job chỉ khi độ dài đầy đủ của job chờ < phần còn lại của job
  đang chạy), và các bản chờ có chủ đích (idle tới latest start).
- **Liệt kê input**: mọi input `n` job trên lưới thời gian phát hành ×
  menu độ dài, chuẩn hoá và khử trùng; tỉ số xấu nhất là phân số chính
  xác trên lớp đã liệt kê. Thêm đối kháng hill-climbing tìm input xấu
  cho từng chính sách.

Lưu ý phạm vi: đây là chính sách ưu tiên đơn giản, **không** cài
TwoLength/RaceReserve/VisiblePlan của bài báo; lưới phát hành rời rạc và
`n ≤ 7` nên tỉ số xấu nhất trên lưới là cận trên của bảo đảm thật của
từng chính sách, không phải chứng minh. Thứ tự chuẩn hoá khi liệt kê
sắp xếp theo `(r,p)` nên FIFO được lợi thế tie-break trong batch cùng
thời điểm (bảng 10 đã đảo thứ tự để lộ điều này).

## Phát hiện chính (benchmark 15 bảng, ~28 giây)

1. **Bẫy job dài giết mọi chính sách nonpreemptive.** Menu `{8,12,39}`
   của bài báo: FIFO/SPT/LPT/EDF đều sụp **1/4** ở cả `H=20` lẫn `H=25`
   — job 39 đến một mình, chính sách bắt đầu ngay, bốn job 8 đến sau hết
   hạn trong lúc máy bận. SRPT giữ **2/3** tại `H=20` và **1/2** tại
   `H=25`, đúng hai phía của ngưỡng giá trị menu trong bài báo.
2. **SRPT không bao giờ dưới 1/2** trên mọi lớp đã liệt kê (hai/ba độ
   dài, vùng P/Y/Z, menu bài báo), và đối kháng hill-climbing cũng chỉ
   ép được SRPT xuống đúng 1/2, trong khi ép FIFO/SPT/LPT xuống 1/5.
   Nhưng SRPT không đạt 2/3 nói chung: `{3,6}` còn 3/5, `{2,15}` và
   `{9,14}` còn 1/2 — mốc 2/3 hai độ dài cần cơ chế gom nhóm/replay của
   TwoLength, không phải quy tắc ưu tiên.
3. **Preempt ngây thơ tệ hơn không preempt.** SPT preemptive (luôn
   chuyển sang job ngắn hơn) rơi xuống **1/3** trên `{4,9}`/`{6,9}`/
   `{7,9}` vì restart xóa tiến độ — điều kiện chuyển của SRPT (độ dài
   đầy đủ < phần còn lại) chính là van chống thrash này.
4. **Chờ có chủ đích luôn hại** trong đồ chơi: SPT 2/3 → spt_delay 1/3,
   FIFO 1/2 → 2/5, lpt_delay 1/5. Idle để "giữ chỗ" chỉ làm job chờ hết
   hạn; giá trị của việc chờ trong bài báo nằm ở reservation có cấu
   trúc, không phải trì hoãn thuần.
5. **EDF ≡ FIFO** khi slack bằng nhau (latest start `r+H` đơn điệu theo
   `r`), chỉ khác tie-break — deadline không cho thêm thông tin nào
   ngoài thứ tự phát hành.
6. **Trọng số benevolent: bỏ qua trọng số thắng tuân theo trọng số.**
   `w=1/p`: weight/density nonpreemptive sụp **1/50**, bản preemptive
   cứu lên 12/17, còn SRPT chỉ nhìn độ dài giữ **17/22**. Hàm bậc
   4/2/1: 1/16 → density_preempt 2/3, SRPT 3/4. Benevolence căn giá trị
   theo độ ngắn, nên chính sách độ dài thuần đã là chính sách trọng số
   tốt; cái giết người là nonpreemptive, không phải mù trọng số. Chặn
   `κ`: weight_preempt giữ 1/2 tại `κ=2` (mốc bài báo 3/10 cho thuật
   toán của họ trên lớp rộng hơn), SRPT 3/4.
7. **Độ dài bằng nhau, trọng số tùy ý**: heaviest-first giữ **8/11**
   trên input ngẫu nhiên (trên mốc tồn tại 1/2 của bài báo), FIFO/SRPT
   mù trọng số rơi **4/19** — khi độ dài không phân biệt được, trọng số
   là thông tin duy nhất và phải dùng.
8. **Một độ dài: mọi chính sách đạt 1** (FIFO tối ưu như Lemma 8).
   Batch cùng phát hành tại 0: SPT/SRPT/EDF đạt 1, FIFO/LPT còn 1/4 khi
   job dài đứng đầu batch — ngay cả không có bất định online, thứ tự
   trong batch đã quyết định.
9. **Lưới mịn hơn lộ input xấu hơn**: `{4,9}` lưới bước 5 cho FIFO 2/3,
   bước 2 còn 1/2; `n` tăng 3→5 cũng kéo FIFO 2/3 → 1/2 trong khi
   SPT/SRPT đứng yên 2/3. Slack lớn dần (`H=40` với độ dài {4,9}) mọi
   chính sách về 1; slack rất nhỏ (`H=2,5`) SRPT vẫn 1 còn FIFO/SPT 1/2.
10. **Trung bình thì hiền, xấu nhất thì gắt**: input ngẫu nhiên
    SRPT/SPT đạt trung bình 0,955/0,950, FIFO/EDF 0,812, LPT 0,661 —
    khoảng cách chính sách nằm gần như toàn bộ ở đuôi đối kháng.

## Chạy

```bash
python3 -m unittest discover -s tests     # 16 test
python3 benchmarks/bench_eqslack.py       # 15 bảng, ~28 giây
```

Python thuần, không phụ thuộc ngoài. Cấu trúc: `eqslack_lab/core.py`
(oracle DP, simulator, liệt kê), `tests/test_core.py`,
`benchmarks/bench_eqslack.py`.

## Hướng tiếp (v0.2)

Cài TwoLength/RaceReserve/VisiblePlan từ phụ lục bài báo và đối chiếu
2/3–3/5 trên cùng lưới; cây đối kháng sáu job F3 (`H=31`) tái lập
nguyên văn; thuật toán trọng số benevolent của bài báo so mốc 1/4/3/10;
lưới phát hành liên tục qua tìm kiếm đối kháng thích ứng (adversary tree
minimax trên trạng thái rời rạc).
